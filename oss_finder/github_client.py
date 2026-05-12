from __future__ import annotations

import base64
import time
from collections.abc import Iterator
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Callable

import requests

from oss_finder.config import Settings
from oss_finder.models import Repository


class GitHubApiError(RuntimeError):
    """Raised when GitHub returns a non-recoverable API error."""


class GitHubClient:
    def __init__(self, settings: Settings, progress: Callable[[str], None] | None = None) -> None:
        self.settings = settings
        self.progress = progress
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "oss-finder/0.1.0",
            }
        )
        if settings.github_token:
            self.session.headers["Authorization"] = f"Bearer {settings.github_token}"

    def search_repositories(self, query: str, max_items: int) -> Iterator[Repository]:
        yielded = 0
        for page in range(1, 11):
            if yielded >= max_items:
                break
            payload = self._request(
                "GET",
                "/search/repositories",
                params={"q": query, "sort": "updated", "order": "desc", "per_page": 50, "page": page},
            )
            items = payload.get("items", [])
            if not items:
                break
            for item in items:
                if yielded >= max_items:
                    break
                yielded += 1
                yield self._repo_from_payload(item)

    def count_issues_with_label(self, full_name: str, label: str) -> int:
        payload = self._request(
            "GET",
            "/search/issues",
            params={"q": f'repo:{full_name} is:issue is:open label:"{label}"', "per_page": 1},
        )
        return int(payload.get("total_count", 0))

    def file_exists(self, full_name: str, candidates: list[str]) -> bool:
        for path in candidates:
            response = self._raw_request("GET", f"/repos/{full_name}/contents/{path}")
            if response.status_code == 200:
                return True
            if response.status_code not in {403, 404}:
                self._raise_for_response(response)
        return False

    def get_readme_text(self, full_name: str) -> str:
        response = self._raw_request("GET", f"/repos/{full_name}/readme")
        if response.status_code == 404:
            return ""
        self._raise_for_response(response)
        payload = response.json()
        content = payload.get("content", "")
        if not content:
            return ""
        try:
            return base64.b64decode(content).decode("utf-8", errors="replace")
        except ValueError:
            return ""

    def list_languages(self, full_name: str) -> dict[str, int]:
        response = self._raw_request("GET", f"/repos/{full_name}/languages")
        if response.status_code == 404:
            return {}
        self._raise_for_response(response)
        return response.json()

    def _request(self, method: str, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        response = self._raw_request(method, path, params=params)
        self._raise_for_response(response)
        return response.json()

    def _raw_request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> requests.Response:
        url = f"{self.settings.github_api_url}{path}"
        last_error: requests.RequestException | None = None
        for attempt in range(1, self.settings.max_retries + 1):
            try:
                response = self.session.request(
                    method,
                    url,
                    params=params,
                    timeout=self.settings.request_timeout_seconds,
                )
                if self._should_retry_response(response) and attempt < self.settings.max_retries:
                    self._sleep_for_retry(response, attempt)
                    continue
                return response
            except requests.RequestException as exc:
                last_error = exc
                if attempt < self.settings.max_retries:
                    time.sleep(self.settings.retry_backoff_seconds * attempt)
        raise GitHubApiError(f"GitHub request failed after retries: {last_error}") from last_error

    def _should_retry_response(self, response: requests.Response) -> bool:
        return response.status_code in {403, 429, 500, 502, 503, 504}

    def _sleep_for_retry(self, response: requests.Response, attempt: int) -> None:
        reset_at = response.headers.get("X-RateLimit-Reset")
        remaining = response.headers.get("X-RateLimit-Remaining")
        if response.status_code in {403, 429} and remaining == "0" and reset_at:
            delay = max(0, int(reset_at) - int(time.time())) + 1
            if delay > self.settings.max_rate_limit_wait_seconds:
                raise GitHubApiError(
                    "GitHub rate limit reached. "
                    f"Reset is in {delay} seconds, which is above the configured "
                    f"OSS_FINDER_MAX_RATE_LIMIT_WAIT_SECONDS={self.settings.max_rate_limit_wait_seconds}. "
                    "Set GITHUB_TOKEN in .env for higher limits, lower --max-repos, or increase the wait setting."
                )
            self._notify(f"GitHub rate limit reached. Waiting {delay} seconds for reset...")
            time.sleep(delay)
            return
        retry_after = response.headers.get("Retry-After")
        if retry_after:
            self._notify(f"GitHub asked us to retry after {retry_after} seconds...")
            time.sleep(float(retry_after))
            return
        self._notify(f"Temporary GitHub API issue. Retrying attempt {attempt + 1}...")
        time.sleep(self.settings.retry_backoff_seconds * attempt)

    def _raise_for_response(self, response: requests.Response) -> None:
        if response.status_code < 400:
            return
        rate_reset = response.headers.get("X-RateLimit-Reset")
        reset_message = ""
        if rate_reset:
            reset_dt = datetime.fromtimestamp(int(rate_reset), tz=timezone.utc)
            reset_message = f" Rate limit resets at {reset_dt.isoformat()}."
        try:
            message = response.json().get("message", response.text)
        except ValueError:
            message = response.text
        raise GitHubApiError(f"GitHub API error {response.status_code}: {message}.{reset_message}")

    def _repo_from_payload(self, item: dict[str, Any]) -> Repository:
        updated = self._parse_datetime(item.get("updated_at"))
        return Repository(
            name=item["name"],
            owner=item["owner"]["login"],
            stars=int(item.get("stargazers_count", 0)),
            forks=int(item.get("forks_count", 0)),
            primary_language=item.get("language"),
            description=item.get("description"),
            repo_url=item["html_url"],
            api_url=item["url"],
            full_name=item["full_name"],
            last_updated=updated,
            open_issue_count=int(item.get("open_issues_count", 0)),
            topics=list(item.get("topics", [])),
            size_kb=int(item.get("size", 0)),
            default_branch=item.get("default_branch") or "main",
        )

    def _parse_datetime(self, value: str | None) -> datetime | None:
        if not value:
            return None
        try:
            return parsedate_to_datetime(value)
        except (TypeError, ValueError):
            return datetime.fromisoformat(value.replace("Z", "+00:00"))

    def _notify(self, message: str) -> None:
        if self.progress:
            self.progress(message)
