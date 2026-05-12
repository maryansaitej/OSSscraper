from __future__ import annotations

import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from oss_finder.models import RepositoryAnalysis


EXPORT_COLUMNS = [
    "rank_score",
    "name",
    "owner",
    "stars",
    "forks",
    "primary_language",
    "description",
    "repo_url",
    "last_updated_date",
    "open_issue_count",
    "good_first_issue_count",
    "help_wanted_issue_count",
    "has_contributing_md",
    "has_discord_or_community_links",
    "readme_summary",
    "estimated_beginner_friendliness",
    "project_summary",
    "likely_tech_stack",
    "estimated_complexity",
    "possible_beginner_contributions",
    "active_maintainers_score",
    "issue_availability_score",
    "beginner_friendliness_score",
    "tech_relevance_score",
]


def export_csv(analyses: list[RepositoryAnalysis], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows = [analysis.to_row() for analysis in analyses]
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=EXPORT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def export_xlsx(analyses: list[RepositoryAnalysis], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Repositories"
    sheet.append(EXPORT_COLUMNS)

    header_fill = PatternFill("solid", fgColor="1F2937")
    for cell in sheet[1]:
        cell.font = Font(color="FFFFFF", bold=True)
        cell.fill = header_fill

    for analysis in analyses:
        row = analysis.to_row()
        sheet.append([row[column] for column in EXPORT_COLUMNS])

    sheet.freeze_panes = "A2"
    for index, column in enumerate(EXPORT_COLUMNS, start=1):
        max_length = max(len(str(sheet.cell(row=row, column=index).value or "")) for row in range(1, sheet.max_row + 1))
        sheet.column_dimensions[get_column_letter(index)].width = min(max(max_length + 2, 12), 60)

    workbook.save(output_path)
