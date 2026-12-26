"""Damage a whole folder of charts and keep its labels correct."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from ._wear import MOVING_KINDS, Worn, wear


def wear_dataset(source: str | Path, target: str | Path, kind: str, level: int, *, seed: int = 0) -> int:
    """Damage every PNG in `source/images` and write the result to `target`.

    If `source` has a `coco.json` or a barsynth `labels` folder, they are copied
    with every position moved to match. `target` must be empty or not exist yet.
    Returns the number of images.
    """
    source, target = Path(source), Path(target)
    paths = sorted((source / "images").glob("*.png"))
    if not paths:
        raise FileNotFoundError(f"no PNG files in {source / 'images'}")
    if target.exists() and any(target.iterdir()):
        raise FileExistsError(f"{target} is not empty")

    coco = None
    if (source / "coco.json").exists():
        coco = json.loads((source / "coco.json").read_text(encoding="utf-8"))
        _check_coco(coco, {path.name for path in paths}, kind)

    worn = {}
    (target / "images").mkdir(parents=True)
    for number, path in enumerate(paths):
        with Image.open(path) as image:
            result = wear(image, kind, level, seed=seed + number)
        result.image.save(target / "images" / path.name)
        worn[path.name] = (result.matrix, result.image.size)

        labels = source / "labels" / f"{path.stem}.json"
        if labels.exists():
            (target / "labels").mkdir(exist_ok=True)
            moved = _move_labels(json.loads(labels.read_text(encoding="utf-8")), result)
            text = json.dumps(moved, indent=2, ensure_ascii=False)
            (target / "labels" / labels.name).write_text(text, encoding="utf-8")

    if coco is not None:
        (target / "coco.json").write_text(json.dumps(_move_coco(coco, worn)), encoding="utf-8")
    return len(paths)


def _check_coco(coco: dict, names: set[str], kind: str) -> None:
    missing = sorted({image["file_name"] for image in coco["images"]} - names)
    if missing:
        raise FileNotFoundError(f"coco.json lists images that are missing: {', '.join(missing[:5])}")
    if kind in MOVING_KINDS and any(a.get("segmentation") or a.get("keypoints") for a in coco["annotations"]):
        raise ValueError(f"{kind} can move COCO boxes, but not segmentations or keypoints")


def _move_coco(coco: dict, worn: dict) -> dict:
    images, results = [], {}
    for image in coco["images"]:
        matrix, (width, height) = worn[image["file_name"]]
        results[image["id"]] = Worn(None, matrix)
        images.append({**image, "width": width, "height": height})
    annotations = []
    for annotation in coco["annotations"]:
        x, y, width, height = annotation["bbox"]
        left, top, right, bottom = results[annotation["image_id"]].box((x, y, x + width, y + height))
        size = right - left, bottom - top
        annotations.append({**annotation, "bbox": [left, top, *size], "area": size[0] * size[1]})
    return {**coco, "images": images, "annotations": annotations}


def _move_labels(labels: dict, worn: Worn) -> dict:
    """Move the positions in one barsynth label file."""
    left, _, right, _ = labels["plot_box"]

    def move_tick(tick):
        # On a tilted chart a tick's height depends on where along the line you
        # look, so use the end of the plot area nearest to the tick's label.
        label_x = (tick["label_box"][0] + tick["label_box"][2]) / 2
        edge = left if abs(label_x - left) <= abs(label_x - right) else right
        return {**tick, "y": worn.point(edge, tick["y"])[1], "label_box": worn.box(tick["label_box"])}

    width, height = worn.image.size
    return {
        **labels,
        "width": width,
        "height": height,
        "plot_box": worn.box(labels["plot_box"]),
        "bars": [
            {**bar, "box": worn.box(bar["box"]), "label_box": worn.box(bar["label_box"])}
            for bar in labels["bars"]
        ],
        "ticks": [move_tick(tick) for tick in labels["ticks"]],
    }
