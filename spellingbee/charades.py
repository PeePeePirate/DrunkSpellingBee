"""Charades prompts: built-in list plus an optional user file."""

from __future__ import annotations

import random
from importlib import resources
from pathlib import Path


def parse_prompts(text: str, default_category: str = "") -> list[tuple[str, str]]:
    """Parse "Category: prompt" (or bare "prompt") lines into (prompt, category) pairs."""
    prompts = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        category, sep, prompt = line.partition(":")
        if sep and prompt.strip():
            prompts.append((prompt.strip(), category.strip()))
        else:
            prompts.append((line, default_category))
    return prompts


def load_prompts(user_file: Path | None = None) -> list[tuple[str, str]]:
    builtin = resources.files("spellingbee").joinpath("data/charades.txt").read_text(encoding="utf-8")
    prompts = parse_prompts(builtin)
    if user_file and user_file.exists():
        prompts += parse_prompts(user_file.read_text(encoding="utf-8"), default_category="Custom")
    seen: set[str] = set()
    unique = []
    for prompt, category in prompts:
        key = prompt.lower()
        if key not in seen:
            seen.add(key)
            unique.append((prompt, category))
    return unique


def pick_charades(count: int, rng: random.Random, user_file: Path | None = None) -> list[tuple[str, str]]:
    prompts = load_prompts(user_file)
    return rng.sample(prompts, min(count, len(prompts)))
