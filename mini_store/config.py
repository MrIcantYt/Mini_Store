__all__ = ('Config',)

from pathlib import Path
from sys import argv
from tomllib import loads
from typing import ClassVar

ROOT = Path(__file__).parent.parent
_PYPROJECT = ROOT / 'pyproject.toml'


def _read_version() -> str:
    data = loads(_PYPROJECT.read_text(encoding='utf-8'))
    return data['project']['version']


class Config:
    root: ClassVar[Path] = ROOT
    version: ClassVar[str] = _read_version()
    is_debug: ClassVar[bool] = '-d' in argv
