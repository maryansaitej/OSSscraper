from __future__ import annotations

import re
from collections import Counter

from oss_finder.models import Repository


STACK_KEYWORDS = {
    "react": "React",
    "next.js": "Next.js",
    "nextjs": "Next.js",
    "vue": "Vue",
    "svelte": "Svelte",
    "django": "Django",
    "fastapi": "FastAPI",
    "flask": "Flask",
    "node": "Node.js",
    "express": "Express",
    "websocket": "WebSocket",
    "socket.io": "Socket.IO",
    "postgres": "PostgreSQL",
    "redis": "Redis",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "openai": "OpenAI",
    "llm": "LLM",
    "typescript": "TypeScript",
    "python": "Python",
}

COMMUNITY_PATTERNS = [
    re.compile(r"discord(?:\.gg|\.com/invite)", re.IGNORECASE),
    re.compile(r"slack\.com|join\.slack", re.IGNORECASE),
    re.compile(r"discourse|community forum|matrix\.to|zulipchat", re.IGNORECASE),
]


def summarize_readme(readme: str, max_words: int = 45) -> str:
    cleaned = _clean_markdown(readme)
    if not cleaned:
        return ""
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    summary = sentences[0] if sentences else cleaned
    words = summary.split()
    return " ".join(words[:max_words])


def project_summary(repo: Repository, readme: str) -> str:
    readme_summary = summarize_readme(readme, max_words=28)
    if repo.description and readme_summary:
        return f"{repo.description.strip()} {readme_summary}".strip()
    return repo.description or readme_summary or "No clear project summary found from repository metadata."


def likely_tech_stack(repo: Repository, readme: str, languages: dict[str, int]) -> str:
    stack = []
    if repo.primary_language:
        stack.append(repo.primary_language)
    stack.extend(lang for lang, _ in Counter(languages).most_common(4) if lang not in stack)

    searchable = f"{readme} {' '.join(repo.topics)} {repo.description or ''}".lower()
    for keyword, label in STACK_KEYWORDS.items():
        if keyword in searchable and label not in stack:
            stack.append(label)

    return ", ".join(stack[:10]) if stack else "Unable to infer from public metadata."


def estimate_complexity(repo: Repository, stack: str) -> str:
    signals = 0
    if repo.stars > 10_000 or repo.forks > 2_000:
        signals += 2
    elif repo.stars > 1_000 or repo.forks > 200:
        signals += 1
    if repo.size_kb > 100_000:
        signals += 2
    elif repo.size_kb > 20_000:
        signals += 1
    if len([part for part in stack.split(",") if part.strip()]) >= 6:
        signals += 1

    if signals >= 4:
        return "High"
    if signals >= 2:
        return "Medium"
    return "Low"


def contribution_ideas(repo: Repository, readme: str, good_first_count: int, help_wanted_count: int) -> str:
    ideas: list[str] = []
    if good_first_count:
        ideas.append("Pick up labeled good-first-issue tasks.")
    if help_wanted_count:
        ideas.append("Triage or implement help-wanted issues.")
    if "documentation" in readme.lower() or "docs" in readme.lower():
        ideas.append("Improve docs, examples, or onboarding notes.")
    if repo.primary_language in {"JavaScript", "TypeScript", "Python"}:
        ideas.append("Add tests around small bug fixes or utilities.")
    if any(topic in {"websocket", "realtime", "saas", "developer-tools", "ai"} for topic in repo.topics):
        ideas.append("Improve integrations, examples, or developer workflow polish.")
    if not ideas:
        ideas.append("Start with docs, small bug reports, reproduction cases, or issue triage.")
    return " ".join(ideas)


def has_community_links(readme: str) -> bool:
    return any(pattern.search(readme) for pattern in COMMUNITY_PATTERNS)


def _clean_markdown(markdown: str) -> str:
    text = re.sub(r"```.*?```", " ", markdown, flags=re.DOTALL)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[#>*_\-|]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()
