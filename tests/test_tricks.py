import json
from io import BytesIO

import matplotlib as mpl
import pytest
from matplotlib.image import imread

from barsynth import TRICKS, generate_trick, write_tricks
from barsynth.__main__ import main


@pytest.mark.parametrize("kind", TRICKS)
def test_every_kind_draws_a_readable_image(kind):
    for seed in range(8):
        trick = generate_trick(seed, kind=kind)
        image = imread(BytesIO(trick.png))
        assert image.shape[:2] == (trick.height, trick.width)
        assert image[..., :3].std() > 0.02, "the image is almost blank"
        assert (trick.kind, trick.reason) == (kind, TRICKS[kind])


def test_same_seed_gives_same_trick():
    expected = generate_trick(5)
    with mpl.rc_context({"font.size": 30}):
        assert generate_trick(5) == expected
    assert generate_trick(6) != expected


def test_random_tricks_cover_every_kind():
    assert {generate_trick(seed).kind for seed in range(80)} == set(TRICKS)


def test_unknown_kind_is_refused():
    with pytest.raises(ValueError, match="grouped_bars"):
        generate_trick(0, kind="radar")


def test_folder_has_an_equal_share_of_each_kind(tmp_path):
    folder = tmp_path / "tricks"
    assert main([str(folder), "--tricks", "--count", str(2 * len(TRICKS))]) == 0
    answers = json.loads((folder / "tricks.json").read_text())
    assert sorted(answers) == sorted(path.name for path in (folder / "images").iterdir())
    kinds = [answer["kind"] for answer in answers.values()]
    assert all(kinds.count(kind) == 2 for kind in TRICKS)


def test_tricks_never_overwrite_files(tmp_path):
    (tmp_path / "mine.txt").write_text("keep")
    with pytest.raises(FileExistsError):
        write_tricks(tmp_path, 1)
