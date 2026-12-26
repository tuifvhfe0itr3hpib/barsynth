"""Random chart content: what the chart says, before any drawing happens."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class _Words:
    """The words charts are made from, in one language."""

    unordered: list[list[str]]
    ordered: list[list[str]]
    """Sets such as weekdays, where only a run of neighbours makes sense."""
    numbered: str
    """A name for "Group 1", "Group 2" and so on."""
    subjects: list[str]
    units: list[str]
    title: str


WORDS = {
    "en": _Words(
        unordered=[
            ["North", "South", "East", "West", "Central", "Coast", "Highlands", "Islands"],
            ["Apples", "Pears", "Plums", "Grapes", "Melons", "Figs", "Dates", "Limes", "Kiwis"],
            ["Control", "Placebo", "Low dose", "Medium dose", "High dose", "Combined"],
            ["Rail", "Road", "Air", "Sea", "Cycling", "Walking"],
            ["Solar", "Wind", "Hydro", "Nuclear", "Gas", "Coal", "Biomass", "Geothermal"],
        ],
        ordered=[
            ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
            ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
            ["Under 18", "18-24", "25-34", "35-44", "45-54", "55-64", "65 and over"],
        ],
        numbered="Group {}",
        subjects=["Output", "Demand", "Response", "Visitors", "Sales", "Usage", "Score", "Growth"],
        units=["", "%", "units", "thousands", "kg", "hours", "count", "MWh"],
        title="{} by category",
    ),
    "ar": _Words(
        unordered=[
            ["الشمال", "الجنوب", "الشرق", "الغرب", "الوسط", "الساحل"],
            ["تفاح", "موز", "عنب", "تمر", "تين", "برتقال", "رمان", "مانجو"],
            ["شمسية", "رياح", "مائية", "نووية", "غاز", "فحم"],
            ["قطار", "سيارة", "طائرة", "سفينة", "دراجة"],
        ],
        ordered=[
            ["الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت"],
            [
                *["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو"],
                *["يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"],
            ],
        ],
        numbered="المجموعة {}",
        subjects=["المبيعات", "الإنتاج", "الطلب", "الزوار", "الاستخدام"],
        units=["", "%", "كجم", "ساعة", "بالآلاف"],
        title="{} حسب الفئة",
    ),
}


def categories(rng: random.Random, count: int, language: str = "en") -> list[str]:
    """Return `count` distinct category labels, up to 12."""
    words = WORDS[language]
    kind = rng.random()
    if kind < 0.2:
        start = rng.randint(1980, 2025 - count)
        return [str(start + i) for i in range(count)]
    if kind < 0.35:
        return [words.numbered.format(i + 1) for i in range(count)]
    # Months always qualify, so there is always at least one set to choose from.
    names = rng.choice([names for names in words.unordered + words.ordered if len(names) >= count])
    if names in words.ordered:
        start = rng.randint(0, len(names) - count)
        return names[start : start + count]
    return rng.sample(names, count)


def values(rng: random.Random, count: int) -> list[float]:
    """Return positive values that share one order of magnitude.

    Values are rounded before drawing, so the label is exactly what is drawn.
    """
    top = 10 ** rng.uniform(-0.5, 5)
    # Three significant digits at the top of the range.
    decimals = 2 - math.floor(math.log10(top))
    lowest = rng.choice([0.05, 0.2, 0.5])
    return [round(top * rng.uniform(lowest, 1.0), decimals) for _ in range(count)]


def titles(rng: random.Random, language: str = "en") -> tuple[str, str]:
    """Return a chart title and a y-axis title. Either may be empty."""
    words = WORDS[language]
    subject, unit = rng.choice(words.subjects), rng.choice(words.units)
    title = words.title.format(subject) if rng.random() < 0.6 else ""
    axis = f"{subject} ({unit})" if unit else subject
    return title, axis if rng.random() < 0.8 else ""
