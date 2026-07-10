"""GitHub API client for posting PR review comments."""
import os
from typing import List, Dict, Any

import requests


class GitHubClient:
    """Posts review comments to a GitHub Pull Request."""

    def __init__(self):
        self.token = os.environ.get("GITHUB_TOKEN")
        self.repo = os.environ.get("REPO")
        self.pr_number = int(os.environ.get("PR_NUMBER", 0))

        if not self.token:
            raise RuntimeError("GITHUB_TOKEN environment variable is required")
        if not self.repo:
            raise RuntimeError("REPO environment variable is required")
        if self.pr_number <= 0:
            raise RuntimeError("PR_NUMBER environment variable is required")

        self.headers = {
            "Authorization": f"token {self.token}",
            "Accept": "application/vnd.github.v3+json",
        }
        self.base_url = f"https://api.github.com/repos/{self.repo}"

    def post_review_comment(self, file_path: str, line: int, body: str) -> bool:
        """Post a single review comment on a specific line."""
        # Get the PR diff to find the correct commit SHA for the comment
        url = f"{self.base_url}/pulls/{self.pr_number}/files"
        resp = requests.get(url, headers=self.headers)
        if resp.status_code != 200:
            print(f"[WARN] Failed to get PR files: {resp.status_code}")
            return False

        files = resp.json()
        target_sha = None
        for f in files:
            if f["filename"] == file_path:
                target_sha = f["sha"]
                break

        if not target_sha:
            print(f"[WARN] File {file_path} not found in PR diff")
            # Post as a general PR comment instead
            return self._post_general_comment(f"**{file_path}:{line}**\n\n{body}")

        # Post as a review comment
        review_url = f"{self.base_url}/pulls/{self.pr_number}/comments"
        payload = {
            "body": body,
            "commit_id": target_sha,
            "path": file_path,
            "line": line,
            "side": "RIGHT",
        }

        resp = requests.post(review_url, headers=self.headers, json=payload)
        if resp.status_code in (201, 200):
            return True
        else:
            print(f"[WARN] Failed to post review comment: {resp.status_code} - {resp.text}")
            return self._post_general_comment(f"**{file_path}:{line}**\n\n{body}")

    def _post_general_comment(self, body: str) -> bool:
        """Fallback: post as a general PR comment."""
        url = f"{self.base_url}/issues/{self.pr_number}/comments"
        resp = requests.post(url, headers=self.headers, json={"body": body})
        return resp.status_code in (201, 200)

    def post_reviews(self, reviews: List[Dict[str, Any]]) -> None:
        """Post multiple review comments."""
        success = 0
        failed = 0

        for review in reviews:
            file_path = review.get("file", "")
            line = review.get("line", 0)
            severity = review.get("severity", "SUGGESTION")
            title = review.get("title", "Review")
            body = review.get("body", "")
            fix = review.get("fix", "")

            # Format the comment body
            emoji = {"CRITICAL": "\U0001F6A8", "WARNING": "\u26A0\uFE0F", "SUGGESTION": "\U0001F4A1"}.get(severity, "\U0001F4A1")
            comment = f"{emoji} **{severity}: {title}**\n\n{body}"
            if fix:
                comment += f"\n\n**\u5EFA\u8bae\u4fee\u590d:**\n```c\n{fix}\n```"

            if self.post_review_comment(file_path, line, comment):
                success += 1
            else:
                failed += 1

        print(f"[INFO] Posted {success} review comments, {failed} failed")

    def post_summary(self, reviews: List[Dict[str, Any]]) -> None:
        """Post a summary comment on the PR."""
        critical = sum(1 for r in reviews if r.get("severity") == "CRITICAL")
        warning = sum(1 for r in reviews if r.get("severity") == "WARNING")
        suggestion = sum(1 for r in reviews if r.get("severity") == "SUGGESTION")

        summary = f"""## \U0001F916 AI \u5D4C\u5165\u5F0F C \u4EE3\u7801\u5BA1\u67E5\u62A5\u544A

| \u7EA7\u522B | \u6570\u91CF |
|---|---|
| \U0001F6A8 CRITICAL | {critical} |
| \u26A0\uFE0F WARNING | {warning} |
| \U0001F4A1 SUGGESTION | {suggestion} |
| **\u603B\u8BA1** | **{len(reviews)}** |

\u7531 [embedded-c-ai-reviewer](https://github.com/{self.repo}) \u81EA\u52A8\u751F\u6210。
"""
        self._post_general_comment(summary)
