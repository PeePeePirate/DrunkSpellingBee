"""Pick the spelling word sets: N words per level per set, verified against the dictionary."""

from __future__ import annotations

import random
from dataclasses import dataclass

from .config import LEVELS
from .dictionary import Dictionary, WordInfo
from .wordpool import candidates_by_level, difficulty


@dataclass
class SpellingWord:
    level: str
    info: WordInfo
    zipf: float


class NotEnoughWords(RuntimeError):
    pass


def pick_word_sets(
    num_sets: int,
    words_per_level: int,
    dictionary: Dictionary,
    rng: random.Random,
    used: set[str],
    on_progress=None,
    pools: dict[str, list[tuple[str, float]]] | None = None,
) -> list[list[SpellingWord]]:
    """Return `num_sets` lists, each ordered easiest -> hardest. No word appears twice (tracked in `used`)."""
    pools = pools if pools is not None else candidates_by_level()
    needed_per_level = num_sets * words_per_level
    total = needed_per_level * len(LEVELS)
    sets: list[list[SpellingWord]] = [[] for _ in range(num_sets)]

    done = 0
    for level in LEVELS:
        candidates = [(w, z) for w, z in pools[level.name] if w not in used]
        rng.shuffle(candidates)
        accepted: list[SpellingWord] = []
        pos = 0
        while len(accepted) < needed_per_level:
            if pos >= len(candidates):
                raise NotEnoughWords(
                    f"Only found {len(accepted)} usable '{level.name}' words, needed {needed_per_level}. "
                    "Lower the word count or widen the level's band in config.py."
                )
            # Over-fetch: some candidates fail the dictionary check.
            batch = candidates[pos : pos + int((needed_per_level - len(accepted)) * 1.25) + 3]
            pos += len(batch)
            infos = dictionary.lookup_many([w for w, _ in batch])
            for word, zipf in batch:
                info = infos.get(word)
                if info and len(accepted) < needed_per_level:
                    accepted.append(SpellingWord(level.name, info, zipf))
                    used.add(word)
            if on_progress:
                on_progress(done + len(accepted), total)
        done += len(accepted)
        # Deal words round-robin so every set gets a similar spread, then order each by difficulty.
        for i, sw in enumerate(accepted):
            sets[i % num_sets].append(sw)

    order = {lvl.name: i for i, lvl in enumerate(LEVELS)}
    for s in sets:
        s.sort(key=lambda sw: (order[sw.level], difficulty(sw.info.word, sw.zipf)))
    return sets
