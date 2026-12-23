from dataclasses import dataclass
import re
import tomllib
from typing import Any, Self

from .error import ContentError
from .path import ContentPath

FENCED_BLOCK = re.compile(r"\+\+\+\n(.*?)^\+\+\+$\n?", re.DOTALL | re.MULTILINE)


@dataclass
class FrontMatter:
	"""The fields written in TOML at the start of a content file."""

	fields: dict[str, Any]

	@classmethod
	def split(cls, path: ContentPath, text: str) -> tuple[Self, str]:
		"""Return a text's front matter and the text after it."""

		if text.startswith("+++\n"):
			match = FENCED_BLOCK.match(text)
			if match is None:
				raise ContentError(f"front matter not closed: {path}")
			return cls.parse(path, match[1]), text[match.end() :]
		else:
			return cls({}), text

	@classmethod
	def parse(cls, path: ContentPath, text: str) -> Self:
		try:
			return cls(tomllib.loads(text))
		except tomllib.TOMLDecodeError as error:
			raise ContentError(f"invalid TOML in {path}: {error}") from error
