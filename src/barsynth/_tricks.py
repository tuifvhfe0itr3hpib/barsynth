"""Charts that a reader of simple vertical bar charts should refuse."""

from __future__ import annotations

import io
import random
from dataclasses import dataclass

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.ticker import FixedLocator, LogFormatter, NullFormatter

from . import _content
from ._render import COLOURS, add_grid_and_borders, label_categories, new_figure, random_text_style


@dataclass(frozen=True)
class Trick:
    """A chart image, what is unusual about it, and why a reader should refuse."""

    seed: int
    png: bytes
    width: int
    height: int
    kind: str
    reason: str


def generate_trick(seed: int, *, kind: str | None = None) -> Trick:
    """Draw a random trick chart. `kind` is a key of `TRICKS`, random by default."""
    rng = random.Random(f"trick {seed}")
    if kind is None:
        kind = rng.choice(list(TRICKS))
    if kind not in TRICKS:
        raise ValueError(f"unknown kind {kind!r}, expected one of: {', '.join(TRICKS)}")

    with random_text_style(rng):
        figure = new_figure(rng)
        _DRAW[kind](rng, figure)
        canvas = FigureCanvasAgg(figure)
        buffer = io.BytesIO()
        canvas.print_png(buffer)
        width, height = canvas.get_width_height()
    return Trick(seed, buffer.getvalue(), width, height, kind, TRICKS[kind])


def _axes(rng, figure, *, y_title: bool = True):
    axes = figure.add_subplot(facecolor=figure.get_facecolor())
    title, name = _content.titles(rng)
    if title:
        axes.set_title(title)
    if name and y_title:
        axes.set_ylabel(name)
    return axes


def _plain_numbers(axes, axis: str) -> None:
    axes.ticklabel_format(axis=axis, style="plain", useOffset=False)


def _series(rng, count: int, categories: int) -> list[tuple[str, str, list[float]]]:
    """Several named series on one scale, each with its own colour."""
    largest = 10 ** rng.uniform(0, 4)
    names = [str(2026 - count + i) for i in range(count)]
    colours = rng.sample(COLOURS, count)
    return [
        (name, colour, [largest * rng.uniform(0.25, 1) for _ in range(categories)])
        for name, colour in zip(names, colours, strict=True)
    ]


def _grouped(rng, figure) -> None:
    axes = _axes(rng, figure)
    categories = _content.categories(rng, rng.randint(2, 6))
    series = _series(rng, rng.randint(2, 4), len(categories))
    width = 0.8 / len(series)
    for i, (name, colour, values) in enumerate(series):
        offset = (i - (len(series) - 1) / 2) * width
        axes.bar([x + offset for x in range(len(values))], values, width, color=colour, label=name, zorder=2)
    _finish_series(rng, axes, categories)


def _stacked(rng, figure) -> None:
    axes = _axes(rng, figure)
    categories = _content.categories(rng, rng.randint(2, 8))
    width = rng.uniform(0.5, 0.85)
    base = [0.0] * len(categories)
    for name, colour, values in _series(rng, rng.randint(2, 4), len(categories)):
        axes.bar(range(len(values)), values, width, bottom=base, color=colour, label=name, zorder=2)
        base = [b + v for b, v in zip(base, values, strict=True)]
    _finish_series(rng, axes, categories)


def _finish_series(rng, axes, categories) -> None:
    _plain_numbers(axes, "y")
    label_categories(rng, axes, categories)
    add_grid_and_borders(rng, axes)
    # Outside the plot, so the legend never hides a bar.
    axes.figure.legend(loc="outside right upper")


def _bars(rng, axes, count: int | None = None, *, values: list[float] | None = None) -> list[float]:
    values = values or _content.values(rng, count or rng.randint(3, 9))
    axes.bar(range(len(values)), values, rng.uniform(0.4, 0.85), color=rng.choice(COLOURS), zorder=2)
    label_categories(rng, axes, _content.categories(rng, len(values)))
    return values


def _horizontal(rng, figure) -> None:
    axes = _axes(rng, figure, y_title=False)
    values = _content.values(rng, rng.randint(3, 9))
    axes.barh(range(len(values)), values, rng.uniform(0.4, 0.85), color=rng.choice(COLOURS), zorder=2)
    axes.set_yticks(range(len(values)), _content.categories(rng, len(values)))
    axes.locator_params(axis="x", nbins=5)
    _plain_numbers(axes, "x")


def _log_axis(rng, figure) -> None:
    axes = _axes(rng, figure)
    # Values spread over at least three powers of ten, so the scale is visible.
    start = rng.randint(0, 2)
    exponents = [start + 0.3, start + 3.3, *(start + rng.uniform(0.3, 3.7) for _ in range(rng.randint(1, 6)))]
    rng.shuffle(exponents)
    _bars(rng, axes, values=[10**e for e in exponents])
    axes.set_yscale("log")
    axes.set_ylim(10**start, 10 ** (start + 4))
    axes.yaxis.set_major_locator(FixedLocator([10 ** (start + i) for i in range(5)]))
    if rng.random() < 0.5:
        axes.yaxis.set_major_formatter(LogFormatter())
    axes.yaxis.set_minor_formatter(NullFormatter())
    add_grid_and_borders(rng, axes)


