from enum import Enum, auto


class Format(Enum):
	"""A format in which a content file can be written."""

	MARKDOWN = auto()
	HTML = auto()
	TOML = auto()
