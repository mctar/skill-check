# Skill Check

Security scanner for Claude skills. Seven checks. Honest about what it catches and what it misses.

## Quick Start

No dependencies. No installation. Python 3.8+.

```
python scanner/skill_check.py /path/to/any/skill/
```

## What It Does

Runs seven checks against a skill directory:

| Check | Detects |
|-------|---------|
| Perception (Exfiltration) | Data leaving the environment |
| Insight (Behavioral) | Manipulation of Claude |
| Investigation (Obfuscation) | Hidden content or encoding |
| Arcana (Remote Code Exec) | External code execution |
| Survival (Filesystem) | Unauthorized file access |
| Sleight of Hand (Credentials) | Secret/key harvesting |
| History (Dependencies) | Supply-chain risk |

## What It Doesn't Do

Pass ≠ safe. This is a first-pass scanner, not a guarantee. Read [CAPABILITY.md](CAPABILITY.md) for the full picture of what this tool can and cannot detect.

## Usage

```bash
# Scan a skill directory
python scanner/skill_check.py /path/to/skill/

# Scan a single SKILL.md file
python scanner/skill_check.py /path/to/SKILL.md

# Output formats: text (default), json, markdown
python scanner/skill_check.py /path/to/skill/ --format json

# Filter by severity
python scanner/skill_check.py /path/to/skill/ --min-severity high

# Show evasion notes and extra detail
python scanner/skill_check.py /path/to/skill/ --verbose

# Run specific checks only
python scanner/skill_check.py /path/to/skill/ --checks perception,insight,arcana

# CI/CD mode: exit 0 (pass), 1 (medium+), 2 (critical)
python scanner/skill_check.py /path/to/skill/ --fail-on medium
```

## Verify the Scanner

```
python scanner/skill_check.py --self-test
```

Runs against the built-in test suite: seven deliberately malicious skills (should all fail) and three benign skills (should all pass). See for yourself.

## Use as a Claude Skill

Install via Claude Desktop: upload `skill-check.zip` (just the SKILL.md) in Settings > Skills. Claude will offer to run it when you ask about skill security.

The scanner itself (`scanner/skill_check.py`) needs to be available on the machine — clone this repo or copy it somewhere accessible.

## Project Structure

```
scanner/skill_check.py       # Standalone scanner (zero deps, single file)
rules/threat_rules.json      # Detection rules (readable JSON, auditable)
tests/malicious/             # 7 red-team test skills (one per check)
tests/benign/                # 3 false-positive verification skills
tests/test_skill_check.py   # Automated test runner
SKILL.md                    # Claude skill wrapper
CAPABILITY.md               # Honest limitations document
docs/threat_model.md        # Detailed threat model
```

## Why the Names

The checks are named after tabletop RPG ability checks, where success is never guaranteed: you roll the dice and sometimes you miss things. Each name is paired with a plain-language label. If the reference doesn't land, the label always will.

## License

MIT. Use it, fork it, improve it.

## By

Gervi Labs — Thordur Arnason & Lena Thorsmaehlum
