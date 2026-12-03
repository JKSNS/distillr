# A daily digest of papers and projects, built from open sources and grounded in their own text
# Library use: build_digest(Config.load()).markdown()

from .config import Config
from .models import Digest, Item
from .pipeline import build_digest

__version__ = "0.1.1"

__all__ = ["Config", "Item", "Digest", "build_digest", "__version__"]
