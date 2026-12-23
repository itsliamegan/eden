from dataclasses import dataclass
import re
import tomllib
from typing import Any, Self, TYPE_CHECKING

from markupsafe import Markup

from .error import ContentError
from .format import Format
from .path import ContentPath

if TYPE_CHECKING:
	from ..markdown import Heading

FRONT_MATTER = re.compile(r"\+\+\+\n(.*?)^\+\+\+$\n?", re.DOTALL | re.MULTILINE)


@dataclass
class Item:
	"""A file in a site's content.

	An Item's name is its path's last segment. An item's body and headings are
	set when its site reads it. Two items are equal if their paths are equal.
	"""

	path: ContentPath
	format: Format
	fields: dict[str, Any]
	text: str
	body: Markup | None = None
	headings: list[Heading] | None = None

	@classmethod
	def parse(cls, path: ContentPath, format: Format, text: str) -> Self:
		match format:
			case Format.MARKDOWN:
				return cls.markdown(path, text)
			case Format.HTML:
				return cls.html(path, text)
			case Format.TOML:
				return cls.toml(path, text)

	@classmethod
	def markdown(cls, path: ContentPath, text: str) -> Self:
		fields, text = cls.parse_front_matter(path, text)
		return cls(path, Format.MARKDOWN, fields, text)

	@classmethod
	def html(cls, path: ContentPath, text: str) -> Self:
		fields, text = cls.parse_front_matter(path, text)
		return cls(path, Format.HTML, fields, text)

	@classmethod
	def toml(cls, path: ContentPath, text: str) -> Self:
		return cls(path, Format.TOML, cls.parse_fields(path, text), "")

	@staticmethod
	def parse_front_matter(path: ContentPath, text: str) -> tuple[dict[str, Any], str]:
		"""Return the fields in a text's front matter and the text after it."""

		try:
			front_matter, text = Item.split_front_matter(text)
		except ContentError as error:
			raise ContentError(f"{error}: {path}") from error

		if front_matter is None:
			return {}, text
		else:
			return Item.parse_fields(path, front_matter), text

	@staticmethod
	def split_front_matter(text: str) -> tuple[str | None, str]:
		"""Return a text's front matter, if it has any, and the text after it."""

		if text.startswith("+++\n"):
			match = FRONT_MATTER.match(text)
			if match is None:
				raise ContentError("front matter not closed")
			return match[1], text[match.end() :]
		else:
			return None, text

	@staticmethod
	def parse_fields(path: ContentPath, text: str) -> dict[str, Any]:
		try:
			return tomllib.loads(text)
		except tomllib.TOMLDecodeError as error:
			raise ContentError(f"invalid TOML in {path}: {error}") from error

	@property
	def name(self) -> str:
		return self.path.name

	def field(self, name: str) -> Any:
		return self.fields.get(name)

	def __eq__(self, other: object) -> bool:
		if not isinstance(other, Item):
			return NotImplemented
		return self.path == other.path
