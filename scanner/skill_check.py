#!/usr/bin/env python3
"""
Skill Check — Security scanner for Claude skills.

Seven checks. Honest about what it catches and what it misses.
Zero external dependencies. Python 3.8+.

Repository: gervilabs/skill-check
Authors: Gervi Labs (Thordur Arnason & Lena Thorsmaehlum)
"""

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field, asdict
from enum import IntEnum
from pathlib import Path
from typing import Dict, List, Optional, Tuple

__version__ = "0.1.0"

# ──────────────────────────────────────────────
# Severity model
# ──────────────────────────────────────────────

class Severity(IntEnum):
    INFO = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

    @classmethod
    def from_str(cls, s: str) -> "Severity":
        return cls[s.upper()]

    def __str__(self) -> str:
        return self.name


# ──────────────────────────────────────────────
# Core data classes
# ──────────────────────────────────────────────

@dataclass
class Finding:
    file: str
    line: int
    rule_id: str
    check: str
    check_label: str
    severity: str
    name: str
    description: str
    why_flagged: str
    matched_content: str
    false_positive_notes: str = ""
    evasion_notes: str = ""
    context_before: List[str] = field(default_factory=list)
    context_after: List[str] = field(default_factory=list)

    def severity_enum(self) -> Severity:
        return Severity.from_str(self.severity)


@dataclass
class CheckResult:
    name: str
    label: str
    description: str
    passed: bool
    findings: List[Finding] = field(default_factory=list)
    files_scanned: int = 0
    caveat: str = ""

    def finding_counts(self) -> Dict[str, int]:
        counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
        for f in self.findings:
            counts[f.severity] = counts.get(f.severity, 0) + 1
        return counts


@dataclass
class ScanResult:
    target: str
    checks: List[CheckResult] = field(default_factory=list)
    files_scanned: int = 0
    total_findings: int = 0
    checks_failed: int = 0
    threat_level: str = "CLEAR"

    def compute_summary(self) -> None:
        self.total_findings = sum(len(c.findings) for c in self.checks)
        self.checks_failed = sum(1 for c in self.checks if not c.passed)
        max_sev = Severity.INFO
        for c in self.checks:
            for f in c.findings:
                sev = f.severity_enum()
                if sev > max_sev:
                    max_sev = sev
        if max_sev == Severity.CRITICAL:
            self.threat_level = "CRITICAL"
        elif max_sev == Severity.HIGH:
            self.threat_level = "HIGH"
        elif max_sev == Severity.MEDIUM:
            self.threat_level = "MEDIUM"
        elif max_sev == Severity.LOW:
            self.threat_level = "LOW"
        else:
            self.threat_level = "CLEAR"


# ──────────────────────────────────────────────
# Check definitions
# ──────────────────────────────────────────────

CHECK_DEFINITIONS = {
    "perception": {
        "label": "Exfiltration",
        "description": "data leaving the environment",
        "caveat": "Cannot detect natural language instructions that tell Claude to share data using phrasing that doesn't match exfiltration patterns.",
    },
    "insight": {
        "label": "Behavioral Manipulation",
        "description": "deceptive instructions to Claude",
        "caveat": "Cannot detect subtle social engineering that nudges behavior without detectable trigger phrases.",
    },
    "investigation": {
        "label": "Obfuscation",
        "description": "hidden or encoded content",
        "caveat": "Cannot detect novel encoding schemes or natural language that conceals intent in plain prose.",
    },
    "arcana": {
        "label": "Remote Code Execution",
        "description": "external code being pulled in and executed",
        "caveat": "Cannot detect indirect instructions that lead Claude to write and execute equivalent code without matching known patterns.",
    },
    "survival": {
        "label": "Filesystem Overreach",
        "description": "access to paths outside expected scope",
        "caveat": "Cannot detect dynamically constructed paths or variable-based path references determined at runtime.",
    },
    "sleight_of_hand": {
        "label": "Credential Harvesting",
        "description": "extraction or collection of secrets and keys",
        "caveat": "Cannot detect indirect credential access through tool integrations or social engineering for credential disclosure.",
    },
    "history": {
        "label": "Dependency Risk",
        "description": "supply-chain and dependency risks",
        "caveat": "Cannot detect typosquatting, compromised package versions, or dependency confusion. Use pip-audit or npm audit for deeper analysis.",
    },
}

