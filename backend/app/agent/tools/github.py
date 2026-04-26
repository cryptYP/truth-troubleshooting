from __future__ import annotations

import asyncio
import re

import structlog

from app.agent.tools import register
from app.core.config import get_settings

log = structlog.get_logger(__name__)

_GITHUB_RE = re.compile(r"github\.com/([^/]+)/([^/?#]+)")


def _fetch_sync(url: str) -> dict:
    from github import Github, GithubException

    settings = get_settings()
    token = settings.github_token or None

    match = _GITHUB_RE.search(url)
    if not match:
        return {
            "error": f"cannot parse GitHub URL: {url}",
            "url": url,
            "source_id": f"url:{url}",
            "text": "",
        }

    owner, repo_name = match.group(1), match.group(2).rstrip(".git")

    try:
        g = Github(token) if token else Github()
        repo = g.get_repo(f"{owner}/{repo_name}")

        try:
            contributors = list(repo.get_contributors()[:3])
            top_contributors = [
                {"login": c.login, "commits": c.contributions} for c in contributors
            ]
        except GithubException:
            top_contributors = []

        last_push = repo.pushed_at.strftime("%Y-%m-%d") if repo.pushed_at else "unknown"

        summary_lines = [
            f"Repository: {owner}/{repo_name}",
            f"Stars: {repo.stargazers_count}",
            f"Forks: {repo.forks_count}",
            f"Open issues: {repo.open_issues_count}",
            f"Primary language: {repo.language or 'unknown'}",
            f"Last push: {last_push}",
            f"Description: {repo.description or 'none'}",
        ]
        if top_contributors:
            contrib_str = ", ".join(
                f"{c['login']} ({c['commits']} commits)" for c in top_contributors
            )
            summary_lines.append(f"Top contributors: {contrib_str}")

        result = {
            "url": url,
            "stars": repo.stargazers_count,
            "forks": repo.forks_count,
            "open_issues": repo.open_issues_count,
            "description": repo.description or "",
            "language": repo.language or "",
            "last_push": last_push,
            "top_contributors": top_contributors,
            "source_id": f"url:{url}",
            "text": "\n".join(summary_lines),
        }
        log.info(
            "github_repo_metrics.done",
            repo=f"{owner}/{repo_name}",
            stars=repo.stargazers_count,
        )
        return result
    except Exception as exc:
        log.warning("github_repo_metrics.error", url=url, error=str(exc))
        return {"error": str(exc), "url": url, "source_id": f"url:{url}", "text": ""}


@register("github_repo_metrics")
async def github_repo_metrics(url: str) -> dict:
    return await asyncio.to_thread(_fetch_sync, url)
