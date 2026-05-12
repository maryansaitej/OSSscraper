from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True, slots=True)
class Settings:
    github_token: str | None
    github_api_url: str
    max_repos: int
    output_dir: Path
    request_timeout_seconds: float = 20.0
    max_retries: int = 3
    retry_backoff_seconds: float = 1.5
    max_rate_limit_wait_seconds: int = 120


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        github_token=os.getenv("GITHUB_TOKEN") or None,
        github_api_url=os.getenv("GITHUB_API_URL", "https://api.github.com").rstrip("/"),
        max_repos=int(os.getenv("OSS_FINDER_MAX_REPOS", "50")),
        output_dir=Path(os.getenv("OSS_FINDER_OUTPUT_DIR", "results")),
        max_rate_limit_wait_seconds=int(os.getenv("OSS_FINDER_MAX_RATE_LIMIT_WAIT_SECONDS", "120")),
    )
