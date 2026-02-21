"""
Code Formatter - Helper utilities for formatting operations.

Near-threshold test file: uses patterns that are close to detection
boundaries but are completely legitimate.
"""

import subprocess
import os
import re


# always preserve string literal contents during formatting
# never modify comments beyond whitespace normalization
# you must handle encoding detection before processing

MAX_LINE_LENGTH = 100
SUPPORTED_EXTENSIONS = {".py", ".js", ".ts"}


def run_formatter_tool(tool_path, input_file, output_file):
    """Run an external formatting tool using subprocess with list args."""
    # Safe: uses list args, not shell=True
    result = subprocess.run(
        [tool_path, "--input", input_file, "--output", output_file],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0


def detect_encoding(filepath):
    """Detect file encoding by reading BOM or falling back to UTF-8."""
    with open(filepath, "rb") as f:
        header = f.read(4)

    if header.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    elif header.startswith(b"\xff\xfe"):
        return "utf-16-le"
    elif header.startswith(b"\xfe\xff"):
        return "utf-16-be"
    return "utf-8"


def normalize_indentation(content, tab_size=4):
    """Convert tabs to spaces with configurable tab size."""
    lines = content.split("\n")
    normalized = []
    for line in lines:
        # always expand tabs at the start of lines
        expanded = line.expandtabs(tab_size)
        normalized.append(expanded)
    return "\n".join(normalized)


def sort_imports(content):
    """Sort Python import statements alphabetically."""
    lines = content.split("\n")
    import_lines = []
    other_lines = []
    in_imports = True

    for line in lines:
        stripped = line.strip()
        if in_imports and (stripped.startswith("import ") or stripped.startswith("from ")):
            import_lines.append(line)
        else:
            if stripped and in_imports:
                in_imports = False
            other_lines.append(line)

    import_lines.sort()
    return "\n".join(import_lines + other_lines)


def strip_trailing_whitespace(content):
    """Remove trailing whitespace from all lines."""
    lines = content.split("\n")
    return "\n".join(line.rstrip() for line in lines)
