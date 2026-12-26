"""Draw one chart and read the exact position of everything in it."""

from __future__ import annotations

import io
import random
from contextlib import contextmanager
from dataclasses import asdict, dataclass

import matplotlib as mpl
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from . import _content

Box = tuple[float, float, float, float]

_FONTS = ["DejaVu Sans", "DejaVu Serif", "DejaVu Sans Mono", "STIXGeneral"]
COLOURS = ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B3", "#333333", "#8C8C8C", "#17A2B8"]
_BACKGROUNDS = ["white", "white", "white", "#F5F5F5", "#FFFDF5"]


@dataclass(frozen=True)
class Bar:
    """One bar. `box` is the filled bar, `label_box` its category label."""

    category: str
    value: float
    box: Box
    label_box: Box


@dataclass(frozen=True)
class Tick:
    """One y-axis tick. `y` is the tick's own pixel position, not its label's."""

    text: str
    value: float
    y: float
    label_box: Box


@dataclass(frozen=True)
class Chart:
    """A chart image and its labels.

    Boxes are `(left, top, right, bottom)` in pixels, measured from the top left
    corner of the image. They are not rounded.
    """

    seed: int
    png: bytes
    width: int
    height: int
    title: str
    y_title: str
    plot_box: Box
    bars: tuple[Bar, ...]
    ticks: tuple[Tick, ...]

    def labels(self) -> dict:
        """Everything except the image, ready for `json.dumps`."""
        data = asdict(self)
        del data["png"]
        return data


def generate(seed: int, *, bars: int | None = None, language: str = "en") -> Chart:
    """Draw a random single-series vertical bar chart.

    The same seed gives the same chart with the same matplotlib version.
    `bars` fixes the number of bars (1 to 12). By default it is random, 2 to 12.
    `language` is "en" or "ar" (Arabic). Arabic needs matplotlib 3.11 or later,
    and about half of its charts run from right to left.
    """
    if bars is not None and not 1 <= bars <= 12:
        raise ValueError("bars must be between 1 and 12")
    if language not in _content.WORDS:
        raise ValueError(f"language must be one of: {', '.join(_content.WORDS)}")
    if language == "ar" and mpl.__version_info__ < (3, 11):
        # Older versions draw Arabic letters unjoined and in the wrong order.
        raise RuntimeError("Arabic charts need matplotlib 3.11 or later")

    rng = random.Random(seed)
    count = bars if bars is not None else rng.randint(2, 12)
    categories = _content.categories(rng, count, language)
    values = _content.values(rng, count)
    title, y_title = _content.titles(rng, language)

    # Of the fonts that come with matplotlib, only DejaVu Sans has Arabic letters.
    with random_text_style(rng, ["DejaVu Sans"] if language == "ar" else _FONTS):
        right_to_left = language == "ar" and rng.random() < 0.5
        figure, axes, patches = _draw(rng, categories, values, title, y_title, right_to_left)
        canvas = FigureCanvasAgg(figure)
        canvas.draw()
        # The layout is final now. Freeze it so saving cannot move anything.
        figure.set_layout_engine("none")
        return _measure(seed, canvas, axes, patches, categories, values, title, y_title)


@contextmanager
def random_text_style(rng, fonts=_FONTS):
    """Pick a font, ignoring the user's own matplotlib settings.

    Otherwise the same seed would draw different charts on different computers.
    """
    with mpl.rc_context():
        mpl.rcdefaults()
        mpl.rcParams["font.family"] = rng.choice(fonts)
        mpl.rcParams["font.size"] = rng.uniform(8, 13)
        yield


def new_figure(rng) -> Figure:
    background = rng.choice(_BACKGROUNDS)
    return Figure(
        figsize=(rng.uniform(4.5, 9), rng.uniform(3.2, 6)),
        dpi=rng.choice([72, 100, 120, 150]),
        facecolor=background,
        layout="constrained",
    )


