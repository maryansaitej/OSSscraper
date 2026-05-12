# OSS Finder

Discover beginner-friendly open source repositories on GitHub, enrich them with local analysis, rank them, and export the results to CSV and XLSX.

## Requirements

- Python 3.14+
- A GitHub token is recommended for higher rate limits.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e ".[dev]"
cp .env.example .env
```

Edit `.env` and set `GITHUB_TOKEN` if you have one.

Without `GITHUB_TOKEN`, GitHub's anonymous API limits can be hit quickly, especially for `--max-repos 50`. The tool prints progress and stops instead of waiting for long rate-limit resets by default. You can change that limit with `OSS_FINDER_MAX_RATE_LIMIT_WAIT_SECONDS`.

## Usage

```bash
oss-finder find --max-repos 50 --output-dir results
```

Useful filters:

```bash
oss-finder find --language Python --since-updated 2026-01-01 --min-stars 25
```

Outputs:

- `results/repositories.csv`
- `results/repositories.xlsx`

## Architecture

The tool is split into small modules:

- `config.py` loads environment variables and runtime defaults.
- `queries.py` builds GitHub searches for good first issue, help wanted, beginner friendly, realtime, websocket, AI tools, developer tools, and SaaS.
- `github_client.py` wraps the GitHub REST API with pagination, retry logic, and rate-limit handling.
- `discovery.py` searches across all queries, deduplicates repositories, and coordinates enrichment.
- `enrichment.py` collects README, labels, issue counts, contributing guide status, community links, and language data.
- `local_ai.py` generates deterministic local summaries, likely stack, complexity, and beginner contribution ideas.
- `scoring.py` ranks projects by maintainer activity, issue availability, beginner friendliness, and relevance to realtime AI/devtools/SaaS.
- `exporters.py` writes clean CSV and XLSX files.

## Scoring

Each repository receives four transparent 0-100 component scores:

- Active maintainers: update recency, stars, forks, and open issue signal.
- Issue availability: good-first-issue, help-wanted, and general open issue volume.
- Beginner friendliness: contributing guide, README summary, community links, and good-first-issue count.
- Tech relevance: realtime, websocket, AI, developer tools, SaaS, and modern language signals.

The default weighted score is:

```text
25% active maintainers
30% issue availability
30% beginner friendliness
15% tech relevance
```

Weights can be changed from the CLI.

## Local Analysis Instead of External AI

This project intentionally avoids external AI calls. It uses deterministic local heuristics to produce:

- short project summary
- likely tech stack
- estimated complexity
- possible beginner contributions

That keeps the tool private, cheap, and usable without an AI API key.
