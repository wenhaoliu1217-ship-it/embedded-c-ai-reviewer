"""Entry point for the embedded C AI code reviewer."""
import os
import sys
from typing import List

from reviewer.static_analyzer import StaticAnalyzer
from reviewer.ai_reviewer import AIReviewer
from reviewer.github_client import GitHubClient


def get_changed_files() -> List[str]:
    """Get list of changed C/H files from environment."""
    changed = os.environ.get("CHANGED_FILES", "")
    if not changed:
        return []
    return [f.strip() for f in changed.split(",") if f.strip().endswith((".c", ".h"))]


def main() -> int:
    print("=" * 60)
    print("Embedded C AI Code Reviewer")
    print("=" * 60)

    # Get changed files
    files = get_changed_files()
    if not files:
        print("[INFO] No C/H files changed in this PR. Exiting.")
        return 0

    print(f"[INFO] Found {len(files)} changed file(s): {files}")

    # Step 1: Static analysis
    analyzer = StaticAnalyzer()
    print(f"[INFO] cppcheck version: {analyzer.cppcheck_version}")

    file_issues_map = {}
    for f in files:
        print(f"\n[INFO] Analyzing: {f}")
        issues = analyzer.analyze_file(f)
        hints = analyzer.get_embedded_specific_hints(f)
        all_issues = issues + hints
        file_issues_map[f] = all_issues
        print(f"  - cppcheck issues: {len(issues)}")
        print(f"  - embedded hints: {len(hints)}")

    total_issues = sum(len(v) for v in file_issues_map.values())
    if total_issues == 0:
        print("\n[INFO] No issues found. Great job!")
        return 0

    print(f"\n[INFO] Total findings: {total_issues}")

    # Step 2: AI review
    try:
        ai = AIReviewer()
    except RuntimeError as e:
        print(f"[ERROR] {e}")
        return 1

    print("\n[INFO] Generating AI review comments...")
    reviews = ai.review_files(file_issues_map)
    print(f"[INFO] Generated {len(reviews)} AI review comment(s)")

    if not reviews:
        print("[INFO] No review comments to post.")
        return 0

    # Step 3: Post to GitHub
    try:
        gh = GitHubClient()
    except RuntimeError as e:
        print(f"[ERROR] {e}")
        return 1

    print("\n[INFO] Posting review comments to PR...")
    gh.post_reviews(reviews)
    gh.post_summary(reviews)

    print("\n[INFO] Done!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
