# barsynth

Random bar chart images with the exact value and pixel position of every bar.

![Four generated charts, with the labelled boxes drawn on](docs/examples.png)

Use it to train or test programs that read charts. Every label comes from the
drawing itself, so there is no hand labelling and no third-party data.

## Use it

Install it, then write a dataset:

```
pip install git+https://github.com/tuifvhfe0itr3hpib/barsynth
barsynth charts --count 1000 --seed 0
```

This creates:

- `images/`: one PNG per chart
- `labels/`: one JSON file per chart, with values, text and positions
- `coco.json`: boxes for training an object detector, in COCO format. The
  classes are `plot_area`, `bar`, `y_tick_label` and `x_tick_label`.

Or make charts one at a time in Python:

```python
from barsynth import generate

chart = generate(seed=42)
open("chart.png", "wb").write(chart.png)

for bar in chart.bars:
    print(bar.category, bar.value, bar.box)
```

Boxes are `(left, top, right, bottom)` in pixels from the top left corner.
Each y-axis tick also has its exact pixel height in `tick.y`.

## Trick charts

A good reader should refuse a chart it can't read, instead of guessing. This
makes charts that a reader of simple bar charts should refuse:

```
barsynth tricks --tricks --count 90
```

![Nine trick charts, one of each kind](docs/tricks.png)

There are nine kinds: grouped, stacked and horizontal bars, a log axis, a broken
axis, too few axis numbers, and line, pie and scatter charts. `tricks.json` gives
the kind and the reason for each image. In Python, use `generate_trick(seed=1)`.

## Arabic charts

Add `--language ar`, or use `generate(seed=1, language="ar")`. This needs
matplotlib 3.11 or later. About half of the charts run from right to left, with
the axis numbers on the right.

![Two Arabic bar charts, one right to left](docs/arabic.png)

The words were written by an AI model and have not yet been checked by an Arabic
reader. Numbers use the digits 0 to 9, not ٠ to ٩.

## Worn charts

A program that reads clean charts perfectly may fail on a crooked scan. This
makes a damaged copy of a folder of charts, and moves the labelled boxes to
match:

```
barsynth-wear charts worn --kind tilt --level 3
```

![One chart damaged in eight ways, with its bars still boxed](docs/wear.png)

The kinds are `jpeg`, `blur`, `lowres` (a small picture enlarged), `noise`,
`faded`, `shadow`, `tilt` (crooked on a scanner) and `angle` (photographed from
one side). Levels go from 1 (light) to 5 (heavy). At level 5 some charts can't be
read by a person either.

It works on any folder with PNG files in `images/`, with or without a
`coco.json`. In Python, use `wear(image, "tilt", level=3)`.

## What varies

Number of bars, values, category names, fonts, colours, image size and
resolution, grid lines, borders, label rotation, titles and printed values.

## Limits

- Except for the tricks, it draws one kind of chart: vertical bars, one series, positive values, and a
  linear axis that starts at zero.
- Every chart is drawn by matplotlib. Real charts are messier, so always test
  your reader on real ones too.
- Trick charts are only in English.
- The same seed gives the same chart only with the same matplotlib version.
- The box around a rotated label or a tilted bar is upright, so it includes some
  empty space.
- On a tilted chart the axis lines aren't level. A tick's `y` is its height at the
  side of the plot area where the axis numbers are.
- `tilt` and `angle` can't move COCO segmentations or keypoints. They stop with an
  error if there are any.
- The damage is simulated. For more effects, see
  [Augraphy](https://github.com/sparkfish/augraphy).

## How it was made

Rayan chose the project and its scope. Claude, an AI model by Anthropic, wrote
the first version of the code and tests.

Apache 2.0 licence.
