from dataclasses import dataclass
import tomllib
from typing import Any, Self, TYPE_CHECKING

from markupsafe import Markup

from .error import ContentError
from .format import Format
from .front_matter import FrontMatter
from .path import ContentPath

if TYPE_CHECKING:
	from ..markdown import Heading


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
		front_matter, text = FrontMatter.split(path, text)
		return cls(path, Format.MARKDOWN, front_matter.fields, text)

	@classmethod
	def html(cls, path: ContentPath, text: str) -> Self:
		front_matter, text = FrontMatter.split(path, text)
		return cls(path, Format.HTML, front_matter.fields, text)

	@classmethod
	def toml(cls, path: ContentPath, text: str) -> Self:
		try:
			fields = tomllib.loads(text)
		except tomllib.TOMLDecodeError as error:
			raise ContentError(f"invalid TOML in {path}: {error}") from error
		return cls(path, Format.TOML, fields, "")

	@property
	def name(self) -> str:
		return self.path.name

	def field(self, name: str) -> Any:
		return self.fields.get(name)

	def __eq__(self, other: object) -> bool:
		if not isinstance(other, Item):
			return NotImplemented
		return self.path == other.path
