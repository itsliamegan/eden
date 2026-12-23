from enum import Enum, auto


class Format(Enum):
	"""A format that a content file is written in."""

	MARKDOWN = auto()
	HTML = auto()
	TOML = auto()

	@classmethod
	def for_suffix(cls, suffix: str) -> Format | None:
		for format in cls:
			if format.suffix == suffix:
				return format
		return None

	@property
	def suffix(self) -> str:
		match self:
			case Format.MARKDOWN:
				return ".md"
			case Format.HTML:
				return ".html"
			case Format.TOML:
				return ".toml"
