# Drunk Spelling Bee

One command builds the spreadsheet for a Drunk Spelling Bee party: three sets of spelling words that get harder
from PreK to Graduate level, homophones, charades prompts, and a team tracker that keeps score for you.

## How the game works

- Teams take turns spelling words that get harder each level: PreK → Kindergarten → Elementary → Middle
  School → High School → Graduate.
- Spell it right: **1 point**. Spell it wrong: take a **shot** and keep the point anyway.
  - Shots 1–5: one person drinks.
  - Shots 6–8: the whole team drinks.
  - Shots 9–10: something gross.
- Skip the shot and another team can **steal** the word. A wrong steal means the whole stealing team drinks.
- Teams may ask for the **part of speech, a sentence, or the definition**. All three are in the spreadsheet
  when the dictionary has them.
- Each team gets 2 **word resets**. Two misses in a row activates **baby mode**.
- Bonus rounds: **homophones** (spell the version that matches the definition) and **charades**.

## Install

Requires Python 3.10+.

```sh
git clone https://github.com/PeePeePirate/DrunkSpellingBee.git
cd DrunkSpellingBee
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Make this year's spreadsheet

```sh
spellingbee build
```

You'll be asked for:

- words per grade level (default 33, in each of the 3 sets)
- number of teams and their names (default 6)
- number of homophones (default 24) and charades prompts (default 15)

The result is saved as `spelling_bee_<year>.xlsx`.

The first run looks up roughly 700 words online and takes about **10 minutes**, because the free dictionary
limits how fast you can ask. Lookups are cached, so later runs finish in seconds.

### Options

| Option | What it does |
|---|---|
| `--year 2027` | Year used in the file name |
| `--words-per-level 20` | Words per grade level in each set |
| `--teams 6` / `--team-names "Tipsy,Spell Yeah,..."` | Teams on the tracker |
| `--homophones 24` / `--charades 15` | How many of each |
| `--charades-file my_prompts.txt` | Extra charades prompts (default: `charades.txt` in the current folder) |
| `--seed 42` | Rebuild exactly the same spreadsheet later |
| `-o path.xlsx` / `--force` | Output location / overwrite an existing file |
| `-y`, `--yes` | Skip the questions and use defaults |

## What's in the spreadsheet

| Sheet | Use it for |
|---|---|
| **Words - Set 1, 2, 3** | Three different word lists (use one, keep the others as backups). Each row has word, grade level, part of speech, two definitions, origin, two example sentences and a pronunciation audio link. Rows are color-banded by grade. |
| **Homophones** | Read the definition or example; the team must spell *that* version. Other spellings and their meanings are listed so you can judge. |
| **Charades** | Prompts to act out, with blank Team and Bonus columns. |
| **Tracker** | Pick **Correct**, **Wrong** or **Shot** for each team each round. Points, shots taken, what the next shot is, and the leaderboard update automatically. |

Only Word, Grade Level and Part of Speech are guaranteed. Other columns are blank when the dictionary doesn't
have that information.

## Your own charades prompts

Create `charades.txt` in the folder you run the command from, one prompt per line, optionally with a category:

```
Movie: Jaws
Doing the worm
Animal: Platypus
```

These are mixed in with the built-in list. You can add homophone groups by editing
`spellingbee/data/homophones.csv`.

## Tuning difficulty

Each grade level is defined in `spellingbee/config.py` by how common a word is and how long it is:

- the **zipf** score from the `wordfreq` library: 7 is "the", 3 is uncommon, below 2 is rare
- a range of word lengths

If a level feels too easy or too hard, adjust its numbers there.

## Development

```sh
pip install -e '.[dev]'
pytest
```

Tests run offline. Word definitions come from the free [Free Dictionary API](https://dictionaryapi.dev/),
and word frequencies come from [wordfreq](https://github.com/rspeer/wordfreq).
