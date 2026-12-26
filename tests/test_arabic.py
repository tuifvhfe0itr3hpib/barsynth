import json

import matplotlib as mpl
import numpy as np
import pytest

from barsynth import generate, write_dataset
from barsynth.__main__ import main

can_draw_arabic = mpl.__version_info__ >= (3, 11)
needs_arabic = pytest.mark.skipif(not can_draw_arabic, reason="needs matplotlib 3.11")


@pytest.fixture(scope="module")
def charts():
    return [generate(seed, language="ar") for seed in range(40)]


@needs_arabic
@pytest.mark.filterwarnings("error")  # matplotlib only warns when a font lacks a letter
def test_both_directions_are_drawn_and_values_still_read_back():
    directions = set()
    for seed in range(40):
        chart = generate(seed, language="ar")
        directions.add(chart.bars[0].box[0] < chart.bars[-1].box[0])
        slope, intercept = np.polyfit([t.y for t in chart.ticks], [t.value for t in chart.ticks], 1)
        for bar in chart.bars:
            left, top, right, bottom = bar.box
            assert left < right and top < bottom
            assert slope * top + intercept == pytest.approx(bar.value, rel=1e-3)
            label_centre = (bar.label_box[0] + bar.label_box[2]) / 2
            assert chart.plot_box[0] - 20 < label_centre < chart.plot_box[2] + 20
    assert directions == {True, False}


@needs_arabic
def test_number_labels_are_on_the_side_where_the_chart_starts(charts):
    for chart in charts:
        starts_left = chart.bars[0].box[0] < chart.bars[-1].box[0]
        numbers_left = chart.ticks[0].label_box[0] < chart.plot_box[0]
        assert numbers_left == starts_left, chart.seed


@needs_arabic
def test_labels_are_saved_as_readable_arabic(tmp_path):
    folder = write_dataset(tmp_path / "data", 12, language="ar")
    text = "".join(path.read_text(encoding="utf-8") for path in (folder / "labels").iterdir())
    assert any("\u0600" <= letter <= "\u06ff" for letter in text)
    assert "\\u06" not in text
    json.loads(next((folder / "labels").iterdir()).read_text(encoding="utf-8"))


@pytest.mark.skipif(can_draw_arabic, reason="only for older matplotlib")
def test_old_matplotlib_is_refused(tmp_path, capsys):
    assert main([str(tmp_path / "data"), "--language", "ar"]) == 1
    assert "3.11" in capsys.readouterr().err


def test_unknown_language_is_refused():
    with pytest.raises(ValueError, match="en, ar"):
        generate(0, language="xx")
