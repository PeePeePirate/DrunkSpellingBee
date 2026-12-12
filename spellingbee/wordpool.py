"""Build candidate spelling words for each grade level (offline; no dictionary lookups)."""

from functools import lru_cache

from .config import LEVELS, Level

TOP_N = 200_000


@lru_cache(maxsize=1)
def base_words() -> frozenset[str]:
    """Lowercase alphabetic dictionary words. Capitalized-only entries (proper nouns) are excluded."""
    from english_words import get_english_words_set

    words = get_english_words_set(["web2"], lower=False)
    return frozenset(w for w in words if w.isalpha() and w.isascii() and w.islower())


def inflection_bases(word: str) -> list[str]:
    """Possible base forms if `word` is a plural / -s / -ed / -ing form."""
    w = word
    bases: list[str] = []
    if w.endswith("ies"):
        bases.append(w[:-3] + "y")
    if w.endswith("es"):
        bases.append(w[:-2])
    if w.endswith("s") and not w.endswith("ss"):
        bases.append(w[:-1])
    if w.endswith("ied"):
        bases.append(w[:-3] + "y")
    if w.endswith("ed"):
        bases += [w[:-2], w[:-1]]
        if len(w) > 4 and w[-3] == w[-4]:
            bases.append(w[:-3])  # stopped -> stop
    if w.endswith("ing"):
        bases += [w[:-3], w[:-3] + "e"]
        if len(w) > 5 and w[-4] == w[-5]:
            bases.append(w[:-4])  # running -> run
    return [b for b in bases if len(b) >= 3]


def is_inflected(word: str, vocab: frozenset[str]) -> bool:
    return any(b in vocab for b in inflection_bases(word))


def looks_like_abbreviation(word: str) -> bool:
    return not any(c in "aeiouy" for c in word)


COMPOUND_PART_ZIPF = 3.5  # both halves at least this common -> the compound is easy to spell
COMPOUND_BONUS = 1.5  # treat such a compound as this much more common than it really is


def is_easy_compound(word: str, vocab: frozenset[str], zipf_of) -> bool:
    """True for words like "pillowcase" made of two common words: rare and long, but easy to spell."""
    for i in range(3, len(word) - 2):
        a, b = word[:i], word[i:]
        if a in vocab and b in vocab and min(zipf_of(a), zipf_of(b)) >= COMPOUND_PART_ZIPF:
            return True
    return False


def level_for(word: str, zipf: float) -> Level | None:
    for level in LEVELS:
        if level.zipf_min <= zipf <= level.zipf_max and level.len_min <= len(word) <= level.len_max:
            return level
    return None


def difficulty(word: str, zipf: float) -> float:
    """Higher = harder. Used to order words within a level."""
    return -zipf + 0.25 * len(word)


@lru_cache(maxsize=1)
def candidates_by_level() -> dict[str, list[tuple[str, float]]]:
    """{level name: [(word, zipf), ...]} for every word that passes the offline filters."""
    from wordfreq import top_n_list, zipf_frequency

    vocab = base_words()
    pools: dict[str, list[tuple[str, float]]] = {lvl.name: [] for lvl in LEVELS}
    for word in top_n_list("en", TOP_N):
        if len(word) < 3 or word not in vocab:
            continue
        if looks_like_abbreviation(word) or is_inflected(word, vocab):
            continue
        zipf = zipf_frequency(word, "en")
        if zipf < 4.0 and is_easy_compound(word, vocab, lambda w: zipf_frequency(w, "en")):
            zipf = min(zipf + COMPOUND_BONUS, 4.0)
        level = level_for(word, zipf)
        if level:
            pools[level.name].append((word, zipf))
    return pools
