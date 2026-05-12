from __future__ import annotations

from typing import Callable

from oss_finder.enrichment import RepositoryEnricher
from oss_finder.github_client import GitHubClient
from oss_finder.models import Repository, RepositoryAnalysis
from oss_finder.queries import build_repository_queries


class RepositoryDiscovery:
    def __init__(
        self,
        github: GitHubClient,
        enricher: RepositoryEnricher,
        progress: Callable[[str], None] | None = None,
    ) -> None:
        self.github = github
        self.enricher = enricher
        self.progress = progress

    def discover(
        self,
        max_repos: int,
        min_stars: int = 10,
        language: str | None = None,
        since_updated: str | None = None,
    ) -> list[RepositoryAnalysis]:
        repos = self._collect_unique_repositories(max_repos, min_stars, language, since_updated)
        analyses = []
        for index, repo in enumerate(repos, start=1):
            self._notify(f"Enriching {index}/{len(repos)}: {repo.full_name}")
            analyses.append(self.enricher.enrich(repo))
        return sorted(analyses, key=lambda analysis: analysis.total_score, reverse=True)

    def _collect_unique_repositories(
        self,
        max_repos: int,
        min_stars: int,
        language: str | None,
        since_updated: str | None,
    ) -> list[Repository]:
        seen: set[str] = set()
        repos: list[Repository] = []
        per_query_limit = max(10, max_repos)
        for query in build_repository_queries(min_stars=min_stars, language=language, since_updated=since_updated):
            self._notify(f"Searching: {query}")
            for repo in self.github.search_repositories(query, max_items=per_query_limit):
                if repo.full_name in seen:
                    continue
                seen.add(repo.full_name)
                repos.append(repo)
                self._notify(f"Found {len(repos)}/{max_repos}: {repo.full_name}")
                if len(repos) >= max_repos:
                    return repos
        return repos

    def _notify(self, message: str) -> None:
        if self.progress:
            self.progress(message)
