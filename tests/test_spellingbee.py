import random

import openpyxl
import pytest

from spellingbee import config
from spellingbee.charades import load_prompts, parse_prompts, pick_charades
from spellingbee.dictionary import WordInfo, parse
from spellingbee.homophones import load_groups, pick_homophones
from spellingbee.wordpool import inflection_bases, is_inflected, level_for, looks_like_abbreviation
from spellingbee.workbook import build_workbook
from spellingbee.words import pick_word_sets


def entry(word, meanings, **extra):
    return {
        "word": word,
        "phonetics": [{"audio": f"https://example.test/{word}.mp3"}],
        "meanings": [
            {"partOfSpeech": pos, "definitions": [{"definition": d, **({"example": e} if e else {})} for d, e in defs]}
            for pos, defs in meanings
        ],
        **extra,
    }


class FakeDictionary:
    """Stands in for the online dictionary: every word gets a simple definition."""

    def lookup(self, word, strict=True):
        return parse(word, [entry(word, [("noun", [(f"meaning of {word}", f"use {word} here")])])], strict)

    def lookup_many(self, words, on_done=None, strict=True):
        return {w: self.lookup(w, strict) for w in words}


# --- word filters -------------------------------------------------------------------------------

def test_inflections_detected():
    vocab = frozenset({"cat", "run", "bake", "stop", "carry", "jump"})
    for word in ["cats", "running", "baked", "stopped", "carries", "carried", "jumping"]:
        assert is_inflected(word, vocab), word
    assert not is_inflected("glass", vocab)
    assert "run" in inflection_bases("running")


def test_abbreviation_heuristic():
    assert looks_like_abbreviation("pdf")
    assert not looks_like_abbreviation("gym")


def test_levels_get_harder():
    assert level_for("the", 7.7) is None  # too common for any level
    assert level_for("game", 5.5).name == "PreK"
    assert level_for("quaternion", 2.0).name == "Graduate"
    names = [lvl.name for lvl in config.LEVELS]
    assert names == ["PreK", "Kindergarten", "Elementary", "Middle School", "High School", "Graduate"]


# --- dictionary parsing -------------------------------------------------------------------------

def test_examples_stay_with_their_definition():
    info = parse("bake", [entry("bake", [("verb", [("to cook in an oven", "I bake bread"), ("to harden by heat", None)]),
                                          ("noun", [("a baking session", None)])])])
    first, second = info.chosen_senses()
    assert (first.definition, first.example) == ("to cook in an oven", "I bake bread")
    assert second.example in ("", None) or second.definition != first.definition
    for sense in info.senses:
        if sense.definition == "to harden by heat":
            assert sense.example == ""


def test_niche_and_minor_pos_senses_ranked_last():
    info = parse("gross", [entry("gross", [
        ("noun", [("Twelve dozen.", None)]),
        ("adjective", [("(obsolete) Big.", None), ("Disgusting.", "That's gross."), ("Flagrant.", None)]),
    ])])
    assert info.chosen_senses()[0].definition == "Disgusting."
    assert info.ranked_senses()[-1].definition == "(obsolete) Big."


def test_rejects_inflections_proper_nouns_and_mismatches():
    assert parse("cats", [entry("cats", [("noun", [("plural of cat", None)])])]) is None
    assert parse("paris", [entry("paris", [("proper noun", [("Capital of France.", None)])])]) is None
    assert parse("non", [entry("none", [("pronoun", [("Not any.", None)])])]) is None
    assert parse("zzz", None) is None


def test_homophone_mode_keeps_inflections():
    blew = [entry("blew", [("verb", [("simple past of blow", None)])])]
    assert parse("blew", blew) is None
    assert parse("blew", blew, strict=False) is not None


# --- data files ---------------------------------------------------------------------------------

def test_homophone_groups_are_valid():
    groups = load_groups()
    assert len(groups) >= 100
    for g in groups:
        assert len(g) >= 2 and len(set(g)) == len(g), g


def test_charades_parsing(tmp_path):
    assert parse_prompts("Movie: Jaws\nbare prompt\n# comment") == [("Jaws", "Movie"), ("bare prompt", "")]
    user = tmp_path / "charades.txt"
    user.write_text("My custom prompt\nMovie: Jaws\n")
    prompts = load_prompts(user)
    assert ("My custom prompt", "Custom") in prompts
    assert sum(p.lower() == "jaws" for p, _ in prompts) == 1
    assert len(pick_charades(5, random.Random(1), user)) == 5


# --- full workbook ------------------------------------------------------------------------------

@pytest.fixture
def pools():
    return {lvl.name: [(f"{lvl.name[:3].lower()}word{i}", 3.0) for i in range(20)] for lvl in config.LEVELS}


def test_workbook_build(tmp_path, pools):
    rng, used, fake = random.Random(7), set(), FakeDictionary()
    sets = pick_word_sets(3, 4, fake, rng, used, pools=pools)
    homophones = pick_homophones(5, fake, rng, used)
    charades = pick_charades(5, rng)
    teams = ["Alpha", "Bravo", "Charlie", "Delta", "Echo", "Foxtrot"]
    path = build_workbook(tmp_path / "out.xlsx", sets, homophones, charades, teams)

    wb = openpyxl.load_workbook(path)
    assert wb.sheetnames == ["Words - Set 1", "Words - Set 2", "Words - Set 3", "Homophones", "Charades", "Tracker"]

    all_words = []
    for i in range(1, 4):
        ws = wb[f"Words - Set {i}"]
        assert [c.value for c in ws[1]][:3] == ["Word", "Grade Level", "Part of Speech"]
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        assert len(rows) == 4 * len(config.LEVELS)
        levels = [r[1] for r in rows]
        order = [lvl.name for lvl in config.LEVELS]
        assert levels == sorted(levels, key=order.index)  # easiest -> hardest
        assert all(r[0] and r[1] and r[2] for r in rows)  # required columns filled
        all_words += [r[0] for r in rows]
    assert len(all_words) == len(set(all_words))  # no repeats across sets

    assert wb["Homophones"].max_row == 6
    assert wb["Charades"].max_row == 6

    tracker = wb["Tracker"]
    assert tracker["A4"].value == "Alpha"
    assert tracker["B4"].value.startswith("=COUNTIF(")
    assert "Gross shot" in tracker["D4"].value
    assert tracker["E9"].value == "=RANK(B9,$B$4:$B$9)"
    dv = tracker.data_validations.dataValidation[0]
    assert dv.formula1 == '"Correct,Wrong,Shot"'


def test_easy_compounds_detected():
    from spellingbee.wordpool import is_easy_compound

    vocab = frozenset({"pillow", "case", "sphinx"})
    common = {"pillow": 4.0, "case": 5.5}
    assert is_easy_compound("pillowcase", vocab, lambda w: common.get(w, 1.0))
    assert not is_easy_compound("sphingosine", vocab, lambda w: common.get(w, 1.0))
