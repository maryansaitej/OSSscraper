SEARCH_TERMS = [
    "good first issue",
    "help wanted",
    "beginner friendly",
    "realtime",
    "websocket",
    "AI tools",
    "developer tools",
    "SaaS",
]


def build_repository_queries(min_stars: int = 10, language: str | None = None, since_updated: str | None = None) -> list[str]:
    qualifiers = [f"stars:>={min_stars}", "archived:false"]
    if language:
        qualifiers.append(f"language:{language}")
    if since_updated:
        qualifiers.append(f"pushed:>={since_updated}")

    return [f"{term} {' '.join(qualifiers)}" for term in SEARCH_TERMS]
