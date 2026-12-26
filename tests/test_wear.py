import json

import numpy as np
import pytest
from PIL import Image, ImageDraw

from barsynth import WEAR_KINDS, wear, wear_dataset
from barsynth._wear import MOVING_KINDS
from barsynth._wear_command import main

BAR = (60, 40, 90, 160)
RED = (220, 0, 0)


def picture():
    image = Image.new("RGB", (200, 180), "white")
    # Pillow includes the last pixel, so stop one short to fill exactly BAR.
    ImageDraw.Draw(image).rectangle((BAR[0], BAR[1], BAR[2] - 1, BAR[3] - 1), fill=RED)
    return image


def red_box(image):
    pixels = np.asarray(image).astype(int)
    rows, columns = np.nonzero((pixels[:, :, 0] - pixels[:, :, 1]) > 110)
    return columns.min(), rows.min(), columns.max() + 1, rows.max() + 1


def dataset(folder):
    (folder / "images").mkdir(parents=True)
    (folder / "labels").mkdir()
    picture().save(folder / "images" / "a.png")
    labels = {
        "seed": 1,
        "width": 200,
        "height": 180,
        "plot_box": [30, 20, 190, 160],
        "bars": [{"category": "يناير", "value": 7.0, "box": list(BAR), "label_box": [60, 162, 90, 172]}],
        "ticks": [{"text": "0", "value": 0.0, "y": 160.0, "label_box": [15, 155, 25, 165]}],
    }
    (folder / "labels" / "a.json").write_text(json.dumps(labels), encoding="utf-8")
    coco = {
        "images": [{"id": 1, "file_name": "a.png", "width": 200, "height": 180}],
        "annotations": [
            {"id": 1, "image_id": 1, "category_id": 2, "bbox": [60, 40, 30, 120], "area": 3600, "iscrowd": 0}
        ],
        "categories": [{"id": 2, "name": "bar"}],
    }
    (folder / "coco.json").write_text(json.dumps(coco), encoding="utf-8")
    return folder


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
@pytest.mark.parametrize("kind", WEAR_KINDS)
def test_box_follows_the_pixels(kind, level):
    for seed in range(4):
        worn = wear(picture(), kind, level, seed=seed)
        if kind in ("noise", "faded", "shadow"):  # colours change too much to find the bar again
            assert worn.box(BAR) == BAR and worn.image.size == (200, 180)
            continue
        slack = 3 if kind in ("jpeg", "blur", "lowres") else 1.5
        assert worn.box(BAR) == pytest.approx(red_box(worn.image), abs=slack)


@pytest.mark.parametrize("kind", WEAR_KINDS)
def test_higher_levels_do_more_damage(kind):
    def damage(level):
        worn = wear(picture(), kind, level, seed=3)
        if kind in MOVING_KINDS:
            return max(abs(a - b) for a, b in zip(worn.box(BAR), BAR, strict=True))
        return np.abs(np.asarray(worn.image, float) - np.asarray(picture(), float)).mean()

    amounts = [damage(level) for level in range(1, 6)]
    assert amounts[0] > 0 and amounts == sorted(amounts)


@pytest.mark.parametrize("kind", WEAR_KINDS)
def test_same_seed_same_result(kind):
    first, second = (wear(picture(), kind, 3, seed=5).image for _ in range(2))
    assert first.tobytes() == second.tobytes()


@pytest.mark.parametrize("kind", MOVING_KINDS)
def test_nothing_is_cut_off(kind):
    for seed in range(20):
        worn = wear(picture(), kind, 5, seed=seed)
        left, top, right, bottom = worn.box((0, 0, 200, 180))
        assert left > -1e-6 and top > -1e-6
        assert right <= worn.image.width + 1e-5 and bottom <= worn.image.height + 1e-5


def test_see_through_becomes_white():
    assert wear(Image.new("RGBA", (9, 9), (0, 0, 0, 0)), "blur", 1).image.getpixel((4, 4)) == (255, 255, 255)


@pytest.mark.parametrize(("kind", "level"), [("rust", 1), ("blur", 0), ("blur", 6)])
def test_bad_arguments(kind, level):
    with pytest.raises(ValueError):
        wear(picture(), kind, level)


@pytest.mark.parametrize("kind", ["blur", "tilt", "angle"])
def test_dataset_labels_agree(tmp_path, kind):
    assert wear_dataset(dataset(tmp_path / "in"), tmp_path / "out", kind, 4) == 1
    labels = json.loads((tmp_path / "out/labels/a.json").read_text(encoding="utf-8"))
    coco = json.loads((tmp_path / "out/coco.json").read_text(encoding="utf-8"))
    with Image.open(tmp_path / "out/images/a.png") as image:
        size, found = image.size, red_box(image)
    assert (labels["width"], labels["height"]) == size
    assert (coco["images"][0]["width"], coco["images"][0]["height"]) == size

    box = labels["bars"][0]["box"]
    assert box == pytest.approx(found, abs=4)
    left, top, width, height = coco["annotations"][0]["bbox"]
    assert [left, top, left + width, top + height] == pytest.approx(box)
    assert coco["annotations"][0]["area"] == pytest.approx(width * height)
    assert labels["bars"][0]["category"] == "يناير" and labels["bars"][0]["value"] == 7.0


def test_tick_uses_the_plot_edge_beside_its_label(tmp_path):
    source = dataset(tmp_path / "in")
    wear_dataset(source, tmp_path / "out", "tilt", 5, seed=2)
    tick = json.loads((tmp_path / "out/labels/a.json").read_text(encoding="utf-8"))["ticks"][0]
    assert tick["y"] == pytest.approx(wear(picture(), "tilt", 5, seed=2).point(30, 160)[1])


def test_images_without_labels(tmp_path):
    (tmp_path / "in/images").mkdir(parents=True)
    picture().save(tmp_path / "in/images/a.png")
    wear_dataset(tmp_path / "in", tmp_path / "out", "jpeg", 2)
    assert [p.name for p in (tmp_path / "out").iterdir()] == ["images"]


def test_segmentations_cannot_be_moved(tmp_path):
    source = dataset(tmp_path / "in")
    coco = json.loads((source / "coco.json").read_text(encoding="utf-8"))
    coco["annotations"][0]["segmentation"] = [[1, 2, 3, 4, 5, 6]]
    (source / "coco.json").write_text(json.dumps(coco), encoding="utf-8")
    with pytest.raises(ValueError, match="segmentations"):
        wear_dataset(source, tmp_path / "out", "tilt", 1)
    assert not (tmp_path / "out").exists()
    wear_dataset(source, tmp_path / "out", "blur", 1)


def test_command_line(tmp_path, capsys):
    source = str(dataset(tmp_path / "in"))
    target = str(tmp_path / "out")
    assert main([source, target, "--kind", "angle", "--level", "2"]) == 0
    assert "Wrote 1 charts" in capsys.readouterr().out
    assert main([source, target, "--kind", "angle", "--level", "2"]) == 1
    assert "is not empty" in capsys.readouterr().err
    assert main([str(tmp_path / "none"), target, "--kind", "blur", "--level", "1"]) == 1
