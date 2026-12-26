import io
import json
from itertools import pairwise

import numpy as np
import pytest
from matplotlib.image import imread

from barsynth import CATEGORIES, generate, write_dataset
from barsynth.__main__ import main

SEEDS = range(60)


@pytest.fixture(scope="module")
def charts():
    return [generate(seed) for seed in SEEDS]


def test_same_seed_gives_same_chart():
    assert generate(7) == generate(7)
    assert generate(7).png != generate(8).png


def test_user_matplotlib_settings_do_not_change_the_chart():
    import matplotlib as mpl

    expected = generate(3)
    with mpl.rc_context({"font.size": 30, "axes.facecolor": "red"}):
        assert generate(3) == expected
        assert mpl.rcParams["font.size"] == 30


def test_bar_tops_match_values_through_the_axis(charts):
    """Reading the chart back through its ticks must return the labelled values."""
    for chart in charts:
        slope, intercept = np.polyfit([t.y for t in chart.ticks], [t.value for t in chart.ticks], 1)
        largest = max(bar.value for bar in chart.bars)
        for bar in chart.bars:
            assert slope * bar.box[1] + intercept == pytest.approx(bar.value, abs=largest * 1e-6)


def test_boxes_match_the_drawn_pixels(charts):
    """Check the image itself, not only matplotlib's own numbers."""
    for chart in charts:
        image = imread(io.BytesIO(chart.png))[..., :3]
        assert image.shape[:2] == (chart.height, chart.width)
        for bar in chart.bars:
            left, top, right, bottom = bar.box
            if bottom - top < 8:
                continue
            column = image[:, int((left + right) / 2)]
            colour = column[int((top + bottom) / 2)]
            matches = np.abs(column - colour).max(axis=1) < 0.02
            assert matches[int(top) + 3 : int(bottom) - 3].all(), chart.seed
            assert not matches[int(top) - 3], chart.seed


def test_tick_text_is_the_tick_value(charts):
    for chart in charts:
        assert len(chart.ticks) >= 2
        for tick in chart.ticks:
            assert float(tick.text) == pytest.approx(tick.value)


def test_everything_is_inside_the_image(charts):
    for chart in charts:
        boxes = [chart.plot_box]
        boxes += [b for bar in chart.bars for b in (bar.box, bar.label_box)]
        boxes += [tick.label_box for tick in chart.ticks]
        for left, top, right, bottom in boxes:
            assert -1 <= left < right <= chart.width + 1, chart.seed
            assert -1 <= top < bottom <= chart.height + 1, chart.seed


def test_category_labels_are_distinct(charts):
    for chart in charts:
        names = [bar.category for bar in chart.bars]
        assert len(set(names)) == len(names)


def test_horizontal_category_labels_do_not_overlap(charts):
    checked = 0
    for chart in charts:
        boxes = [bar.label_box for bar in chart.bars]
        line = min(t.label_box[3] - t.label_box[1] for t in chart.ticks)
        if max(bottom - top for _, top, _, bottom in boxes) > 1.9 * line:
            continue  # rotated labels
        checked += 1
        assert all(a[2] <= b[0] for a, b in pairwise(boxes)), chart.seed
    assert checked > 10


@pytest.mark.parametrize("bars", [1, 12])
def test_bar_count_can_be_fixed(bars):
    assert len(generate(0, bars=bars).bars) == bars


@pytest.mark.parametrize("bars", [0, 13])
def test_bad_bar_count_is_refused(bars):
    with pytest.raises(ValueError):
        generate(0, bars=bars)


def test_dataset_files_agree(tmp_path):
    folder = write_dataset(tmp_path / "data", 3, seed=10)
    coco = json.loads((folder / "coco.json").read_text())
    assert [c["name"] for c in coco["categories"]] == list(CATEGORIES)
    assert len(coco["images"]) == 3
    for image in coco["images"]:
        assert (folder / "images" / image["file_name"]).is_file()
        labels = json.loads((folder / "labels" / image["file_name"]).with_suffix(".json").read_text())
        boxes = [a for a in coco["annotations"] if a["image_id"] == image["id"]]
        assert len(boxes) == 1 + 2 * len(labels["bars"]) + len(labels["ticks"])
        assert all(a["bbox"][2] > 0 and a["bbox"][3] > 0 for a in boxes)


def test_existing_files_are_never_overwritten(tmp_path, capsys):
    (tmp_path / "mine.txt").write_text("keep")
    assert main([str(tmp_path), "--count", "1"]) == 1
    assert "not empty" in capsys.readouterr().err
    assert (tmp_path / "mine.txt").read_text() == "keep"
