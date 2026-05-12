from datetime import datetime, timezone

from openpyxl import load_workbook

from oss_finder.exporters import EXPORT_COLUMNS, export_csv, export_xlsx
from oss_finder.models import Repository, RepositoryAnalysis


def make_analysis() -> RepositoryAnalysis:
    repo = Repository(
        name="repo",
        owner="owner",
        stars=1,
        forks=2,
        primary_language="Python",
        description="A repo",
        repo_url="https://github.com/owner/repo",
        api_url="https://api.github.com/repos/owner/repo",
        full_name="owner/repo",
        last_updated=datetime.now(timezone.utc),
        open_issue_count=3,
    )
    return RepositoryAnalysis(
        repository=repo,
        good_first_issue_count=1,
        help_wanted_issue_count=1,
        has_contributing=True,
        has_community_links=False,
        readme_summary="Summary",
        project_summary="Project summary",
        likely_tech_stack="Python",
        estimated_complexity="Low",
        possible_beginner_contributions="Docs",
        beginner_friendliness="High",
        active_maintainers_score=80,
        issue_availability_score=70,
        beginner_friendliness_score=90,
        tech_relevance_score=60,
        total_score=75,
    )


def test_export_csv(tmp_path) -> None:
    output = tmp_path / "repos.csv"
    export_csv([make_analysis()], output)

    text = output.read_text(encoding="utf-8")
    assert "rank_score" in text
    assert "owner" in text


def test_export_xlsx(tmp_path) -> None:
    output = tmp_path / "repos.xlsx"
    export_xlsx([make_analysis()], output)

    workbook = load_workbook(output)
    sheet = workbook.active
    headers = [cell.value for cell in sheet[1]]
    assert headers == EXPORT_COLUMNS
