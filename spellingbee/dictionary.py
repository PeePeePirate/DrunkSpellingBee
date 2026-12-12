"""Word lookups against the free dictionaryapi.dev service, with an on-disk cache."""

from __future__ import annotations

import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable
from urllib.parse import quote

import requests

API_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/"
CACHE_DIR = Path(os.environ.get("SPELLINGBEE_CACHE", Path.home() / ".cache" / "spellingbee" / "dictionary"))
WORKERS = 4
MAX_TRIES = 5

# Parts of speech that mean the word isn't a normal spelling word.
EXCLUDED_POS = {"proper noun", "abbreviation", "initialism", "acronym", "symbol", "prefix", "suffix"}

# Definitions that just point at another word (inflections, variant spellings).
_POINTER_DEF = re.compile(
    r"^\(?(plural|simple past|past tense|past participle|present participle|third-person|"
    r"alternative (form|spelling)|obsolete (form|spelling)|archaic (form|spelling)|misspelling|"
    r"abbreviation|initialism|acronym|nonstandard spelling|eye dialect)",
    re.IGNORECASE,
)

# Leading labels that mark a niche or dated sense, e.g. "(computing) ...", "(obsolete) ...".
_NICHE_LABEL = re.compile(
    r"^\([^)]*\b(obsolete|archaic|dated|rare|dialect\w*|slang|vulgar|historical|nautical|computing|"
    r"programming|mathematics|physics|chemistry|biology|botany|zoology|medicine|law|legal|music|sports?|"
    r"military|heraldry|printing|finance|business|uk|us|british|australia\w*|scotland|ireland|"
    r"chiefly|regional|lgbt|internet|gaming|poker|cricket|baseball|golf|religion|christianity)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Sense:
    pos: str
    definition: str
    example: str = ""


@dataclass(frozen=True)
class WordInfo:
    word: str
    parts_of_speech: tuple[str, ...]
    senses: tuple[Sense, ...]
    origin: str = ""
    audio: str = ""

    @property
    def part_of_speech(self) -> str:
        return ", ".join(self.parts_of_speech)

    def ranked_senses(self) -> list[Sense]:
        """Most host-friendly senses first.

        Senses with a niche label ("(computing) ...", "(obsolete) ...") go last. Otherwise the word's main
        part of speech (the one with the most senses: "gross" -> adjective, not "twelve dozen") comes first,
        keeping dictionary order within it.
        """
        counts: dict[str, int] = {}
        for s in self.senses:
            counts[s.pos] = counts.get(s.pos, 0) + 1
        return sorted(
            self.senses,
            key=lambda s: (bool(_NICHE_LABEL.match(s.definition)), -counts[s.pos]),
        )

    def chosen_senses(self) -> tuple[Sense, Sense | None]:
        """The two best senses for Definition 1 and 2.

        Each example always stays with its own definition (the old script could mix them up).
        """
        ranked = self.ranked_senses()
        rest = ranked[1:]
        # Prefer a nearby sense with an example sentence, so the host has one to read out.
        second = next((s for s in rest[:4] if s.example), rest[0] if rest else None)
        return ranked[0], second


def parse(word: str, data, strict: bool = True) -> WordInfo | None:
    """Turn a raw API response into WordInfo, or None if it isn't usable as a spelling word.

    strict=False keeps inflections and variants ("blew" = past tense of blow), for homophones.
    """
    if not isinstance(data, list):
        return None
    senses: list[Sense] = []
    pos_seen: list[str] = []
    origin = audio = ""
    # The API sometimes answers with a different word (e.g. "none" for "non"); keep exact matches only.
    data = [e for e in data if isinstance(e, dict) and (e.get("word") or "").lower() == word.lower()]
    for entry in data:
        origin = origin or (entry.get("origin") or "").strip()
        for ph in entry.get("phonetics") or []:
            audio = audio or (ph.get("audio") or "").strip()
        for meaning in entry.get("meanings") or []:
            pos = (meaning.get("partOfSpeech") or "").strip().lower()
            for d in meaning.get("definitions") or []:
                definition = (d.get("definition") or "").strip()
                if definition:
                    senses.append(Sense(pos, definition, (d.get("example") or "").strip()))
    if not senses:
        return None
    if strict:
        if _POINTER_DEF.match(senses[0].definition):
            return None  # the word is mainly an inflection/variant of another word
        senses = [s for s in senses if not _POINTER_DEF.match(s.definition)]
    senses = [s for s in senses if s.pos not in EXCLUDED_POS]
    if not senses:
        return None
    for s in senses:
        if s.pos and s.pos not in pos_seen:
            pos_seen.append(s.pos)
    if not pos_seen:
        return None
    return WordInfo(word, tuple(pos_seen), tuple(senses), origin, audio)


class Dictionary:
    def __init__(self, cache_dir: Path = CACHE_DIR, session: requests.Session | None = None):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.session = session or requests.Session()
        # The API allows short bursts (~20 requests) then answers 429 with Retry-After (~10s).
        # On a 429 every worker pauses until the window resets instead of each backing off alone.
        self._pause_until = 0.0
        self._lock = threading.Lock()

    def _cache_path(self, word: str) -> Path:
        return self.cache_dir / f"{quote(word, safe='')}.json"

    def _wait_for_window(self):
        with self._lock:
            wait = self._pause_until - time.monotonic()
        if wait > 0:
            time.sleep(wait)

    def raw(self, word: str):
        """Raw JSON for `word` (a list of entries, or None when not found). Raises on network failure."""
        path = self._cache_path(word)
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        errors = 0
        while True:
            self._wait_for_window()
            try:
                resp = self.session.get(API_URL + quote(word, safe=""), timeout=15)
            except requests.RequestException:
                errors += 1
                if errors >= MAX_TRIES:
                    raise
                time.sleep(2**errors)
                continue
            if resp.status_code == 200:
                data = resp.json()
                break
            if resp.status_code == 404:
                data = None
                break
            if resp.status_code == 429:
                retry_after = resp.headers.get("Retry-After", "")
                pause = float(retry_after) if retry_after.isdigit() else 10.0
                with self._lock:
                    self._pause_until = max(self._pause_until, time.monotonic() + pause + 0.5)
                continue
            errors += 1
            if errors >= MAX_TRIES:
                resp.raise_for_status()
            time.sleep(2**errors)
        path.write_text(json.dumps(data), encoding="utf-8")
        return data

    def lookup(self, word: str, strict: bool = True) -> WordInfo | None:
        try:
            return parse(word, self.raw(word), strict)
        except requests.RequestException:
            return None  # transient failure: skip the word, don't cache

    def lookup_many(
        self, words: Iterable[str], on_done: Callable[[], None] | None = None, strict: bool = True
    ) -> dict[str, WordInfo | None]:
        words = list(words)

        def one(w: str):
            info = self.lookup(w, strict)
            if on_done:
                on_done()
            return w, info

        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            return dict(pool.map(one, words))
