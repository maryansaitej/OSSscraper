from oss_finder.queries import SEARCH_TERMS, build_repository_queries


def test_build_repository_queries_includes_required_terms() -> None:
    queries = build_repository_queries(min_stars=25, language="Python", since_updated="2026-01-01")

    assert len(queries) == len(SEARCH_TERMS)
    assert all("stars:>=25" in query for query in queries)
    assert all("language:Python" in query for query in queries)
    assert all("pushed:>=2026-01-01" in query for query in queries)
    assert any(query.startswith("good first issue") for query in queries)