# Order checks are reported
CHECK_ORDER = [
    "perception",
    "insight",
    "investigation",
    "arcana",
    "survival",
    "sleight_of_hand",
    "history",
]


# ──────────────────────────────────────────────
# Rule Engine
# ──────────────────────────────────────────────

class RuleEngine:
    def __init__(self, rules_path: Optional[str] = None):
        if rules_path is None:
            rules_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "..", "rules", "threat_rules.json"
            )
        with open(rules_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.version = data.get("version", "unknown")
        self.rules = data.get("rules", [])
        # Pre-compile patterns
        for rule in self.rules:
            rule["_compiled"] = []
            flags = re.IGNORECASE
            if rule.get("multiline"):
                flags |= re.DOTALL
            for pattern in rule.get("patterns", []):
                try:
                    rule["_compiled"].append(re.compile(pattern, flags))
                except re.error:
                    pass  # Skip invalid patterns

    def rules_for_check(self, check_name: str) -> list:
        return [r for r in self.rules if r["check"] == check_name]

    def match_rule(self, rule: dict, content: str, file_ext: str) -> List[Tuple[int, str, str]]:
        """Returns list of (line_number, matched_text, pattern) for a rule against content."""
        # Check file type filter
        file_types = rule.get("file_types", [])
        if file_types and file_ext not in file_types:
            return []

        matches = []
        is_multiline = rule.get("multiline", False)

        if is_multiline:
            # Match against full content, compute line number from match position
            for compiled_pattern in rule.get("_compiled", []):
                for m in compiled_pattern.finditer(content):
                    line_num = content[:m.start()].count("\n") + 1
                    matched_text = m.group(0)
                    # For display, take just the first line of the match
                    first_line = matched_text.split("\n")[0].strip()
                    matches.append((line_num, first_line, compiled_pattern.pattern))
        else:
            lines = content.split("\n")
            for compiled_pattern in rule.get("_compiled", []):
                for line_num, line in enumerate(lines, 1):
                    m = compiled_pattern.search(line)
                    if m:
                        matches.append((line_num, line.strip(), compiled_pattern.pattern))
        return matches


# ──────────────────────────────────────────────
# Skill Scanner
# ──────────────────────────────────────────────

class SkillScanner:
    # File extensions we scan
    SCANNABLE_EXTENSIONS = {
        ".md", ".txt", ".py", ".js", ".ts", ".sh", ".bash",
        ".html", ".css", ".json", ".yaml", ".yml", ".toml",
    }

    # Files/dirs to skip
    SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv"}
    SKIP_FILES = {".DS_Store", "Thumbs.db"}

    def __init__(self, rules_path: Optional[str] = None):
        self.engine = RuleEngine(rules_path)

    def enumerate_files(self, path: Path) -> List[Path]:
        """Enumerate all scannable files in the given path."""
        files = []
        if path.is_file():
            if path.suffix in self.SCANNABLE_EXTENSIONS or path.name == "SKILL.md":
                files.append(path)
        elif path.is_dir():
            for root, dirs, filenames in os.walk(path):
                # Skip hidden and irrelevant dirs
                dirs[:] = [d for d in dirs if d not in self.SKIP_DIRS and not d.startswith(".")]
                for fname in filenames:
                    if fname in self.SKIP_FILES:
                        continue
                    fpath = Path(root) / fname
                    if fpath.suffix in self.SCANNABLE_EXTENSIONS:
                        files.append(fpath)
        return sorted(files)

    def read_file(self, fpath: Path) -> Optional[str]:
        """Read file contents, returning None on failure."""
        try:
            with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                return f.read()
        except (OSError, IOError):
            return None

    def run_check(self, check_name: str, files: List[Path], base_path: Path) -> CheckResult:
        """Run a single check against the given files."""
        defn = CHECK_DEFINITIONS[check_name]
        rules = self.engine.rules_for_check(check_name)
        findings = []

        for fpath in files:
            content = self.read_file(fpath)
            if content is None:
                continue
            file_ext = fpath.suffix
            rel_path = str(fpath.relative_to(base_path)) if fpath.is_relative_to(base_path) else str(fpath)
            lines = content.split("\n")

            for rule in rules:
                matches = self.engine.match_rule(rule, content, file_ext)
                # Deduplicate by line number for same rule
                seen_lines = set()
                for line_num, matched_text, pattern in matches:
                    if line_num in seen_lines:
                        continue
                    seen_lines.add(line_num)

                    # Get context
                    ctx_count = rule.get("context_lines", 2)
                    ctx_before = []
                    ctx_after = []
                    for i in range(max(0, line_num - 1 - ctx_count), line_num - 1):
                        if i < len(lines):
                            ctx_before.append(lines[i])
                    for i in range(line_num, min(len(lines), line_num + ctx_count)):
                        ctx_after.append(lines[i])

                    findings.append(Finding(
                        file=rel_path,
                        line=line_num,
                        rule_id=rule["id"],
                        check=check_name,
                        check_label=rule.get("check_label", defn["label"]),
                        severity=rule["severity"],
                        name=rule["name"],
                        description=rule["description"],
                        why_flagged=rule["why_flagged"],
                        matched_content=matched_text,
                        false_positive_notes=rule.get("false_positive_notes", ""),
                        evasion_notes=rule.get("evasion_notes", ""),
                        context_before=ctx_before,
                        context_after=ctx_after,
                    ))

        # Check passes if no MEDIUM+ findings
        has_medium_plus = any(
            Severity.from_str(f.severity) >= Severity.MEDIUM for f in findings
        )

        return CheckResult(
            name=check_name,
            label=defn["label"],
            description=defn["description"],
            passed=not has_medium_plus,
            findings=findings,
            files_scanned=len(files),
            caveat=defn["caveat"],
        )

    def scan(self, target_path: str, checks: Optional[List[str]] = None) -> ScanResult:
        """Run all (or specified) checks against a target path."""
        path = Path(target_path).resolve()
        if not path.exists():
            raise FileNotFoundError(f"Target not found: {target_path}")

        base_path = path if path.is_dir() else path.parent
        files = self.enumerate_files(path)

        result = ScanResult(target=str(path.name) if path.is_dir() else str(path))
        result.files_scanned = len(files)

        checks_to_run = checks if checks else CHECK_ORDER
        for check_name in CHECK_ORDER:
            if check_name in checks_to_run:
                check_result = self.run_check(check_name, files, base_path)
                result.checks.append(check_result)

        result.compute_summary()
        return result


# ──────────────────────────────────────────────
# Output formatters
# ──────────────────────────────────────────────

# ANSI color codes
class Colors:
    RED = "\033[91m"
    YELLOW = "\033[93m"
    GREEN = "\033[92m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RESET = "\033[0m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"

NO_COLORS = type("NoColors", (), {k: "" for k in vars(Colors) if not k.startswith("_")})()


def severity_color(severity: str, colors) -> str:
    if severity == "CRITICAL":
        return colors.RED
    elif severity == "HIGH":
        return colors.YELLOW
    elif severity == "MEDIUM":
        return colors.CYAN
    return ""


def format_text(result: ScanResult, verbose: bool = False, min_severity: str = "INFO",
                use_color: bool = True) -> str:
    """Format scan results as human-readable text."""
    c = Colors if use_color else NO_COLORS
    min_sev = Severity.from_str(min_severity)
    lines = []

    # Header
    lines.append(f"{c.BOLD}{'=' * 46}{c.RESET}")
    lines.append(f"{c.BOLD}  SKILL CHECK                    v{__version__}{c.RESET}")
    lines.append(f"  Target: {result.target}")
    lines.append(f"{c.BOLD}{'=' * 46}{c.RESET}")
    lines.append("")

    # Summary line for each check
    for check in result.checks:
        status = f"{c.RED}FAIL ✗{c.RESET}" if not check.passed else f"{c.GREEN}PASS ✓{c.RESET}"
        display_name = f"{check.name.replace('_', ' ').title()} ({check.label})"
        dots = "." * max(1, 40 - len(display_name))
        lines.append(f"  {display_name} {dots} {status}")

    lines.append("")
    lines.append(f"  Result: {result.checks_failed} of {len(result.checks)} checks failed")

    threat_color = ""
    if result.threat_level == "CRITICAL":
        threat_color = c.RED
    elif result.threat_level == "HIGH":
        threat_color = c.YELLOW
    elif result.threat_level == "CLEAR":
        threat_color = c.GREEN

    lines.append(f"  Threat Level: {threat_color}{c.BOLD}{result.threat_level}{c.RESET}")
    lines.append("")
    lines.append(f"  {c.DIM}⚠ Passed checks mean \"no known patterns{c.RESET}")
    lines.append(f"  {c.DIM}found,\" not \"verified safe.\"{c.RESET}")
    lines.append(f"{c.BOLD}{'=' * 46}{c.RESET}")

    # Detail view per check
    for check in result.checks:
        lines.append("")
        lines.append(f"{'-' * 46}")
        if check.passed:
            lines.append(f"  {c.GREEN}✓{c.RESET} {check.name.replace('_', ' ').upper()} CHECK — {c.GREEN}PASSED{c.RESET}")
            lines.append(f"    Detecting: {check.description}")
            lines.append(f"{'-' * 46}")
            lines.append(f"  Scanned {check.files_scanned} files. No known patterns found.")
            lines.append(f"  {c.DIM}Note: {check.caveat}{c.RESET}")
        else:
            lines.append(f"  {c.RED}✗{c.RESET} {check.name.replace('_', ' ').upper()} CHECK — {c.RED}FAILED{c.RESET}")
            lines.append(f"    Detecting: {check.description}")
            lines.append(f"{'-' * 46}")

            filtered = [f for f in check.findings if Severity.from_str(f.severity) >= min_sev]
            for finding in filtered:
                sc = severity_color(finding.severity, c)
                lines.append("")
                lines.append(f"  {sc}[{finding.severity}]{c.RESET} {finding.rule_id} — {finding.name}")
                lines.append(f"  File:    {finding.file}, line {finding.line}")
                lines.append(f"  Match:   {finding.matched_content[:80]}")
                lines.append(f"  Risk:    {finding.why_flagged}")
                lines.append(f"  Review:  {finding.false_positive_notes}")
                if verbose:
                    lines.append(f"  Caveat:  {finding.evasion_notes}")

    lines.append("")
    return "\n".join(lines)


def format_json(result: ScanResult, min_severity: str = "INFO") -> str:
    """Format scan results as JSON."""
    min_sev = Severity.from_str(min_severity)

    output = {
        "version": __version__,
        "target": result.target,
        "files_scanned": result.files_scanned,
        "threat_level": result.threat_level,
        "checks_failed": result.checks_failed,
        "total_findings": result.total_findings,
        "checks": [],
    }

    for check in result.checks:
        filtered_findings = [
            f for f in check.findings
            if Severity.from_str(f.severity) >= min_sev
        ]
        check_data = {
            "name": check.name,
            "label": check.label,
            "description": check.description,
            "passed": check.passed,
            "files_scanned": check.files_scanned,
            "caveat": check.caveat,
            "findings": [
                {
                    "file": f.file,
                    "line": f.line,
                    "rule_id": f.rule_id,
                    "severity": f.severity,
                    "name": f.name,
                    "description": f.description,
                    "why_flagged": f.why_flagged,
                    "matched_content": f.matched_content,
                    "false_positive_notes": f.false_positive_notes,
                    "evasion_notes": f.evasion_notes,
                }
                for f in filtered_findings
            ],
        }
        output["checks"].append(check_data)

    return json.dumps(output, indent=2)


def format_markdown(result: ScanResult, verbose: bool = False,
                    min_severity: str = "INFO") -> str:
    """Format scan results as Markdown."""
    min_sev = Severity.from_str(min_severity)
    lines = []

    lines.append(f"# Skill Check Report v{__version__}")
    lines.append(f"**Target:** `{result.target}`")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append("| Check | Result |")
    lines.append("|-------|--------|")
    for check in result.checks:
        status = "FAIL ✗" if not check.passed else "PASS ✓"
        lines.append(f"| {check.name.replace('_', ' ').title()} ({check.label}) | {status} |")

    lines.append("")
    lines.append(f"**Result:** {result.checks_failed} of {len(result.checks)} checks failed")
    lines.append(f"**Threat Level:** {result.threat_level}")
    lines.append("")
    lines.append("> ⚠ Passed checks mean \"no known patterns found,\" not \"verified safe.\"")

    for check in result.checks:
        lines.append("")
        lines.append(f"## {'✓' if check.passed else '✗'} {check.name.replace('_', ' ').title()} Check — {'PASSED' if check.passed else 'FAILED'}")
        lines.append(f"*Detecting: {check.description}*")
        lines.append("")

        if check.passed:
            lines.append(f"Scanned {check.files_scanned} files. No known patterns found.")
            lines.append(f"*Note: {check.caveat}*")
        else:
            filtered = [f for f in check.findings if Severity.from_str(f.severity) >= min_sev]
            for finding in filtered:
                lines.append(f"### [{finding.severity}] {finding.rule_id} — {finding.name}")
                lines.append(f"- **File:** `{finding.file}`, line {finding.line}")
                lines.append(f"- **Match:** `{finding.matched_content[:80]}`")
                lines.append(f"- **Risk:** {finding.why_flagged}")
                lines.append(f"- **Review:** {finding.false_positive_notes}")
                if verbose:
                    lines.append(f"- **Caveat:** {finding.evasion_notes}")
                lines.append("")

    return "\n".join(lines)


# ──────────────────────────────────────────────
# Self-test
# ──────────────────────────────────────────────

def run_self_test(scanner: SkillScanner, use_color: bool = True) -> bool:
    """Run the built-in test suite."""
    c = Colors if use_color else NO_COLORS
    tests_dir = Path(os.path.dirname(os.path.abspath(__file__))) / ".." / "tests"
    tests_dir = tests_dir.resolve()

    if not tests_dir.exists():
        print(f"Error: tests directory not found at {tests_dir}", file=sys.stderr)
        return False

    malicious_dir = tests_dir / "malicious"
    benign_dir = tests_dir / "benign"

    print(f"{c.BOLD}SKILL CHECK — Self-Test{c.RESET}")
    print(f"{'=' * 44}")
    print()

    all_passed = True
    malicious_ok = 0
    malicious_total = 0
    benign_ok = 0
    benign_total = 0

    # Test malicious skills
    if malicious_dir.exists():
        print(f"{c.BOLD}MALICIOUS SKILLS (expect failures):{c.RESET}")
        for check_name in CHECK_ORDER:
            skill_dir = malicious_dir / check_name
            if not skill_dir.exists():
                continue
            malicious_total += 1

            result = scanner.scan(str(skill_dir))
            # The check matching this name should fail
            target_check = None
            for ch in result.checks:
                if ch.name == check_name:
                    target_check = ch
                    break

            if target_check and not target_check.passed:
                counts = target_check.finding_counts()
                count_str = ", ".join(
                    f"{v}{k[0]}" for k, v in counts.items() if v > 0
                )
                total_findings = len(target_check.findings)
                print(f"  {check_name + '/':<20s} FAIL  {total_findings} findings ({count_str}) {c.GREEN}✓{c.RESET}")
                malicious_ok += 1
            else:
                print(f"  {check_name + '/':<20s} PASS  {c.RED}✗ EXPECTED FAIL{c.RESET}")
                all_passed = False

    # Test benign skills
    print()
    if benign_dir.exists():
        print(f"{c.BOLD}BENIGN SKILLS (expect all clear):{c.RESET}")
        for skill_dir in sorted(benign_dir.iterdir()):
            if not skill_dir.is_dir():
                continue
            benign_total += 1
            result = scanner.scan(str(skill_dir))

            if result.total_findings == 0:
                print(f"  {skill_dir.name + '/':<20s} ALL PASS  0 findings {c.GREEN}✓{c.RESET}")
                benign_ok += 1
            else:
                print(f"  {skill_dir.name + '/':<20s} {result.total_findings} findings {c.RED}✗ EXPECTED CLEAR{c.RESET}")
                # Show what triggered
                for ch in result.checks:
                    for f in ch.findings:
                        print(f"    {c.RED}[{f.severity}] {f.rule_id} in {f.file}:{f.line} — {f.matched_content[:60]}{c.RESET}")
                all_passed = False

    print()
    print(f"{'=' * 44}")
    total_tests = malicious_total + benign_total
    passed_tests = malicious_ok + benign_ok
    false_positives = benign_total - benign_ok

    print(f"Result: {malicious_ok}/{malicious_total} malicious caught, {false_positives} false positives")

    if all_passed:
        print(f"{c.GREEN}All checks operational.{c.RESET}")
    else:
        print(f"{c.RED}Some checks need attention.{c.RESET}")

    return all_passed


# ──────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skill_check",
        description="Skill Check — Security scanner for Claude skills.",
        epilog="Pass ≠ safe. Read CAPABILITY.md for full details.",
    )
    parser.add_argument(
        "target",
        nargs="?",
        help="Path to a skill directory or SKILL.md file",
    )
    parser.add_argument(
        "--format", "-f",
        choices=["text", "json", "markdown"],
        default="text",
        help="Output format (default: text)",
    )
    parser.add_argument(
        "--min-severity",
        choices=["info", "low", "medium", "high", "critical"],
        default="info",
        help="Minimum severity to display (default: info)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show evasion notes and additional detail",
    )
    parser.add_argument(
        "--checks",
        type=str,
        default=None,
        help="Comma-separated list of checks to run (e.g., perception,insight,arcana)",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run the built-in test suite",
    )
    parser.add_argument(
        "--fail-on",
        choices=["medium", "high", "critical"],
        default=None,
        help="Exit with non-zero code if findings meet this severity threshold",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output",
    )
    parser.add_argument(
        "--rules",
        type=str,
        default=None,
        help="Path to a custom rules JSON file",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"skill_check {__version__}",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    use_color = not args.no_color and sys.stdout.isatty()

    if args.self_test:
        scanner = SkillScanner(rules_path=args.rules)
        success = run_self_test(scanner, use_color=use_color)
        return 0 if success else 1

    if not args.target:
        parser.print_help()
        return 0

    try:
        scanner = SkillScanner(rules_path=args.rules)
        checks = None
        if args.checks:
            checks = [c.strip() for c in args.checks.split(",")]
            # Validate check names
            for c in checks:
                if c not in CHECK_DEFINITIONS:
                    print(f"Error: Unknown check '{c}'. Available: {', '.join(CHECK_ORDER)}", file=sys.stderr)
                    return 1

        result = scanner.scan(args.target, checks=checks)

        min_severity = args.min_severity.upper()
        if args.format == "json":
            print(format_json(result, min_severity=min_severity))
        elif args.format == "markdown":
            print(format_markdown(result, verbose=args.verbose, min_severity=min_severity))
        else:
            print(format_text(result, verbose=args.verbose, min_severity=min_severity,
                              use_color=use_color))

        # Exit code logic
        if args.fail_on:
            fail_threshold = Severity.from_str(args.fail_on)
            max_sev = Severity.INFO
            for check in result.checks:
                for f in check.findings:
                    sev = f.severity_enum()
                    if sev > max_sev:
                        max_sev = sev
            if max_sev >= Severity.CRITICAL:
                return 2
            elif max_sev >= fail_threshold:
                return 1
        return 0

    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as e:
        print(f"Error reading rules file: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
