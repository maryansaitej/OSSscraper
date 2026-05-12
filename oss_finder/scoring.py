from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from oss_finder.models import Repository


@dataclass(frozen=True, slots=True)
class ScoreWeights:
    active_maintainers: float = 0.25
    issue_availability: float = 0.30
    beginner_friendliness: float = 0.30
    tech_relevance: float = 0.15


TECH_RELEVANCE_TERMS = {
    "realtime",
    "real-time",
    "websocket",
    "socket.io",
    "ai",
    "llm",
    "developer tools",
    "developer-tools",
    "devtools",
    "saas",
    "openai",
    "automation",
}


def score_active_maintainers(repo: Repository, now: datetime | None = None) -> float:
    now = now or datetime.now(timezone.utc)
    if not repo.last_updated:
        recency = 0
    else:
        age_days = max(0, (now - repo.last_updated).days)
        if age_days <= 14:
            recency = 45
        elif age_days <= 60:
            recency = 35
        elif age_days <= 180:
            recency = 25
        elif age_days <= 365:
            recency = 12
        else:
            recency = 3

    popularity = min(30, repo.stars / 100)
    fork_signal = min(15, repo.forks / 30)
    issue_signal = 10 if repo.open_issue_count > 0 else 0
    return min(100, recency + popularity + fork_signal + issue_signal)


def score_issue_availability(good_first_count: int, help_wanted_count: int, open_issue_count: int) -> float:
    good_first = min(50, good_first_count * 10)
    help_wanted = min(25, help_wanted_count * 5)
    general = min(25, open_issue_count / 2)
    return min(100, good_first + help_wanted + general)


def score_beginner_friendliness(
    has_contributing: bool,
    has_community_links: bool,
    readme_summary: str,
    good_first_count: int,
) -> float:
    score = 0.0
    if has_contributing:
        score += 30
    if has_community_links:
        score += 20
    if readme_summary:
        score += 20
    score += min(30, good_first_count * 6)
    return min(100, score)


def score_tech_relevance(repo: Repository, readme: str) -> float:
    searchable = f"{repo.name} {repo.description or ''} {' '.join(repo.topics)} {readme}".lower()
    matches = sum(1 for term in TECH_RELEVANCE_TERMS if term in searchable)
    language_bonus = 10 if repo.primary_language in {"Python", "TypeScript", "JavaScript", "Go", "Rust"} else 0
    return min(100, matches * 12 + language_bonus)


def beginner_label(score: float) -> str:
    if score >= 75:
        return "High"
    if score >= 45:
        return "Medium"
    return "Low"


def total_score(
    active_maintainers_score: float,
    issue_availability_score: float,
    beginner_friendliness_score: float,
    tech_relevance_score: float,
    weights: ScoreWeights,
) -> float:
    return (
        active_maintainers_score * weights.active_maintainers
        + issue_availability_score * weights.issue_availability
        + beginner_friendliness_score * weights.beginner_friendliness
        + tech_relevance_score * weights.tech_relevance
    )
