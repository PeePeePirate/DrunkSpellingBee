"""Homophone rows: the host reads a definition/sentence, the team spells the intended version."""

from __future__ import annotations

import random
from dataclasses import dataclass
from importlib import resources

from .dictionary import Dictionary, WordInfo


@dataclass
class HomophoneRow:
    target: WordInfo
    others: list[tuple[str, WordInfo | None]]


def load_groups() -> list[list[str]]:
    text = resources.files("spellingbee").joinpath("data/homophones.csv").read_text(encoding="utf-8")
    groups = []
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            words = [w.strip().lower() for w in line.split(",") if w.strip()]
            if len(words) >= 2:
                groups.append(words)
    return groups


def pick_homophones(
    count: int, dictionary: Dictionary, rng: random.Random, used: set[str], on_progress=None
) -> list[HomophoneRow]:
    groups = [g for g in load_groups() if not used.intersection(g)]
    rng.shuffle(groups)
    rows: list[HomophoneRow] = []
    for group in groups:
        if len(rows) >= count:
            break
        infos = dictionary.lookup_many(group, strict=False)
        if on_progress:
            on_progress(len(rows), count)
        candidates = [w for w in group if infos.get(w)]
        if not candidates:
            continue
        target = rng.choice(candidates)
        rows.append(HomophoneRow(infos[target], [(w, infos.get(w)) for w in group if w != target]))
        used.update(group)
    return rows
