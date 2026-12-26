"""Damage one image, and work out where every point of it went."""

from __future__ import annotations

import io
import math
import random
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageFilter

Box = tuple[float, float, float, float]

LEVELS = (1, 2, 3, 4, 5)
_IDENTITY = np.eye(3)


@dataclass(frozen=True)
class Worn:
    """A damaged image.

    `matrix` is the 3x3 perspective matrix from old pixel positions to new ones.
    """

    image: Image.Image
    matrix: np.ndarray

    def point(self, x: float, y: float) -> tuple[float, float]:
        """Where a point of the original image is now."""
        new_x, new_y, scale = self.matrix @ (x, y, 1.0)
        return float(new_x / scale), float(new_y / scale)

    def box(self, box: Box) -> Box:
        """The smallest upright box around where `(left, top, right, bottom)` went."""
        left, top, right, bottom = box
        corners = [self.point(x, y) for x in (left, right) for y in (top, bottom)]
        xs, ys = zip(*corners, strict=True)
        return min(xs), min(ys), max(xs), max(ys)


def wear(image: Image.Image, kind: str, level: int, *, seed: int = 0) -> Worn:
    """Damage an image. `kind` is one of `WEAR_KINDS`, `level` goes from 1 (light) to 5 (heavy).

    The same seed gives the same damage. The result is always an RGB image, and
    see-through areas become white.
    """
    if kind not in WEAR_KINDS:
        raise ValueError(f"kind must be one of: {', '.join(WEAR_KINDS)}")
    if level not in LEVELS:
        raise ValueError("level must be a whole number from 1 to 5")
    return WEAR_KINDS[kind](_on_white(image), level - 1, random.Random(seed))


def _on_white(image: Image.Image) -> Image.Image:
    image = image.convert("RGBA")
    background = Image.new("RGBA", image.size, "white")
    return Image.alpha_composite(background, image).convert("RGB")


def _jpeg(image, step, rng):
    file = io.BytesIO()
    image.save(file, "JPEG", quality=(50, 30, 18, 10, 5)[step])
    return Worn(Image.open(file).convert("RGB"), _IDENTITY)


def _blur(image, step, rng):
    return Worn(image.filter(ImageFilter.GaussianBlur((0.6, 1.0, 1.5, 2.2, 3.0)[step])), _IDENTITY)


def _lowres(image, step, rng):
    """Shrink the image and stretch it back, as when a small picture is enlarged."""
    share = (0.75, 0.6, 0.45, 0.35, 0.25)[step]
    small = image.resize([max(1, round(side * share)) for side in image.size], Image.Resampling.BILINEAR)
    return Worn(small.resize(image.size, Image.Resampling.BILINEAR), _IDENTITY)


def _noise(image, step, rng):
    pixels = np.asarray(image, dtype=np.float32)
    grain = np.random.default_rng(rng.getrandbits(32)).normal(0, (6, 12, 20, 32, 48)[step], pixels.shape)
    return Worn(_to_image(pixels + grain), _IDENTITY)


def _faded(image, step, rng):
    """Pull every colour towards white, like an old print."""
    kept = (0.75, 0.6, 0.45, 0.32, 0.2)[step]
    pixels = np.asarray(image, dtype=np.float32)
    return Worn(_to_image(255 - (255 - pixels) * kept), _IDENTITY)


def _shadow(image, step, rng):
    """Darken the image smoothly from one side to the other."""
    width, height = image.size
    angle = rng.uniform(0, 2 * math.pi)
    across = np.linspace(-1, 1, width) * math.cos(angle)
    down = np.linspace(-1, 1, height) * math.sin(angle)
    ramp = across[None, :] + down[:, None]
    ramp = (ramp - ramp.min()) / max(np.ptp(ramp), 1e-9)
    light = 1 - (0.2, 0.35, 0.5, 0.65, 0.8)[step] * ramp
    return Worn(_to_image(np.asarray(image, dtype=np.float32) * light[:, :, None]), _IDENTITY)


def _tilt(image, step, rng):
    """Turn the image, like a page put crooked on a scanner."""
    angle = math.radians((1, 2, 4, 7, 12)[step] * rng.choice([-1, 1]))
    cos, sin = math.cos(angle), math.sin(angle)
    return _move(image, np.array([[cos, -sin, 0], [sin, cos, 0], [0, 0, 1]]))


def _angle(image, step, rng):
    """Push each corner inwards by a random amount, like a photo taken from one side."""
    width, height = image.size
    most = (0.03, 0.06, 0.1, 0.14, 0.18)[step]
    corners = [(0, 0), (width, 0), (width, height), (0, height)]
    moved = []
    for x, y in corners:
        inwards_x = rng.uniform(0.3, 1) * most * width
        inwards_y = rng.uniform(0.3, 1) * most * height
        moved.append((x + (inwards_x if x == 0 else -inwards_x), y + (inwards_y if y == 0 else -inwards_y)))
    return _move(image, _matrix_between(corners, moved))


WEAR_KINDS = {
    "jpeg": _jpeg,
    "blur": _blur,
    "lowres": _lowres,
    "noise": _noise,
    "faded": _faded,
    "shadow": _shadow,
    "tilt": _tilt,
    "angle": _angle,
}
MOVING_KINDS = ("tilt", "angle")
"""The kinds that move things, so that boxes change."""


def _to_image(pixels: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(np.rint(pixels), 0, 255).astype(np.uint8))


def _matrix_between(old, new) -> np.ndarray:
    """The perspective matrix that takes four old points to four new ones."""
    rows, answers = [], []
    for (x, y), (u, v) in zip(old, new, strict=True):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        answers += [u, v]
    return np.append(np.linalg.solve(np.array(rows, float), np.array(answers, float)), 1).reshape(3, 3)


def _move(image: Image.Image, matrix: np.ndarray) -> Worn:
    """Apply a perspective matrix, sizing the new image so that nothing is cut off."""
    left, top, right, bottom = Worn(image, matrix).box((0, 0, *image.size))
    matrix = np.array([[1, 0, -left], [0, 1, -top], [0, 0, 1]]) @ matrix
    size = math.ceil(right - left - 1e-6), math.ceil(bottom - top - 1e-6)
    # Pillow asks where each new pixel came from, which is the opposite direction.
    back = np.linalg.inv(matrix)
    back /= back[2, 2]
    moved = image.transform(
        size,
        Image.Transform.PERSPECTIVE,
        back.flatten()[:8].tolist(),
        Image.Resampling.BICUBIC,
        fillcolor=image.getpixel((0, 0)),
    )
    return Worn(moved, matrix)
