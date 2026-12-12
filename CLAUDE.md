# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## The game

A yearly **Drunk Spelling Bee** party. Players are split into teams (usually 6), and the host reads words that
get harder as the night goes on, from PreK up to Graduate level. Rules as the host runs them:

- Each team gets one try per word. Correct = 1 point.
- Wrong: the team can **take a shot and still earn the point**. Shots escalate: **shots 1–5** one person drinks,
  **6–8** the whole team drinks, **9–10** something gross (hot sauce, mayo, horseradish). Max 10.
- If a team misses and doesn't take the shot, another team can **steal**. If the steal is also wrong, everyone on
  the stealing team drinks.
- Teams can ask for the **part of speech, a sentence, and the definition**. The timer (~45s) pauses while the
  host answers. Not every word is guaranteed to have all three.
- Each team gets 2 **word resets** (swap a word before starting to spell it). Two misses in a row turns on
  **baby mode** (an easier word next round).
- Side rounds: **homophones** (the host reads a definition or sentence and the team must spell the intended
  version: "pear" vs "pair" vs "pare") and **charades**.

The host's full script and past years' spreadsheets live one folder up (`../Spelling Bee Rules.txt`,
`../spelling_bee_<year>.xlsx`). `../WORKFLOW.md` describes those files.

## What the app does

`spellingbee build` writes a single `.xlsx` for event night:

| Sheet | Contents |
|---|---|
| `Words - Set 1..3` | 3 independent spelling lists, each with N words per level, ordered easiest → hardest. Columns: Word, Grade Level, Part of Speech, Definition 1, Definition 2, Origin, Example 1, Example 2, Audio Link |
| `Homophones` | Target word, its sound-alikes, the target's definition and example, and every other spelling's meaning |
| `Charades` | Random prompts plus blank Team / Bonus columns |
| `Tracker` | Leaderboard (points, shots, next shot tier, rank, all formulas) above a round log with a Correct/Wrong/Shot dropdown per team |

## Commands

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
spellingbee build                       # prompts for counts and team names
spellingbee build --year 2027 --words-per-level 33 --teams 6 --seed 42 --yes
pytest                                  # all tests, offline
pytest tests/test_spellingbee.py::test_workbook_build
```

The first full build does ~700 online lookups and takes **~10 minutes** because of the API's rate limit. Results
are cached in `~/.cache/spellingbee/dictionary/` (override with `SPELLINGBEE_CACHE`), so reruns take seconds.

## Architecture

The flow is `cli.py` → `words.py` (uses `wordpool.py` + `dictionary.py`) → `homophones.py` → `charades.py` →
`workbook.py`. A single `used` set is passed through every step so no word appears twice in one file.

- `config.py`: all tunable knobs. `LEVELS` (zipf range + length range per grade), defaults, shot tiers.
- `wordpool.py`: offline candidate generation. `wordfreq` top-200k words ∩ lowercase `english-words` web2
  entries, minus inflections and abbreviations, then bucketed into the **first** level whose band fits.
- `dictionary.py`: `dictionaryapi.dev` client. `parse()` turns raw JSON into `WordInfo`, or `None` if the word
  isn't usable. `ranked_senses()` decides which definitions appear.
- `words.py`: per level, shuffles candidates, verifies them in over-fetched batches, deals accepted words
  round-robin into the 3 sets, then sorts each set by level and a difficulty score.
- `homophones.py`, `data/homophones.csv`: curated groups. Lookups use `strict=False` so inflected spellings
  ("blew", "rowed") are allowed.
- `charades.py`, `data/charades.txt`: built-in `Category: prompt` lines merged with an optional user
  `charades.txt` (ignored by git).
- `workbook.py`: all openpyxl layout. Tracker formulas reference the round log by column, so the leaderboard
  row for team *i* reads log column *B+i*.

## Design decisions (agreed with the owner, Dec 2026)

- **CLI, not GUI/web.** The tool runs once a year, so it should be one command with prompts and the least code to maintain.
- **Difficulty = word frequency + length**, not length alone (2026 picked obscure 3-letter words like "lav").
  Bands live in `config.LEVELS`. Retune them there, not in code. Compounds of two common words
  ("pillowcase") count as more common (`wordpool.is_easy_compound`) so they don't land in Graduate.
- **Grade levels = the 2026 tiers** (PreK, Kindergarten, Elementary, Middle School, High School, Graduate).
- **3 different word sets** per file (main + backups). No repeats *within* a file. Past years are deliberately
  **not** checked.
- **Counts are asked at run time** (words per level, teams + names, homophones, charades). Flags or `--yes`
  skip the prompts.
- **Only Word, Grade Level and Part of Speech are guaranteed.** Every other column may be blank. Words with no
  definition are rejected outright.
- **Filters:** no plurals / -s / -ed / -ing forms, no proper nouns or abbreviations, no undefined words. There's
  deliberately no profanity filter (the owner didn't ask for one).
- **Definitions:** each example stays attached to its own definition (the old script mixed senses).
  Definition 1 comes from the word's main part of speech, with niche-labelled senses ("(computing)",
  "(obsolete)", …) last. Definition 2 prefers a nearby sense that has an example sentence.
- **Homophones are "spell the meant one"**, so each row carries the meaning of every spelling.
- **Charades = built-in list + the user's own file.** No AI generation.
- **Tracker = points + shots.** Result values are exactly `Correct`, `Wrong`, `Shot`. Shot = missed but drank,
  so it still scores a point. Word resets, baby mode and steals are run by the host, not tracked.
- **Free dictionary API, no keys.** The old RapidAPI script was removed. Its key is still in git history and
  must be revoked on RapidAPI.
- The default output is `spelling_bee_<year>.xlsx` in the current directory. The app refuses to overwrite
  without `--force`, which protects past years' files.

## Gotchas

- `dictionaryapi.dev` allows a burst of ~20 requests, then returns 429 with `Retry-After` (~10s).
  `Dictionary._pause_until` makes all worker threads wait together. Don't add per-thread exponential backoff
  back in.
- The API sometimes returns a different word than the one asked for ("none" for "non"). `parse()` keeps only
  entries whose `word` matches exactly.
- Some real words return 404 (e.g. "tow"). Homophone rows then show that spelling without a meaning.
- web2 (1934 Webster) lacks some modern words and includes a few odd ones. The dictionary check is the final
  gate.
- Cached JSON is reused forever. Delete the cache dir to refresh definitions.
