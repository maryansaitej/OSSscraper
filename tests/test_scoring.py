from datetime import datetime, timezone

from oss_finder.models import Repository
from oss_finder.scoring import (
    beginner_label,
    score_beginner_friendliness,
    score_issue_availability,
    score_tech_relevance,
)


def test_issue_availability_rewards_beginner_labels() -> None:
    assert score_issue_availability(good_first_count=4, help_wanted_count=2, open_issue_count=10) > 50


def test_beginner_label_thresholds() -> None:
    assert beginner_label(80) == "High"
    assert beginner_label(50) == "Medium"
    assert beginner_label(10) == "Low"


def test_beginner_friendliness_scores_docs_and_community() -> None:
    score = score_beginner_friendliness(
        has_contributing=True,
        has_community_links=True,
        readme_summary="Useful README",
        good_first_count=3,
    )

    assert score == 88


def test_tech_relevance_matches_profile_terms() -> None:
    repo = Repository(
        name="websocket-ai-devtool",
        owner="example",
        stars=10,
        forks=2,
        primary_language="Python",
        description="Realtime AI SaaS developer tools",
        repo_url="https://github.com/example/websocket-ai-devtool",
        api_url="https://api.github.com/repos/example/websocket-ai-devtool",
        full_name="example/websocket-ai-devtool",
        last_updated=datetime.now(timezone.utc),
        open_issue_count=1,
        topics=["websocket", "saas"],
    )

    assert score_tech_relevance(repo, "Built for OpenAI automation.") >= 50
