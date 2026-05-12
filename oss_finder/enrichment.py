from __future__ import annotations

from oss_finder.github_client import GitHubClient, GitHubApiError
from oss_finder.local_ai import (
    contribution_ideas,
    estimate_complexity,
    has_community_links,
    likely_tech_stack,
    project_summary,
    summarize_readme,
)
from oss_finder.models import Repository, RepositoryAnalysis
from oss_finder.scoring import (
    ScoreWeights,
    beginner_label,
    score_active_maintainers,
    score_beginner_friendliness,
    score_issue_availability,
    score_tech_relevance,
    total_score,
)


CONTRIBUTING_CANDIDATES = [
    "CONTRIBUTING.md",
    "CONTRIBUTING",
    ".github/CONTRIBUTING.md",
    "docs/CONTRIBUTING.md",
]


class RepositoryEnricher:
    def __init__(self, github: GitHubClient, weights: ScoreWeights | None = None) -> None:
        self.github = github
        self.weights = weights or ScoreWeights()

    def enrich(self, repo: Repository) -> RepositoryAnalysis:
        readme = self._best_effort(lambda: self.github.get_readme_text(repo.full_name), "")
        languages = self._best_effort(lambda: self.github.list_languages(repo.full_name), {})
        good_first_count = self._best_effort(
            lambda: self.github.count_issues_with_label(repo.full_name, "good first issue"),
            0,
        )
        help_wanted_count = self._best_effort(
            lambda: self.github.count_issues_with_label(repo.full_name, "help wanted"),
            0,
        )
        has_contributing = self._best_effort(
            lambda: self.github.file_exists(repo.full_name, CONTRIBUTING_CANDIDATES),
            False,
        )

        readme_summary = summarize_readme(readme)
        community_links = has_community_links(readme)
        stack = likely_tech_stack(repo, readme, languages)

        active_score = score_active_maintainers(repo)
        issue_score = score_issue_availability(good_first_count, help_wanted_count, repo.open_issue_count)
        beginner_score = score_beginner_friendliness(
            has_contributing,
            community_links,
            readme_summary,
            good_first_count,
        )
        relevance_score = score_tech_relevance(repo, readme)
        combined_score = total_score(active_score, issue_score, beginner_score, relevance_score, self.weights)

        return RepositoryAnalysis(
            repository=repo,
            good_first_issue_count=good_first_count,
            help_wanted_issue_count=help_wanted_count,
            has_contributing=has_contributing,
            has_community_links=community_links,
            readme_summary=readme_summary,
            project_summary=project_summary(repo, readme),
            likely_tech_stack=stack,
            estimated_complexity=estimate_complexity(repo, stack),
            possible_beginner_contributions=contribution_ideas(repo, readme, good_first_count, help_wanted_count),
            beginner_friendliness=beginner_label(beginner_score),
            active_maintainers_score=active_score,
            issue_availability_score=issue_score,
            beginner_friendliness_score=beginner_score,
            tech_relevance_score=relevance_score,
            total_score=combined_score,
        )

    def _best_effort(self, operation, fallback):
        try:
            return operation()
        except GitHubApiError:
            return fallback
