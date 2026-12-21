"""Unit tests for the Python source standards checker."""

# pyright: reportPrivateUsage=false

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from ignite.tooling import python_standards as standards

if TYPE_CHECKING:
    from pathlib import Path


def _write(tmp_path: Path, source: str, relative: str) -> Path:
    """Write ``source`` under ``tmp_path/relative`` and return it."""
    path = tmp_path / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
    return path


def _good_repo(tmp_path: Path) -> Path:
    """Create a minimal repository tree that satisfies the policy."""
    (tmp_path / "pyproject.toml").write_text(
        "[tool.ruff]\nline-length = 80\n",
        encoding="utf-8",
    )
    good_module = (
        '"""Example module.\n\nThis module implements the example.\n"""\n'
    )
    _write(tmp_path, good_module, "src/ignite/example.py")
    _write(tmp_path, good_module, "tests/test_example.py")
    _write(tmp_path, good_module, "hatch_build.py")
    return tmp_path


def test_rejects_one_line_docstrings(tmp_path: Path) -> None:
    """Flag a public function whose docstring occupies one line."""
    path = _write(
        tmp_path,
        'def greet() -> str:\n    """Return a greeting."""\n    return "hi"\n',
        "src/example.py",
    )
    errors = standards.validate_python_file(path)
    assert any("must span multiple lines" in e for e in errors)


def test_accepts_multiline_docstrings(tmp_path: Path) -> None:
    """Accept a public function with a multiline docstring."""
    path = _write(
        tmp_path,
        '"""Example module.\n\nThis module implements the example.\n"""\n'
        'def greet() -> str:\n    """Return a greeting.\n\n'
        '    Returns:\n        The greeting text.\n    """\n'
        '    return "hi"\n',
        "src/example.py",
    )
    assert standards.validate_python_file(path) == []


def test_rejects_missing_docstrings(tmp_path: Path) -> None:
    """Flag a public class with no docstring at all."""
    path = _write(
        tmp_path,
        "class Greeter:\n    pass\n",
        "src/example.py",
    )
    errors = standards.validate_python_file(path)
    assert any("missing docstring" in e for e in errors)


def test_exempts_private_helpers(tmp_path: Path) -> None:
    """Allow one-line docstrings on private helper functions."""
    path = _write(
        tmp_path,
        '"""Example module.\n\nThis module implements the example.\n"""\n'
        'def _helper() -> str:\n    """Return a value."""\n    return "x"\n',
        "src/example.py",
    )
    assert standards.validate_python_file(path) == []


def test_exempts_overloads_and_dunder_helpers(tmp_path: Path) -> None:
    """Allow overload declarations and dunder methods without docblocks."""
    path = _write(
        tmp_path,
        '"""Example module.\n\nThis module implements the example.\n"""\n'
        "from typing import overload\n\n"
        "class Example:\n"
        '    """Example class.\n\n'
        "    This class demonstrates overload exemptions.\n"
        '    """\n\n'
        "    def __init__(self) -> None:\n"
        '        """Initialize the example.\n\n'
        "        Args:\n"
        "            self: Instance.\n"
        '        """\n\n'
        "    @overload\n"
        "    def run(self, value: int) -> int: ...\n\n"
        "    @staticmethod\n"
        "    def _helper() -> None:\n"
        '        """Private helper."""\n',
        "src/example.py",
    )
    assert standards.validate_python_file(path) == []


def test_ignores_docblocks_outside_source_tree(tmp_path: Path) -> None:
    """Skip docblock enforcement for files outside a ``src`` tree."""
    path = _write(
        tmp_path,
        "def undocumented() -> None:\n    pass\n",
        "lib/a.py",
    )
    assert standards.validate_python_file(path) == []


def test_rejects_long_lines(tmp_path: Path) -> None:
    """Flag physical lines longer than the 80-column limit."""
    path = _write(
        tmp_path,
        "# " + "x" * 90 + "\nvalue = 1\n",
        "src/example.py",
    )
    errors = standards.validate_python_file(path)
    assert any("line exceeds" in e for e in errors)


