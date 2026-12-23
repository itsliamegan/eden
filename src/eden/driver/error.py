from pathlib import Path


class DuplicateFileError(FileExistsError):
	pass


class SourceNotFoundError(FileNotFoundError):
	def __init__(self, source: Path):
		super().__init__(f"source directory not found: {source}")