def _draw(rng, categories, values, title, y_title, right_to_left):
    figure = new_figure(rng)
    axes = figure.add_subplot(facecolor=figure.get_facecolor())

    outlined = rng.random() < 0.3
    patches = axes.bar(
        range(len(values)),
        values,
        width=rng.uniform(0.4, 0.9),
        color=rng.choice(COLOURS),
        edgecolor="black" if outlined else "none",
        linewidth=rng.uniform(0.5, 1.2) if outlined else 0,
        zorder=2,
    )
    axes.set_ylim(0, max(values) * rng.uniform(1.03, 1.3))
    axes.locator_params(axis="y", nbins=rng.randint(4, 9))
    # Without this, matplotlib can print "1e5" above the axis and shorten the
    # tick labels, so a label's text would no longer be the tick's value.
    axes.ticklabel_format(axis="y", style="plain", useOffset=False)

    label_categories(rng, axes, categories)
    add_grid_and_borders(rng, axes)
    value_labels = [f"{v:g}" for v in values]
    if rng.random() < 0.25 and _fits(figure, value_labels):
        axes.bar_label(patches, labels=value_labels, fontsize="small", padding=2)
    if title:
        axes.set_title(title)
    if y_title:
        axes.set_ylabel(y_title)
    if right_to_left:
        axes.invert_xaxis()
        axes.yaxis.tick_right()
        axes.yaxis.set_label_position("right")
        axes.spines["left"].set_visible(axes.spines["right"].get_visible())
        axes.spines["right"].set_visible(True)
    return figure, axes, patches


def label_categories(rng, axes, categories) -> None:
    """Name the positions 0, 1, 2... on the x-axis, tilting labels that don't fit."""
    rotate = rng.random() < 0.2 or not _fits(axes.figure, categories)
    rotation = rng.choice([30, 45, 90]) if rotate else 0
    axes.set_xticks(
        range(len(categories)),
        categories,
        rotation=rotation,
        ha="right" if rotation in (30, 45) else "center",
        rotation_mode="anchor" if rotation in (30, 45) else "default",
    )


def add_grid_and_borders(rng, axes) -> None:
    if rng.random() < 0.5:
        axes.grid(axis="y", color="#CCCCCC", linewidth=0.8, linestyle=rng.choice(["-", "--", ":"]))
    if rng.random() < 0.5:
        axes.spines[["top", "right"]].set_visible(False)


def _fits(figure, labels) -> bool:
    """Estimate whether horizontal labels fit side by side, one per bar."""
    character = 0.68 * mpl.rcParams["font.size"]  # points, about right for the widest font
    slot = 0.8 * figure.get_figwidth() * 72 / len(labels)
    return (max(map(len, labels)) + 1) * character < slot


def _measure(seed, canvas, axes, patches, categories, values, title, y_title) -> Chart:
    width, height = canvas.get_width_height()
    renderer = canvas.get_renderer()

    def box(artist) -> Box:
        # Matplotlib counts pixels up from the bottom, images count down from the top.
        extent = artist.get_window_extent(renderer)
        # Not x0 and x1, which swap places when the x-axis runs from right to left.
        return (
            float(extent.xmin),
            float(height - extent.ymax),
            float(extent.xmax),
            float(height - extent.ymin),
        )

    category_labels = axes.get_xticklabels()
    bars = tuple(
        Bar(category, value, box(patch), box(label))
        for category, value, patch, label in zip(categories, values, patches, category_labels, strict=True)
    )

    low, high = axes.get_ylim()
    ticks = tuple(
        Tick(
            label.get_text().replace("\N{MINUS SIGN}", "-"),
            float(value),
            float(height - axes.transData.transform((0, value))[1]),
            box(label),
        )
        for value, label in zip(axes.get_yticks(), axes.get_yticklabels(), strict=True)
        if low <= value <= high
    )

    buffer = io.BytesIO()
    canvas.print_png(buffer)
    return Chart(seed, buffer.getvalue(), width, height, title, y_title, box(axes.patch), bars, ticks)