def test_exempts_directive_lines(tmp_path: Path) -> None:
    """Allow long lines carrying a lint suppression directive."""
    path = _write(
        tmp_path,
        "value = 1  # noqa: F401 - " + "x" * 80 + "\n",
        "src/example.py",
    )
    errors = standards.validate_python_file(path)
    assert not any("line exceeds" in e for e in errors)


def test_rejects_invalid_syntax(tmp_path: Path) -> None:
    """Report syntax errors instead of raising them."""
    path = _write(tmp_path, "def broken(:\n", "src/example.py")
    errors = standards.validate_python_file(path)
    assert any("invalid Python syntax" in e for e in errors)


def test_rejects_crlf_line_endings(tmp_path: Path) -> None:
    """Require LF line endings for maintained Python files."""
    path = tmp_path / "src/example.py"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"value = 1\r\n")
    errors = standards.validate_python_file(path)
    assert any("line endings must be LF" in e for e in errors)


def test_reports_unreadable_source(tmp_path: Path) -> None:
    """Return a diagnostic when a file is not valid UTF-8."""
    path = tmp_path / "src/example.py"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"\xff\xfe")
    errors = standards.validate_python_file(path)
    assert any("cannot read UTF-8" in e for e in errors)


def test_skips_remaining_checks_when_both_modes_off(
    tmp_path: Path,
) -> None:
    """Honor callers that disable both docblocks and syntax parsing."""
    path = _write(tmp_path, "value = 1\r\n", "src/example.py")
    errors = standards.validate_python_file(
        path,
        check_docstrings=False,
        check_syntax=False,
    )
    assert errors == [f"{path}: line endings must be LF"]


def test_requires_configured_line_length(tmp_path: Path) -> None:
    """Fail closed when pyproject sets a different line length."""
    (tmp_path / "pyproject.toml").write_text(
        "[tool.ruff]\nline-length = 100\n",
        encoding="utf-8",
    )
    with pytest.raises(standards.PythonStandardsConfigurationError):
        standards.validate_repository(tmp_path)


def test_reports_malformed_configuration(tmp_path: Path) -> None:
    """Refuse to run when pyproject.toml cannot be parsed."""
    (tmp_path / "pyproject.toml").write_text(
        "not valid toml = [",
        encoding="utf-8",
    )
    with pytest.raises(standards.PythonStandardsConfigurationError):
        standards.validate_repository(tmp_path)


def test_repository_validation_includes_hatch_hook(
    tmp_path: Path,
) -> None:
    """Discover src, tests, and hatch_build.py while skipping caches."""
    root = _good_repo(tmp_path)
    cache = root / "src/__pycache__/ignored.py"
    cache.parent.mkdir(parents=True)
    cache.write_text("not python", encoding="utf-8")
    assert standards.validate_repository(root) == []
    files = standards._python_files(root)
    assert root / "hatch_build.py" in files
    assert cache not in files


@pytest.mark.parametrize(
    ("extra", "expected"),
    [
        ([], 0),
        (["--docblocks-only"], 0),
        (["--line-length-only"], 0),
        (["--syntax-only"], 0),
    ],
)
def test_main_passes_in_supported_modes(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    extra: list[str],
    expected: int,
) -> None:
    """Run the checker with each command-line mode."""
    root = _good_repo(tmp_path)
    status = standards.main(["--root", str(root), *extra])
    assert status == expected
    assert "Python source standards passed." in capsys.readouterr().out


def test_main_prints_errors(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Report violations and return a failing status."""
    root = _good_repo(tmp_path)
    _write(root, "def bad() -> None:\n    pass\n", "src/bad.py")
    status = standards.main(["--root", str(root), "--docblocks-only"])
    assert status == 1
    assert "missing docstring" in capsys.readouterr().err


def test_main_reports_configuration_errors(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Return failure when the repository configuration is invalid."""
    status = standards.main(["--root", str(tmp_path)])
    assert status == 1
    assert "cannot read project configuration" in capsys.readouterr().err
