"""KN5 binary format: pure-Python writer and diagnostic reader (no bpy).

Format reference: docs/kn5-format.md.
"""

from .reader import Kn5ReadError, parse_kn5, parse_kn5_file
from .writer import Kn5WriteError, write_kn5, write_kn5_file

__all__ = ["Kn5ReadError", "Kn5WriteError", "parse_kn5", "parse_kn5_file", "write_kn5", "write_kn5_file"]
