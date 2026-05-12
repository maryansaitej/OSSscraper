from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from oss_finder.config import load_settings
from oss_finder.discovery import RepositoryDiscovery
from oss_finder.enrichment import RepositoryEnricher
from oss_finder.exporters import export_csv, export_xlsx
from oss_finder.github_client import GitHubApiError, GitHubClient
from oss_finder.scoring import ScoreWeights

app = typer.Typer(
    help="Discover and rank beginner-friendly open source repositories on GitHub.",
    no_args_is_help=True,
)


@app.callback()
def main() -> None:
    """Discover and rank beginner-friendly open source repositories on GitHub."""


@app.command()
def find(
    max_repos: Annotated[int | None, typer.Option(help="Maximum unique repositories to export.")] = None,
    output_dir: Annotated[Path | None, typer.Option(help="Directory for CSV and XLSX output.")] = None,
    min_stars: Annotated[int, typer.Option(help="Minimum stars for repository search.")] = 10,
    language: Annotated[str | None, typer.Option(help="Optional GitHub language filter.")] = None,
    since_updated: Annotated[
        str | None,
        typer.Option(help="Optional GitHub pushed date filter, for example 2026-01-01."),
    ] = None,
    active_weight: Annotated[float, typer.Option(help="Weight for maintainer activity score.")] = 0.25,
    issue_weight: Annotated[float, typer.Option(help="Weight for issue availability score.")] = 0.30,
    beginner_weight: Annotated[float, typer.Option(help="Weight for beginner-friendliness score.")] = 0.30,
    relevance_weight: Annotated[float, typer.Option(help="Weight for realtime AI/devtools/SaaS relevance.")] = 0.15,
) -> None:
    settings = load_settings()
    resolved_max = max_repos or settings.max_repos
    resolved_output = output_dir or settings.output_dir
    weights = ScoreWeights(
        active_maintainers=active_weight,
        issue_availability=issue_weight,
        beginner_friendliness=beginner_weight,
        tech_relevance=relevance_weight,
    )

    def progress(message: str) -> None:
        typer.echo(message)

    github = GitHubClient(settings, progress=progress)
    discovery = RepositoryDiscovery(github, RepositoryEnricher(github, weights), progress=progress)

    typer.echo(f"Searching GitHub for up to {resolved_max} beginner-friendly repositories...")
    if not settings.github_token:
        typer.echo("GITHUB_TOKEN is not set. GitHub's anonymous API rate limits may be restrictive.")
        typer.echo("For larger runs, add GITHUB_TOKEN to .env or start with --max-repos 5.")

    try:
        analyses = discovery.discover(
            max_repos=resolved_max,
            min_stars=min_stars,
            language=language,
            since_updated=since_updated,
        )
    except GitHubApiError as exc:
        typer.echo(f"GitHub API request failed: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    csv_path = resolved_output / "repositories.csv"
    xlsx_path = resolved_output / "repositories.xlsx"
    export_csv(analyses, csv_path)
    export_xlsx(analyses, xlsx_path)

    typer.echo(f"Exported {len(analyses)} repositories.")
    typer.echo(f"CSV:  {csv_path}")
    typer.echo(f"XLSX: {xlsx_path}")
    if analyses:
        typer.echo("\nTop repositories:")
        for index, analysis in enumerate(analyses[:5], start=1):
            repo = analysis.repository
            typer.echo(
                f"{index}. {repo.full_name} | score={analysis.total_score:.1f} | "
                f"{analysis.beginner_friendliness} beginner fit | {repo.repo_url}"
            )


if __name__ == "__main__":
    app()
