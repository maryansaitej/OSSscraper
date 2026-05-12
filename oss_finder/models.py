from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(slots=True)
class Repository:
    name: str
    owner: str
    stars: int
    forks: int
    primary_language: str | None
    description: str | None
    repo_url: str
    api_url: str
    full_name: str
    last_updated: datetime | None
    open_issue_count: int
    topics: list[str] = field(default_factory=list)
    size_kb: int = 0
    default_branch: str = "main"


@dataclass(slots=True)
class RepositoryAnalysis:
    repository: Repository
    good_first_issue_count: int
    help_wanted_issue_count: int
    has_contributing: bool
    has_community_links: bool
    readme_summary: str
    project_summary: str
    likely_tech_stack: str
    estimated_complexity: str
    possible_beginner_contributions: str
    beginner_friendliness: str
    active_maintainers_score: float
    issue_availability_score: float
    beginner_friendliness_score: float
    tech_relevance_score: float
    total_score: float

    def to_row(self) -> dict[str, object]:
        repo = self.repository
        return {
            "rank_score": round(self.total_score, 2),
            "name": repo.name,
            "owner": repo.owner,
            "stars": repo.stars,
            "forks": repo.forks,
            "primary_language": repo.primary_language or "",
            "description": repo.description or "",
            "repo_url": repo.repo_url,
            "last_updated_date": repo.last_updated.date().isoformat() if repo.last_updated else "",
            "open_issue_count": repo.open_issue_count,
            "good_first_issue_count": self.good_first_issue_count,
            "help_wanted_issue_count": self.help_wanted_issue_count,
            "has_contributing_md": self.has_contributing,
            "has_discord_or_community_links": self.has_community_links,
            "readme_summary": self.readme_summary,
            "estimated_beginner_friendliness": self.beginner_friendliness,
            "project_summary": self.project_summary,
            "likely_tech_stack": self.likely_tech_stack,
            "estimated_complexity": self.estimated_complexity,
            "possible_beginner_contributions": self.possible_beginner_contributions,
            "active_maintainers_score": round(self.active_maintainers_score, 2),
            "issue_availability_score": round(self.issue_availability_score, 2),
            "beginner_friendliness_score": round(self.beginner_friendliness_score, 2),
            "tech_relevance_score": round(self.tech_relevance_score, 2),
        }
