from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from queue import Queue
import socket
from threading import Event, Thread
import time

from helios.url import URL
from luna import inflect
from luna.cli import Command, argument
from luna.logger import Logger
from watchfiles import BaseFilter, Change, DefaultFilter, watch
from werkzeug.exceptions import HTTPException, NotFound
from werkzeug.serving import WSGIRequestHandler, make_server
from werkzeug.utils import send_from_directory
from werkzeug.wrappers import Request, Response

from ..config import Config, ConfigError
from ..driver import file
from ..site import Site
from .build import ANTICIPATED_ERRORS

HOST = "localhost"
PORT = 3000
ADDRESS = URL("", scheme="http", host=HOST, port=PORT)


class Serve(Command):
	"""Serve a site for local work, rebuilding it when its source changes."""

	name = "serve"
	directory: Path = argument(default=Path("."), help="the site's root directory")

	def run(self):
		driver = file.Driver(self.directory)
		try:
			driver.validate()
		except ANTICIPATED_ERRORS as error:
			self.fail(str(error))

		# Try to bind to the address directly in order to support a custom error
		# message instead of letting Werkzeug print its own.
		try:
			listener = socket.create_server((HOST, PORT))
		except OSError as error:
			self.fail(f"could not listen on port {PORT}: {error.strerror}")

		try:
			application = Application(driver.public, self.logger)
			server = make_server(
				HOST,
				PORT,
				application,
				threaded=True,
				request_handler=RequestHandler,
				fd=listener.fileno(),
			)
		finally:
			# The Werkzeug server holds its own duplicate of the socket.
			listener.close()

		Thread(target=server.serve_forever, daemon=True).start()

		try:
			self.rebuild(driver, application)
			# The base path is known only once the config parses.
			address = URL(
				application.base_path,
				scheme=ADDRESS.scheme,
				host=ADDRESS.host,
				port=ADDRESS.port,
			)
			self.logger.info(f"serving at {address}")

			directory = self.directory.resolve()
			for changes in self.changes(driver):
				for change, path in sorted(changes):
					relative = Path(path).resolve().relative_to(directory, walk_up=True)
					match change:
						case Change.added:
							self.logger.info(f"added {relative}")
						case Change.modified:
							self.logger.info(f"changed {relative}")
						case Change.deleted:
							self.logger.info(f"deleted {relative}")
				self.rebuild(driver, application)
		except KeyboardInterrupt:
			pass
		finally:
			server.shutdown()
			server.server_close()

	def changes(self, driver: file.Driver) -> Iterator[set[tuple[Change, str]]]:
		"""Yield each batch of changes to the site's config and source directory."""

		batches: Queue[set[tuple[Change, str]]] = Queue()
		stop = Event()

		def watch_directory(directory: Path, watch_filter: BaseFilter, recursive: bool):
			for batch in watch(
				directory,
				watch_filter=watch_filter,
				recursive=recursive,
				stop_event=stop,
			):
				batches.put(batch)

		# A recursive watch of the root directory directly would follow links that
		# might point back to it. The events for a changed file could then originate
		# from the linked subdirectory, which might be ignored by the filter
		# depending on where that link sits. To avoid this, watch only the source
		# directory recursively and the root directory non-recursively, in the
		# latter case filtering out anything that's not the config file.
		Thread(
			target=watch_directory,
			args=(driver.source, DefaultFilter(), True),
			daemon=True,
		).start()

		# Editors can save by replacing a file, which ends a watch on it. Instead,
		# watch the root directory and filter out anything that's not the config
		# file.
		Thread(
			target=watch_directory,
			args=(self.directory, ConfigFilter(), False),
			daemon=True,
		).start()

		try:
			while True:
				yield batches.get()
		finally:
			stop.set()

	def rebuild(self, driver: file.Driver, application: Application):
		path = Path(self.directory, "site.toml")
		try:
			text = path.read_text()
		except FileNotFoundError:
			self.logger.error(f"invalid site config: file not found: {path}")
			return

		start = time.perf_counter()
		try:
			parsed = Config.parse(text)
			base_url = URL(
				parsed.base_url.path,
				scheme=ADDRESS.scheme,
				host=ADDRESS.host,
				port=ADDRESS.port,
			)
			config = Config(
				base_url,
				parsed.scripts,
				parsed.styles,
				parsed.fonts,
				parsed.routes,
				parsed.orders,
			)
			application.base_path = base_url.path

			driver.empty()
			manifest = driver.compile(
				config.scripts,
				config.styles,
				config.fonts,
				minify=False,
				sourcemap=True,
			)
			site = Site.read(config, manifest, driver)
			documents = site.build()
			driver.write(documents)
			driver.copy()
		except ConfigError as error:
			self.logger.error(f"invalid site config: {error}")
		except ANTICIPATED_ERRORS as error:
			self.logger.error(str(error))
		else:
			seconds = time.perf_counter() - start
			pages = inflect.count(len(documents), "page")
			self.logger.info(f"built {pages} in {seconds:.2f}s")


@dataclass
class Application:
	"""A WSGI application that serves a site's public directory as a static host.

	It serves the directory under the base path, so a request outside the base
	path is not found. A request path finds the file at that path, the index
	file of a path ending in a slash, or the HTML file of that name.
	"""

	public: Path
	logger: Logger
	base_path: str = ""

	def __call__(self, environ, start_response):
		request = Request(environ)
		try:
			response = self.respond(request)
		except NotFound as error:
			self.logger.warn(f"not found: {request.path}")
			response = error
		except HTTPException as error:
			response = error
		return response(environ, start_response)

	def respond(self, request: Request) -> Response:
		prefix = self.base_path.rstrip("/")
		if request.path != prefix and not request.path.startswith(f"{prefix}/"):
			raise NotFound()

		path = request.path[len(prefix) :].lstrip("/")
		if path == "" or path.endswith("/"):
			return send_from_directory(
				self.public, f"{path}index.html", request.environ
			)
		else:
			try:
				return send_from_directory(self.public, path, request.environ)
			except NotFound:
				return send_from_directory(
					self.public,
					f"{path}.html",
					request.environ,
				)


class RequestHandler(WSGIRequestHandler):
	"""Handles a request without logging it, because the application reports the requests that fail."""

	def log_request(self, code: int | str = "-", size: int | str = "-"):
		pass


class ConfigFilter(BaseFilter):
	"""Passes only the site's config."""

	def __call__(self, change: Change, path: str) -> bool:
		return Path(path).name == "site.toml"
