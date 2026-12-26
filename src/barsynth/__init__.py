"""Random bar chart images with exact labels."""

from ._dataset import CATEGORIES, write_dataset, write_tricks
from ._render import Bar, Chart, Tick, generate
from ._tricks import TRICKS, Trick, generate_trick

__all__ = [
    "CATEGORIES",
    "TRICKS",
    "Bar",
    "Chart",
    "Tick",
    "Trick",
    "generate",
    "generate_trick",
    "write_dataset",
    "write_tricks",
]
__version__ = "0.2.0"
