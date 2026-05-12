from datetime import datetime, timezone

from oss_finder.local_ai import contribution_ideas, has_community_links, likely_tech_stack, summarize_readme
from oss_finder.models import Repository


def make_repo() -> Repository:
    return Repository(
        name="realtime-ai-tools",
        owner="example",
        stars=100,
        forks=20,
        primary_language="TypeScript",
        description="Realtime AI developer tools.",
        repo_url="https://github.com/example/realtime-ai-tools",
        api_url="https://api.github.com/repos/example/realtime-ai-tools",
        full_name="example/realtime-ai-tools",
        last_updated=datetime.now(timezone.utc),
        open_issue_count=12,
        topics=["websocket", "developer-tools", "ai"],
        size_kb=1000,
    )


def test_summarize_readme_strips_markdown() -> None:
    summary = summarize_readme("# Project\n\nA **fast** tool for [developers](https://example.com).")

    assert "fast" in summary
    assert "developers" in summary
    assert "#" not in summary


def test_likely_tech_stack_uses_languages_topics_and_readme() -> None:
    stack = likely_tech_stack(make_repo(), "Built with React and WebSocket support.", {"TypeScript": 10, "Python": 5})

    assert "TypeScript" in stack
    assert "React" in stack
    assert "WebSocket" in stack


def test_has_community_links_detects_discord() -> None:
    assert has_community_links("Join us at https://discord.gg/example")


def test_contribution_ideas_use_issue_signals() -> None:
    ideas = contribution_ideas(make_repo(), "Docs are available.", good_first_count=2, help_wanted_count=1)

    assert "good-first-issue" in ideas
    assert "help-wanted" in ideas
