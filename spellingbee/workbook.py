"""Write the event workbook: 3 word sets, homophones, charades and a team tracker."""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.worksheet import Worksheet

from .config import LEVELS, SHOT_TIERS, TRACKER_ROUNDS
from .homophones import HomophoneRow
from .words import SpellingWord

WORD_HEADERS = [
    "Word", "Grade Level", "Part of Speech", "Definition 1", "Definition 2",
    "Origin", "Example 1", "Example 2", "Audio Link",
]
WORD_WIDTHS = [18, 15, 18, 50, 50, 30, 45, 45, 30]
HOMOPHONE_HEADERS = ["Target Word", "Sounds Like", "Part of Speech", "Definition", "Example", "Other Spellings & Meanings"]
HOMOPHONE_WIDTHS = [16, 22, 16, 50, 45, 70]
CHARADES_HEADERS = ["Prompt", "Category", "Team", "Bonus"]
CHARADES_WIDTHS = [35, 14, 12, 12]

RESULTS = ("Correct", "Wrong", "Shot")
RESULT_FILLS = {"Correct": "C6EFCE", "Wrong": "FFC7CE", "Shot": "FFEB9C"}
# One light fill per level, easiest -> hardest.
LEVEL_FILLS = ["E8F5E9", "E3F2FD", "FFF8E1", "F3E5F5", "FBE9E7", "ECEFF1"]

HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill("solid", fgColor="37474F")
WRAP = Alignment(wrap_text=True, vertical="top")


def _fill(hex_color: str) -> PatternFill:
    return PatternFill("solid", fgColor=hex_color)


def _table(ws: Worksheet, headers: list[str], widths: list[int], rows: list[list], row_fills: list[str | None] | None = None):
    ws.append(headers)
    for cell in ws[1]:
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
    for i, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width
    for r, row in enumerate(rows):
        ws.append(row)
        for cell in ws[ws.max_row]:
            cell.alignment = WRAP
            if row_fills and row_fills[r]:
                cell.fill = _fill(row_fills[r])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def word_row(sw: SpellingWord) -> list[str]:
    info = sw.info
    first, second = info.chosen_senses()
    return [
        info.word,
        sw.level,
        info.part_of_speech,
        first.definition,
        second.definition if second else "",
        info.origin,
        first.example,
        second.example if second else "",
        info.audio,
    ]


def _describe(word: str, info) -> str:
    if not info:
        return word
    sense = info.ranked_senses()[0]
    return f"{word} ({sense.pos}): {sense.definition}"


def homophone_row(row: HomophoneRow) -> list[str]:
    sense = row.target.ranked_senses()[0]
    return [
        row.target.word,
        ", ".join(w for w, _ in row.others),
        sense.pos,
        sense.definition,
        sense.example,
        " | ".join(_describe(w, info) for w, info in row.others),
    ]


def add_word_sheet(wb: Workbook, title: str, words: list[SpellingWord]):
    ws = wb.create_sheet(title)
    level_fill = {lvl.name: LEVEL_FILLS[i % len(LEVEL_FILLS)] for i, lvl in enumerate(LEVELS)}
    _table(ws, WORD_HEADERS, WORD_WIDTHS, [word_row(w) for w in words], [level_fill[w.level] for w in words])


def add_tracker(wb: Workbook, teams: list[str], rounds: int = TRACKER_ROUNDS):
    """Leaderboard (formulas) on top, round-by-round result log with dropdowns below."""
    ws = wb.create_sheet("Tracker")
    n = len(teams)
    ws["A1"] = "Team Tracker"
    ws["A1"].font = Font(bold=True, size=14)

    board_header = 3
    log_header = board_header + n + 3
    first_log, last_log = log_header + 1, log_header + rounds

    for col, title in enumerate(["Team", "Points", "Shots", "Next Shot", "Rank"], start=1):
        c = ws.cell(board_header, col, title)
        c.font, c.fill = HEADER_FONT, HEADER_FILL
    points_range = f"$B${board_header + 1}:$B${board_header + n}"
    for i, team in enumerate(teams):
        r = board_header + 1 + i
        col = get_column_letter(2 + i)  # this team's column in the round log
        log = f"{col}${first_log}:{col}${last_log}"
        ws.cell(r, 1, team).font = Font(bold=True)
        ws.cell(r, 2, f'=COUNTIF({log},"Correct")+COUNTIF({log},"Shot")')
        ws.cell(r, 3, f'=COUNTIF({log},"Shot")')
        next_shot = '"No shots left"'
        for limit, label in reversed(SHOT_TIERS):
            next_shot = f'IF(C{r}<{limit},"{label}",{next_shot})'
        ws.cell(r, 4, "=" + next_shot)
        ws.cell(r, 5, f"=RANK(B{r},{points_range})")

    # Rules reminder next to the leaderboard.
    notes_col = 7
    ws.cell(board_header, notes_col, "How to use").font = Font(bold=True)
    notes = [
        "Pick Correct / Wrong / Shot for each team's word in the round log below.",
        "Correct = 1 point. Shot = missed, took the shot, still 1 point. Wrong = 0.",
        "Shots 1-5: one person. 6-8: whole team. 9-10: something gross. Max 10.",
        "Next Shot shows what the team's next shot will be.",
    ]
    for i, note in enumerate(notes, start=1):
        ws.cell(board_header + i, notes_col, note)

    ws.cell(log_header, 1, "Round")
    for i, team in enumerate(teams):
        ws.cell(log_header, 2 + i, team)
    for cell in ws[log_header][: n + 1]:
        cell.font, cell.fill = HEADER_FONT, HEADER_FILL
    for r in range(first_log, last_log + 1):
        ws.cell(r, 1, r - log_header)

    log_area = f"B{first_log}:{get_column_letter(1 + n)}{last_log}"
    dv = DataValidation(type="list", formula1='"' + ",".join(RESULTS) + '"', allow_blank=True)
    dv.add(log_area)
    ws.add_data_validation(dv)
    for result, color in RESULT_FILLS.items():
        ws.conditional_formatting.add(
            log_area, CellIsRule(operator="equal", formula=[f'"{result}"'], fill=_fill(color))
        )

    ws.column_dimensions["A"].width = 16
    for i in range(n):
        ws.column_dimensions[get_column_letter(2 + i)].width = max(15, len(teams[i]) + 2)
    for col in "BCDE"[n:]:  # leaderboard columns not already sized as team columns
        ws.column_dimensions[col].width = 15
    ws.freeze_panes = ws.cell(log_header + 1, 2)


def build_workbook(
    path: Path,
    word_sets: list[list[SpellingWord]],
    homophones: list[HomophoneRow],
    charades: list[tuple[str, str]],
    teams: list[str],
) -> Path:
    wb = Workbook()
    wb.remove(wb.active)
    for i, words in enumerate(word_sets, start=1):
        add_word_sheet(wb, f"Words - Set {i}", words)
    _table(wb.create_sheet("Homophones"), HOMOPHONE_HEADERS, HOMOPHONE_WIDTHS, [homophone_row(h) for h in homophones])
    _table(wb.create_sheet("Charades"), CHARADES_HEADERS, CHARADES_WIDTHS, [[p, c, "", ""] for p, c in charades])
    add_tracker(wb, teams)
    wb.save(path)
    return path
