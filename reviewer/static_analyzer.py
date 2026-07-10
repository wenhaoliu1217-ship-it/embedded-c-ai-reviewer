"""Static analysis for embedded C code using cppcheck."""
import subprocess
import json
import os
from typing import List, Dict, Any


class StaticAnalyzer:
    """Runs cppcheck on C/H files and parses the output."""

    EMBEDDED_RULES = [
        "missingInclude",
        "unusedFunction",
        "uninitvar",
        "nullPointer",
        "invalidPointerCast",
        "memleak",
        "resourceLeak",
        "invalidScanfFormatWidth",
        "arithOperationsOnVoidPointer",
        "unknownEvaluationOrder",
        "constParameter",
    ]

    def __init__(self):
        self.cppcheck_version = self._get_cppcheck_version()

    def _get_cppcheck_version(self) -> str:
        try:
            result = subprocess.run(
                ["cppcheck", "--version"],
                capture_output=True,
                text=True,
                check=True,
            )
            return result.stdout.strip()
        except Exception:
            return "unknown"

    def analyze_file(self, file_path: str) -> List[Dict[str, Any]]:
        """Run cppcheck on a single file and return structured issues."""
        if not os.path.exists(file_path):
            return []

        # Run cppcheck with XML output for structured parsing
        cmd = [
            "cppcheck",
            "--enable=all",
            "--suppress=missingIncludeSystem",
            "--xml",
            "--xml-version=2",
            "--error-exitcode=0",
            file_path,
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=False,
            )
        except FileNotFoundError:
            print("[WARN] cppcheck not found. Skipping static analysis.")
            return []

        return self._parse_xml_output(result.stderr, file_path)

    def _parse_xml_output(self, xml_output: str, file_path: str) -> List[Dict[str, Any]]:
        """Parse cppcheck XML output into issue dicts."""
        import xml.etree.ElementTree as ET

        issues = []
        if not xml_output.strip():
            return issues

        try:
            root = ET.fromstring(xml_output)
        except ET.ParseError:
            return issues

        for error in root.iter("error"):
            issue = {
                "file": file_path,
                "severity": error.get("severity", "style"),
                "message": error.get("verbose", error.get("msg", "")),
                "id": error.get("id", ""),
                "line": 0,
                "column": 0,
            }

            location = error.find("location")
            if location is not None:
                issue["line"] = int(location.get("line", 0))
                issue["column"] = int(location.get("column", 0))

            issues.append(issue)

        return issues

    def analyze_files(self, file_paths: List[str]) -> List[Dict[str, Any]]:
        """Run analysis on multiple files."""
        all_issues = []
        for path in file_paths:
            all_issues.extend(self.analyze_file(path))
        return all_issues

    def get_embedded_specific_hints(self, file_path: str) -> List[Dict[str, Any]]:
        """Simple regex-based checks for embedded-specific patterns."""
        import re

        hints = []
        if not os.path.exists(file_path):
            return hints

        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()

        patterns = [
            (r"\bvolatile\b", "Consider whether this variable needs volatile for ISR/shared access"),
            (r"\binterrupt\b|\bIRQHandler\b|\bISR\b", "Verify interrupt handlers are marked correctly and save/restore context"),
            (r"\bmalloc\b|\bfree\b", "Avoid dynamic memory allocation in embedded/real-time contexts"),
            (r"\bwhile\s*\(\s*1\s*\)", "Infinite loops should have a clear exit condition or WDT reset"),
            (r"\b#pragma\s+pack", "Check struct packing alignment matches hardware register layout"),
            (r"\buint8_t\b|\buint16_t\b|\buint32_t\b", "Good: using fixed-width integer types for portability"),
        ]

        for lineno, line in enumerate(lines, start=1):
            for pattern, hint in patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    hints.append({
                        "file": file_path,
                        "line": lineno,
                        "message": hint,
                        "severity": "info",
                        "id": "embedded-hint",
                    })

        return hints