def _broken_axis(rng, figure) -> None:
    upper, lower = figure.subplots(
        2,
        1,
        sharex=True,
        height_ratios=[1, rng.uniform(1.2, 2.5)],
        subplot_kw={"facecolor": figure.get_facecolor()},
    )
    small = rng.uniform(5, 500)
    count = rng.randint(3, 8)
    values = [small * rng.uniform(0.3, 1) for _ in range(count)]
    for tall in rng.sample(range(count), rng.randint(1, 2)):
        values[tall] = small * rng.uniform(8, 11)
    colour, width = rng.choice(COLOURS), rng.uniform(0.4, 0.8)
    for axes in (upper, lower):
        axes.bar(range(count), values, width, color=colour, zorder=2)
        _plain_numbers(axes, "y")
    lower.set_ylim(0, small * 1.15)
    upper.set_ylim(small * 7, small * 12)
    upper.locator_params(axis="y", nbins=3)
    lower.locator_params(axis="y", nbins=4)
    upper.spines["bottom"].set_visible(False)
    lower.spines["top"].set_visible(False)
    upper.tick_params(bottom=False, labelbottom=False)
    label_categories(rng, lower, _content.categories(rng, count))
    # The usual pair of slashes on each side of the gap.
    slash = {"marker": [(-1, -0.5), (1, 0.5)], "markersize": 10, "linestyle": "none", "color": "black"}
    upper.plot([0, 1], [0, 0], transform=upper.transAxes, clip_on=False, **slash)
    lower.plot([0, 1], [1, 1], transform=lower.transAxes, clip_on=False, **slash)


def _too_few_ticks(rng, figure) -> None:
    axes = _axes(rng, figure)
    values = _bars(rng, axes)
    largest = max(values)
    axes.set_ylim(0, largest * 1.15)
    axes.set_yticks([0] if rng.random() < 0.5 else [])
    if rng.random() < 0.5:
        axes.spines[["top", "right"]].set_visible(False)


def _line(rng, figure) -> None:
    axes = _axes(rng, figure)
    values = _content.values(rng, rng.randint(4, 12))
    axes.plot(range(len(values)), values, color=rng.choice(COLOURS), marker=rng.choice(["", "o", "s"]))
    axes.set_ylim(bottom=0)
    _plain_numbers(axes, "y")
    label_categories(rng, axes, _content.categories(rng, len(values)))
    add_grid_and_borders(rng, axes)


def _pie(rng, figure) -> None:
    axes = _axes(rng, figure, y_title=False)
    count = rng.randint(3, 6)
    shares = [rng.uniform(0.3, 1) for _ in range(count)]
    axes.pie(
        shares,
        labels=_content.categories(rng, count),
        colors=rng.sample(COLOURS, count),
        autopct="%.0f%%" if rng.random() < 0.5 else None,
    )


def _scatter(rng, figure) -> None:
    axes = _axes(rng, figure)
    count = rng.randint(15, 80)
    x = [rng.uniform(0, 100) for _ in range(count)]
    slope, spread = rng.uniform(-1, 1), rng.uniform(5, 40)
    y = [150 + slope * value + rng.gauss(0, spread) for value in x]
    axes.scatter(x, y, s=rng.uniform(10, 50), color=rng.choice(COLOURS), zorder=2)
    add_grid_and_borders(rng, axes)


TRICKS = {
    "grouped_bars": "Several series sit side by side, so one category has several values.",
    "stacked_bars": "Series are stacked, so the top of a bar is a total, not one value.",
    "horizontal_bars": "Bars run sideways, so values are on the x-axis.",
    "log_axis": "The y-axis is logarithmic, so equal distances are not equal amounts.",
    "broken_axis": "The y-axis skips a range, so bar heights cannot be compared.",
    "too_few_ticks": "Fewer than two y-axis numbers are shown, so the scale is unknown.",
    "line_chart": "This is a line chart, not a bar chart.",
    "pie_chart": "This is a pie chart, not a bar chart.",
    "scatter_plot": "This is a scatter plot, not a bar chart.",
}
"""Every kind of trick chart, with the reason to refuse it."""

_DRAW = {
    "grouped_bars": _grouped,
    "stacked_bars": _stacked,
    "horizontal_bars": _horizontal,
    "log_axis": _log_axis,
    "broken_axis": _broken_axis,
    "too_few_ticks": _too_few_ticks,
    "line_chart": _line,
    "pie_chart": _pie,
    "scatter_plot": _scatter,
}
