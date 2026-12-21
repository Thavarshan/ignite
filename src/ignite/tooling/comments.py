"""Reject commented-out TypeScript and JavaScript code.

Each comment is read as text and classified as code or prose. Prose such
as "Return the user." is allowed, while statements, calls, assignments,
and JSX are reported as commented-out code.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

SOURCE_DIRECTORIES = ("src/ignite/resources/js",)
EXTENSIONS = frozenset(
    {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts"},
)
IGNORED_DIRECTORIES = frozenset({"node_modules", "public", "out", "dist"})
_REGEX_KEYWORDS = frozenset(
    {
        "await",
        "case",
        "delete",
        "do",
        "else",
        "in",
        "instanceof",
        "new",
        "of",
        "return",
        "throw",
        "typeof",
        "void",
        "yield",
    },
)
_REGEX_PREVIOUS = frozenset(
    {
        "",
        "!",
        "%",
        "&",
        "(",
        "*",
        "+",
        ",",
        "-",
        ":",
        ";",
        "<",
        "=",
        ">",
        "?",
        "[",
        "^",
        "{",
        "|",
        "~",
    },
)
_CODE_START = re.compile(
    r"^\s*(?:import|export|const|let|var|function|class|interface|type|"
    r"enum|declare|namespace|async|await|if|for|while|do|switch|try|"
    r"catch|finally|return|throw|delete|typeof|new)\s*[{(<\w\"'`]",
)
_CALL = re.compile(r"[A-Za-z_$][\w$]*\(")
_ASSIGNMENT = re.compile(
    r"(?:^|[^=!<>:+\-*/%&|^])"
    r"(?:=>|\+=|-=|\*=|/=|%=|&&=|\|\|=|\?\?=|=(?!=))",
)
_OPERATOR = re.compile(r"===|!==|&&|\|\||\?\?|\?\.")
_OBJECT_LITERAL = re.compile(r"^\s*\{\s*[\w$]+\s*:")
_JSX = re.compile(r"^\s*<[A-Za-z][\w.]*(?:\s|/?>)")
_CODE_BODY = re.compile(r"^[^\n]*[;{}]\s*$")


def _scan_files(root: Path) -> list[Path]:
    """Collect maintained frontend source files.

    Args:
        root: Repository root containing the frontend sources.

    Returns:
        Sorted absolute paths of files to inspect.
    """
    files: list[Path] = []
    pending = [root / directory for directory in SOURCE_DIRECTORIES]
    while pending:
        directory = pending.pop()
        if not directory.is_dir():
            continue
        for entry in sorted(directory.iterdir()):
            if entry.is_dir():
                if entry.name not in IGNORED_DIRECTORIES:
                    pending.append(entry)
            elif entry.suffix in EXTENSIONS:
                files.append(entry)
    return sorted(files)


class _CommentScanner:
    """Scan source text for comments outside strings and templates.

    The scanner keeps enough JavaScript lexical state to avoid treating
    comment markers inside string, template, or regular expression
    literals as comments.
    """

    def __init__(self, text: str) -> None:
        """Prepare the scanner for one source file.

        Args:
            text: Complete source text to scan.
        """
        self.text = text
        self.length = len(text)
        self.index = 0
        self.line = 1
        self.previous = ""
        self.comments: list[tuple[int, str]] = []

    def scan(self) -> list[tuple[int, str]]:
        """Return every comment with its starting line number.

        Returns:
            Pairs of line numbers and raw comment text.
        """
        self._scan_code(stop_on_closing_brace=False)
        return self.comments

    def _advance(self, token: str) -> None:
        """Advance past one token and remember it for regex detection."""
        self.previous = token
        self.index += 1

    def _identifier(self) -> None:
        """Consume an identifier and record its lexical class."""
        start = self.index
        while self.index < self.length:
            char = self.text[self.index]
            if not (char.isalnum() or char in "_$"):
                break
            self.index += 1
        word = self.text[start : self.index]
        self.previous = word if word in _REGEX_KEYWORDS else "value"

    def _number(self) -> None:
        """Consume a numeric literal."""
        while self.index < self.length:
            char = self.text[self.index]
            if not (char.isalnum() or char in "._"):
                break
            self.index += 1
        self.previous = "value"

    def _skip_escape(self) -> None:
        """Advance past a backslash escape in a literal."""
        self.index += 1
        if self.index < self.length and self.text[self.index] == "\n":
            self.line += 1
        self.index += 1

    def _string(self, quote: str) -> None:
        """Consume a quoted string literal."""
        self.index += 1
        while self.index < self.length:
            char = self.text[self.index]
            if char == "\\":
                self._skip_escape()
            elif char == quote:
                self.index += 1
                break
            else:
                if char == "\n":
                    self.line += 1
                self.index += 1
        self.previous = "value"

    def _template(self) -> None:
        """Consume a template literal including interpolations."""
        self.index += 1
        while self.index < self.length:
            char = self.text[self.index]
            if char == "\\":
                self._skip_escape()
            elif char == "`":
                self.index += 1
                break
            elif char == "$" and self.index + 1 < self.length:
                if self.text[self.index + 1] == "{":
                    self.index += 2
                    self._scan_code(stop_on_closing_brace=True)
                else:
                    self.index += 1
            else:
                if char == "\n":
                    self.line += 1
                self.index += 1
        self.previous = "value"

    def _regex(self) -> None:
        """Consume a regular expression literal and its flags."""
        self.index += 1
        self._regex_body()
        while self.index < self.length:
            char = self.text[self.index]
            if not (char.isalpha() or char in "_$"):
                break
            self.index += 1
        self.previous = "value"

    def _regex_body(self) -> None:
        """Consume a regex body up to its closing slash or newline."""
        in_character_class = False
        while self.index < self.length:
            char = self.text[self.index]
            if char == "\\":
                self._skip_escape()
            elif char == "\n":
                self.line += 1
                self.index += 1
                return
            elif char == "[" and not in_character_class:
                in_character_class = True
                self.index += 1
            elif char == "]" and in_character_class:
                in_character_class = False
                self.index += 1
            elif char == "/" and not in_character_class:
                self.index += 1
                return
            else:
                self.index += 1

    def _regex_allowed(self) -> bool:
        """Report whether a slash starts a regular expression."""
        return (
            self.previous in _REGEX_PREVIOUS or self.previous in _REGEX_KEYWORDS
        )

    def _line_comment(self) -> None:
        """Record a single-line comment."""
        start_line = self.line
        start = self.index
        while self.index < self.length:
            if self.text[self.index] in "\r\n":
                break
            self.index += 1
        self.comments.append((start_line, self.text[start : self.index]))

    def _block_comment(self) -> None:
        """Record a block comment."""
        start_line = self.line
        start = self.index
        self.index += 2
        while self.index < self.length:
            if self.text[self.index] == "\n":
                self.line += 1
                self.index += 1
            elif self.text.startswith("*/", self.index):
                self.index += 2
                break
            else:
                self.index += 1
        self.comments.append((start_line, self.text[start : self.index]))

    def _skip_whitespace(self) -> None:
        """Consume whitespace while tracking newlines."""
        while self.index < self.length:
            char = self.text[self.index]
            if not char.isspace():
                return
            if char == "\n":
                self.line += 1
            self.index += 1

    def _scan_slash(self, following: str) -> None:
        """Classify a leading slash as comment, regex, or operator."""
        if following == "/":
            self._line_comment()
        elif following == "*":
            self._block_comment()
        elif self._regex_allowed():
            self._regex()
        else:
            self._advance("/")

    def _scan_token(self, depth: int) -> int:
        """Consume one source token and update brace depth."""
        char = self.text[self.index]
        following = (
            self.text[self.index + 1] if self.index + 1 < self.length else ""
        )
        if char.isspace():
            self._skip_whitespace()
        elif char == "/":
            self._scan_slash(following)
        elif char in ("'", '"'):
            self._string(char)
        elif char == "`":
            self._template()
        else:
            return self._scan_symbol(char, depth)
        return depth

    def _scan_symbol(self, char: str, depth: int) -> int:
        """Consume a punctuation mark, identifier, or number token."""
        if char == "{":
            self._advance("{")
            return depth + 1
        if char == "}":
            self._advance("}")
            return max(depth - 1, 0)
        if char.isalpha() or char in "_$":
            self._identifier()
        elif char.isdigit():
            self._number()
        else:
            self._advance(char)
        return depth

    def _scan_code(self, *, stop_on_closing_brace: bool) -> None:
        """Scan source tokens until the file or template ends."""
        depth = 0
        while self.index < self.length:
            if (
                stop_on_closing_brace
                and self.text[self.index] == "}"
                and depth == 0
            ):
                self.index += 1
                return
            depth = self._scan_token(depth)


def _comment_body(raw: str) -> str:
    """Strip comment delimiters and block-comment asterisks."""
    if raw.startswith("//"):
        return raw[2:]
    body = raw[2:-2] if raw.endswith("*/") else raw[2:]
    lines = [re.sub(r"^\s*\*?", "", line) for line in body.splitlines()]
    return "\n".join(lines)


def _looks_like_code(body: str) -> bool:
    """Report whether a comment body resembles code."""
    text = body.strip()
    if text == "" or text.startswith("*"):
        return False
    if _CODE_START.match(text):
        return True
    if _CALL.search(text):
        return True
    if _ASSIGNMENT.search(text):
        return True
    if _OPERATOR.search(text):
        return True
    if _OBJECT_LITERAL.match(text):
        return True
    if _JSX.match(text):
        return True
    return ";" in text and bool(_CODE_BODY.match(text))


def find_commented_code(path: Path, root: Path) -> list[str]:
    """Find commented-out code in one source file.

    Args:
        path: File to inspect.
        root: Repository root used for relative diagnostics.

    Returns:
        One ``file:line`` entry per commented-out block.
    """
    text = path.read_text(encoding="utf-8")
    comments = _CommentScanner(text).scan()
    display = path.resolve().relative_to(root.resolve())
    return [
        f"{display}:{line}"
        for line, raw in comments
        if not raw.startswith("/// <") and _looks_like_code(_comment_body(raw))
    ]


def main(argv: Sequence[str] | None = None) -> int:
    """Check maintained frontend files for commented-out code.

    Args:
        argv: Optional command-line arguments instead of ``sys.argv``.

    Returns:
        Zero when no commented-out code is found, otherwise one.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[3],
        help="repository root containing the frontend sources",
    )
    args = parser.parse_args(argv)
    files = _scan_files(args.root)
    findings = [
        finding
        for path in files
        for finding in find_commented_code(path, args.root)
    ]
    if findings:
        sys.stderr.write("Commented-out code found:\n")
        for finding in findings:
            sys.stderr.write(f"  {finding}\n")
        return 1
    sys.stdout.write(
        f"Checked {len(files)} files; no commented-out code.\n",
    )
    return 0
