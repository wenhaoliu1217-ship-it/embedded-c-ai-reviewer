"""AI-powered review generation using Anthropic Claude."""
import os
import json
from typing import List, Dict, Any

from anthropic import Anthropic


class AIReviewer:
    """Generates human-friendly code review comments from static analysis results."""

    SYSTEM_PROMPT = """You are an experienced embedded systems engineer and code reviewer.
Your job is to review C code for embedded systems (microcontrollers, bare-metal, RTOS).
Given static analysis findings and code snippets, produce clear, actionable review comments.

For each issue:
1. Explain the problem in plain language (1-2 sentences)
2. Explain WHY it matters for embedded systems specifically
3. Provide a concrete fix or best-practice recommendation
4. Rate severity: CRITICAL (data loss / hard fault), WARNING (potential bug), or SUGGESTION (style/optimization)

Output format (JSON array):
[{
  "file": "path/to/file.c",
  "line": 42,
  "severity": "WARNING",
  "title": "Missing volatile on shared variable",
  "body": "Detailed explanation...",
  "fix": "Add volatile: extern volatile uint32_t g_flag;"
}]

Be concise but technically precise. Focus on embedded-specific risks: ISR safety, memory constraints, register access, timing, power consumption."""

    def __init__(self):
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY environment variable is required")
        self.client = Anthropic(api_key=api_key)
        self.model = "claude-3-5-sonnet-20241022"

    def review_file(self, file_path: str, issues: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate AI review comments for a single file."""
        if not issues:
            return []

        # Read the file content
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                code = f.read()
        except Exception:
            code = ""

        # Build context
        context = {
            "file": file_path,
            "code": code,
            "issues": issues,
        }

        user_prompt = f"""Please review the following embedded C code file and its static analysis findings.

File: {file_path}

Static Analysis Findings:
{json.dumps(issues, indent=2, ensure_ascii=False)}

Code:
```c
{code}
```

Generate a JSON array of review comments. Each comment must have: file, line, severity, title, body, fix."""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                temperature=0.2,
                system=self.SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_prompt}],
            )
            content = response.content[0].text
            # Extract JSON from the response (Claude may wrap it in markdown)
            json_str = self._extract_json(content)
            reviews = json.loads(json_str)
            return reviews if isinstance(reviews, list) else []
        except Exception as e:
            print(f"[ERROR] AI review failed for {file_path}: {e}")
            return []

    def _extract_json(self, text: str) -> str:
        """Extract JSON array from text, handling markdown code blocks."""
        import re
        # Try to find JSON array in markdown code block
        match = re.search(r"```(?:json)?\s*(\[.*?\])\s*```", text, re.DOTALL)
        if match:
            return match.group(1)
        # Try to find raw JSON array
        match = re.search(r"(\[.*?\])", text, re.DOTALL)
        if match:
            return match.group(1)
        return text

    def review_files(self, file_issues_map: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Review multiple files and aggregate results."""
        all_reviews = []
        for file_path, issues in file_issues_map.items():
            reviews = self.review_file(file_path, issues)
            all_reviews.extend(reviews)
        return all_reviews
