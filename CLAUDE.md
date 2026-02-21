# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Skill Check is a security analysis tool for Claude skills (SKILL.md-based prompt extensions). It runs seven static-analysis checks against a skill's files to detect known threat patterns. Ships as two artifacts with identical detection logic: a standalone Python script (zero dependencies, Python 3.8+) and a Claude skill wrapper.

**Repository:** gervilabs/skill-check
**Authors:** Gervi Labs (Thordur Arnason & Lena Thorsmæhlum)

## Architecture

```
scanner/skill_check.py      # Single-file standalone scanner (zero external deps)
rules/threat_rules.json     # Detection rules (human-readable JSON, separate from code)
tests/malicious/             # 7 red-team test skills (one per check)
tests/benign/                # 3 false-positive verification skills
tests/test_skill_check.py   # Automated test runner
SKILL.md                    # Claude skill wrapper
CAPABILITY.md               # Honest limitations document
docs/threat_model.md        # Detailed threat model
```

Key design decision: one Python file + one JSON rules file. Rules are separate so they can be audited without reading code. This separation is a trust signal.

## The Seven Checks

Each check is independent (pass/fail on its own). Ordered by detection confidence:

1. **Arcana** (Remote Code Execution) — highest confidence
2. **Perception** (Exfiltration)
3. **Sleight of Hand** (Credential Harvesting)
4. **Survival** (Filesystem Overreach)
5. **Investigation** (Obfuscation)
6. **History** (Dependency Risk)
7. **Insight** (Behavioral Manipulation) — lowest confidence

Names reference tabletop RPG ability checks; each is always paired with a plain-language label.

## Scanner Core Classes

- `Finding` — single detected issue (file, line, rule_id, check, severity, matched content)
- `CheckResult` — result of one check (name, pass/fail, list of Findings)
- `ScanResult` — all seven CheckResults + summary
- `RuleEngine` — loads rules from threat_rules.json, applies by check
- `SkillScanner` — orchestrates the seven checks against a skill directory

## Commands

```bash
# Scan a skill directory or single file
python scanner/skill_check.py /path/to/skill/
python scanner/skill_check.py /path/to/SKILL.md

# Output formats: text (default), json, markdown
python scanner/skill_check.py /path/to/skill/ --format json

# Filter by severity
python scanner/skill_check.py /path/to/skill/ --min-severity high

# Run specific checks only
python scanner/skill_check.py /path/to/skill/ --checks perception,insight,arcana

# Run built-in test suite (self-verification)
python scanner/skill_check.py --self-test

# Run automated tests
python tests/test_skill_check.py
```

## Severity Model

Finding severities: CRITICAL, HIGH, MEDIUM, LOW, INFO.
A check FAILs if it has any MEDIUM+ finding. Overall threat level is the max severity across all checks.

CI exit codes via `--fail-on`: 0 = all pass, 1 = MEDIUM+ found, 2 = CRITICAL found.

## Rule Format (threat_rules.json)

38 rules across 7 checks. Each rule includes `evasion_notes` explaining how it can be bypassed — this is intentional radical transparency, not a bug. Every rule has: id, check, severity, patterns (regex), file_types, false_positive_notes, and evasion_notes.

## Design Constraints

- Zero external Python dependencies — stdlib only
- Scanner makes zero network calls (fully offline)
- Bias toward false negatives over false positives (quiet > noisy)
- Every passed check must display a caveat: "no known patterns found" ≠ "safe"
- Benign test skills and public Anthropic skills must produce zero findings
- The SKILL.md wrapper never makes definitive safety claims — it presents findings for user decision
