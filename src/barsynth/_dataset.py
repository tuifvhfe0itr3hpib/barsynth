"""Write folders of charts and their labels."""

from __future__ import annotations

import json
from pathlib import Path

from ._render import Box, Chart, generate
from ._tricks import TRICKS, generate_trick

CATEGORIES = ("plot_area", "bar", "y_tick_label", "x_tick_label")


def write_dataset(folder: str | Path, count: int, *, seed: int = 0, language: str = "en") -> Path:
    """Write `count` charts, using seeds `seed`, `seed + 1` and so on.

    Creates `images/`, `labels/` and `coco.json` inside `folder`, which must be
    empty or not exist yet, and returns the folder.
    """
    folder = _new_folder(folder, count)
    (folder / "labels").mkdir()

    images, annotations = [], []
    for image_id in range(1, count + 1):
        chart = generate(seed + image_id - 1, language=language)
        name = f"{chart.seed:08d}"
        (folder / "images" / f"{name}.png").write_bytes(chart.png)
        (folder / "labels" / f"{name}.json").write_text(
            json.dumps(chart.labels(), indent=2, ensure_ascii=False), encoding="utf-8"
        )
        images.append(
            {"id": image_id, "file_name": f"{name}.png", "width": chart.width, "height": chart.height}
        )
        for category_id, box in _boxes(chart):
            left, top, right, bottom = box
            annotations.append(
                {
                    "id": len(annotations) + 1,
                    "image_id": image_id,
                    "category_id": category_id,
                    "bbox": [left, top, right - left, bottom - top],
                    "area": (right - left) * (bottom - top),
                    "iscrowd": 0,
                }
            )

    coco = {
        "images": images,
        "annotations": annotations,
        "categories": [{"id": i, "name": name} for i, name in enumerate(CATEGORIES, start=1)],
    }
    (folder / "coco.json").write_text(json.dumps(coco), encoding="utf-8")
    return folder


def write_tricks(folder: str | Path, count: int, *, seed: int = 0) -> Path:
    """Write `count` trick charts, giving each kind an equal share.

    Creates `images/` and `tricks.json`, which maps each file name to its kind
    and the reason to refuse it. `folder` must be empty or not exist yet.
    """
    folder = _new_folder(folder, count)
    kinds = list(TRICKS)
    answers = {}
    for number in range(count):
        trick = generate_trick(seed + number, kind=kinds[number % len(kinds)])
        name = f"{trick.seed:08d}.png"
        (folder / "images" / name).write_bytes(trick.png)
        answers[name] = {"kind": trick.kind, "reason": trick.reason}
    (folder / "tricks.json").write_text(json.dumps(answers, indent=2), encoding="utf-8")
    return folder


def _new_folder(folder: str | Path, count: int) -> Path:
    if count < 1:
        raise ValueError("count must be at least 1")
    folder = Path(folder)
    if folder.exists() and any(folder.iterdir()):
        raise FileExistsError(f"{folder} is not empty")
    (folder / "images").mkdir(parents=True)
    return folder


def _boxes(chart: Chart) -> list[tuple[int, Box]]:
    """Every box in the chart with its COCO category id."""
    return [
        (1, chart.plot_box),
        *((2, bar.box) for bar in chart.bars),
        *((3, tick.label_box) for tick in chart.ticks),
        *((4, bar.label_box) for bar in chart.bars),
    ]
