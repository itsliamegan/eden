from pathlib import Path
from tempfile import TemporaryDirectory

from luna.cli.runnable import Failure
from luna.test.assertion import assert_eq, assert_raises, assert_that

from eden.console import Build, New

ROOT = Path(__file__).parent.parent.parent


def test_builds_skeleton_site():
	with TemporaryDirectory() as directory:
		site = Path(directory, "site")
		New(directory=site).run()
		Path(site, "node_modules").symlink_to(Path(ROOT, "node_modules"))
		Path(site, "src", "views", "home.html").write_text("<h1>Intro</h1>")

		Build(directory=site).run()

		assert_eq(Path(site, "public", "index.html").read_text(), "<h1>Intro</h1>")


def test_builds_site_with_font():
	with TemporaryDirectory() as directory:
		site = Path(directory, "site")
		New(directory=site).run()
		Path(site, "node_modules").symlink_to(Path(ROOT, "node_modules"))
		Path(site, "src", "assets", "fonts").mkdir()
		Path(site, "src", "assets", "fonts", "inter.woff2").write_bytes(b"Inter")
		Path(site, "site.toml").write_text(
			'[assets]\nfonts = ["inter"]\n[[routes]]\npath = "/"\nview = "home"'
		)
		Path(site, "src", "views", "home.html").write_text('{{ assets.font("inter") }}')

		Build(directory=site).run()

		fonts = list(Path(site, "public", "assets", "fonts").iterdir())
		assert_eq(len(fonts), 1)
		assert_eq(fonts[0].read_bytes(), b"Inter")
		index = Path(site, "public", "index.html").read_text()
		assert_that(f"/assets/fonts/{fonts[0].name}" in index)


def test_keeps_public_when_source_is_missing():
	with TemporaryDirectory() as directory:
		Path(directory, "site.toml").write_text("")
		public = Path(directory, "public")
		public.mkdir()
		public.joinpath("index.html").write_text("Intro")

		with assert_raises(Failure):
			Build(directory=Path(directory)).run()

		assert_eq(public.joinpath("index.html").read_text(), "Intro")
