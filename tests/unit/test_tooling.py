"""Unit tests for repository tooling and quality checks."""

# pyright: reportPrivateUsage=false

from __future__ import annotations

import json
import shutil
import subprocess
from email.message import Message
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, cast

import pytest

from ignite.tooling import __main__ as tooling_main
from ignite.tooling import comments, licenses, workflows

if TYPE_CHECKING:
    from importlib.metadata import Distribution

# ---------------------------------------------------------------------------
# Licenses
# ---------------------------------------------------------------------------


def _distribution(metadata: Message) -> Distribution:
    """Build a distribution-like object with the given metadata."""
    return cast("Distribution", SimpleNamespace(metadata=metadata))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("MIT", True),
        ("Apache-2.0", True),
        ("BSD-3-Clause", True),
        ("LGPL-3.0-only", True),
        ("MPL-2.0", True),
        ("GPL-2.0-or-later", False),
        ("AGPL-3.0-only", False),
        ("GNU General Public License", False),
        ("", False),
    ],
)
def test_classify_license(text: str, expected: bool) -> None:
    """Classify permissive and strong-copyleft license strings."""
    assert licenses.classify_license(text) is expected


def test_runtime_closure_follows_requirements() -> None:
    """Walk transitive runtime requirements from declared roots."""
    requires = {
        "app": ["framework", "db"],
        "framework": ["http"],
        "db": [],
        "http": [],
        "dev-tool": ["framework"],
    }
    closure = licenses.runtime_closure({"app"}, requires)
    assert closure == {"app", "framework", "db", "http"}


def test_license_text_prefers_expression_then_field_then_classifiers() -> None:
    """Read the license from metadata in the documented order."""
    expression = Message()
    expression["License-Expression"] = "MIT"
    assert licenses._license_text(_distribution(expression)) == "MIT"

    field = Message()
    field["License"] = "Apache-2.0"
    assert licenses._license_text(_distribution(field)) == "Apache-2.0"

    classifiers = Message()
    classifiers["License"] = "UNKNOWN"
    classifiers["Classifier"] = "License :: OSI Approved :: MIT License"
    classifiers["Classifier"] = "Programming Language :: Python"
    classifiers["Classifier"] = "License :: OSI Approved :: BSD License"
    assert licenses._license_text(_distribution(classifiers)) == (
        "MIT License, BSD License"
    )

    assert licenses._license_text(_distribution(Message())) == "UNKNOWN"


def test_declared_node_license_variants() -> None:
    """Read string, legacy object, and array license declarations."""
    assert licenses._declared_node_license("bad") == ""
    assert licenses._declared_node_license({"license": "MIT"}) == "MIT"
    assert (
        licenses._declared_node_license(
            {"license": {"type": "ISC"}},
        )
        == "ISC"
    )
    assert licenses._declared_node_license({"license": {"type": 1}}) == ""
    assert (
        licenses._declared_node_license(
            {"licenses": ["MIT", {"type": "BSD-3-Clause"}, {"type": 1}, 1]},
        )
        == "MIT OR BSD-3-Clause"
    )
    assert licenses._declared_node_license({"licenses": "MIT"}) == ""


@pytest.mark.parametrize(
    ("expression", "allowed"),
    [
        ("MIT", True),
        ("MIT OR GPL-3.0-only", True),
        ("MIT AND Apache-2.0", True),
        ("(MIT) OR (Apache-2.0)", True),
        ("MIT AND GPL-3.0-only", False),
        ("GPL-3.0-only", False),
        ("", False),
    ],
)
def test_node_license_expression_policy(
    expression: str,
    allowed: bool,
) -> None:
    """Allow permissive OR options and reject strong copyleft."""
    assert licenses._is_node_license_allowed(expression) is allowed


def test_node_license_violations_audits_installed_packages(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Inspect each production package manifest and report violations."""
    root = tmp_path / "repo"
    root.mkdir()
    good = tmp_path / "good"
    bad = tmp_path / "bad"
    missing = tmp_path / "missing"
    for directory, manifest in (
        (good, {"license": "MIT"}),
        (bad, {"license": "GPL-3.0-only"}),
        (missing, {}),
    ):
        directory.mkdir()
        (directory / "package.json").write_text(
            json.dumps(manifest),
            encoding="utf-8",
        )

    def fake_which(name: str) -> str:
        """Pretend npm is installed on PATH."""
        assert name == "npm"
        return "/bin/npm"

    def fake_run(*args: object, **kwargs: object) -> SimpleNamespace:
        """Return the fake package listing produced by npm."""
        return SimpleNamespace(stdout=output)

    monkeypatch.setattr(shutil, "which", fake_which)
    output = "\n".join([str(root), str(good), str(bad), str(missing)])
    monkeypatch.setattr(subprocess, "run", fake_run)

    count, violations = licenses.node_license_violations(root)

    assert count == 3
    assert violations == [
        f"{bad}: GPL-3.0-only",
        f"{missing}: no license declared",
    ]


def test_node_license_violations_requires_npm(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Fail clearly when npm is unavailable."""

    def fake_which(name: str) -> None:
        """Report that no npm executable exists."""
        assert name == "npm"

    monkeypatch.setattr(shutil, "which", fake_which)
    with pytest.raises(RuntimeError, match="npm executable not found"):
        licenses.node_license_violations(tmp_path)


def test_installed_and_direct_runtime_names() -> None:
    """Read installed metadata and runtime dependencies."""
    installed_licenses, requires = licenses._installed()
    assert installed_licenses
    assert requires

    root = Path(__file__).resolve().parents[2]
    direct = licenses._direct_runtime_names(root)
    assert "fastapi" in direct


def test_licenses_main_success_and_failures(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Audit Python and npm licenses and report both outcomes."""

    def clean_installed() -> tuple[dict[str, str], dict[str, list[str]]]:
        """Return a permissive Python runtime closure."""
        return {"alpha": "MIT"}, {"alpha": []}

    def bad_installed() -> tuple[dict[str, str], dict[str, list[str]]]:
        """Return a Python runtime closure with a copyleft package."""
        return {"alpha": "MIT", "beta": "GPL-3.0-only"}, {"alpha": ["beta"]}

    def direct_names(root: Path) -> set[str]:
        """Return a single direct runtime dependency."""
        assert root
        return {"alpha"}

    def clean_node(root: Path) -> tuple[int, list[str]]:
        """Return a clean npm production closure."""
        assert root
        return 2, []

    def bad_node(root: Path) -> tuple[int, list[str]]:
        """Return an npm production closure with a copyleft package."""
        assert root
        return 1, ["/pkg: AGPL-3.0-only"]

    monkeypatch.setattr(licenses, "_installed", clean_installed)
    monkeypatch.setattr(licenses, "_direct_runtime_names", direct_names)
    monkeypatch.setattr(licenses, "node_license_violations", clean_node)

    assert licenses.main([]) == 0
    assert "Runtime license policy passed" in capsys.readouterr().out

    monkeypatch.setattr(licenses, "_installed", bad_installed)
    monkeypatch.setattr(licenses, "node_license_violations", bad_node)

    assert licenses.main([]) == 1
    err = capsys.readouterr().err
    assert "python:beta: GPL-3.0-only" in err
    assert "npm:/pkg: AGPL-3.0-only" in err


# ---------------------------------------------------------------------------
# Workflows
# ---------------------------------------------------------------------------


def _valid_workflow() -> dict[Any, Any]:
    """Build a minimal workflow document satisfying CI policy."""
    return {
        "permissions": {"contents": "read"},
        "concurrency": {
            "group": (
                "ci-${{ github.workflow }}-"
                "${{ github.event.pull_request.number || github.ref }}"
            ),
            "cancel-in-progress": (
                "${{ github.event_name == 'pull_request' }}"
            ),
        },
        True: {
            "push": {"branches": ["main"]},
            "pull_request": {"branches": ["main"]},
            "workflow_dispatch": None,
        },
        "jobs": {
            "lint": {
                "timeout-minutes": 10,
                "steps": [
                    {
                        "uses": (
                            "actions/checkout@"
                            "3d3c42e5aac5ba805825da76410c181273ba90b1"
                        ),
                    },
                ],
            },
            "ci-gate": {
                "timeout-minutes": 5,
                "needs": ["lint"],
                "if": "always()",
                "steps": [{"run": "true"}],
            },
        },
    }


def test_valid_workflow_passes() -> None:
    """Accept a minimal workflow that satisfies every policy."""
    assert workflows.validate_workflow(_valid_workflow()) == []


def test_workflow_accepts_string_on_key_and_scalar_fields() -> None:
    """Accept YAML 1.2 ``on`` keys and scalar needs values."""
    workflow = _valid_workflow()
    workflow["on"] = workflow.pop(True)
    workflow["jobs"]["lint"]["needs"] = "setup"
    workflow["jobs"]["ci-gate"]["needs"] = "lint"
    errors = workflows.validate_workflow(workflow)
    assert "gate" not in " ".join(errors)


def test_unpinned_action_is_rejected() -> None:
    """Reject actions referenced by mutable version tag."""
    workflow = _valid_workflow()
    workflow["jobs"]["lint"]["steps"][0]["uses"] = "actions/checkout@v4"
    errors = workflows.validate_workflow(workflow)
    assert any("unpinned" in error for error in errors)


def test_local_action_and_non_step_values_are_allowed() -> None:
    """Ignore local actions and non-mapping step entries."""
    workflow = _valid_workflow()
    workflow["jobs"]["lint"]["steps"] = [
        {"uses": "./.github/actions/local"},
        "not-a-step",
    ]
    assert workflows.validate_workflow(workflow) == []


def test_incomplete_gate_is_rejected() -> None:
    """Reject a gate that does not need every other job."""
    workflow = _valid_workflow()
    workflow["jobs"]["ci-gate"]["needs"] = []
    errors = workflows.validate_workflow(workflow)
    assert any("must need every other job" in e for e in errors)


def test_missing_timeout_is_rejected() -> None:
    """Reject jobs without an explicit timeout."""
    workflow = _valid_workflow()
    del workflow["jobs"]["lint"]["timeout-minutes"]
    errors = workflows.validate_workflow(workflow)
    assert any("timeout-minutes" in error for error in errors)


def test_header_and_job_policy_violations_are_reported() -> None:
    """Report every policy violation in the header and jobs."""
    workflow = _valid_workflow()
    workflow["permissions"] = {"contents": "write"}
    workflow["concurrency"] = {
        "group": "ci",
        "cancel-in-progress": "${{ false }}",
    }
    workflow[True] = {
        "push": {"branches": ["dev"]},
        "pull_request": {"branches": ["dev"]},
    }
    workflow["jobs"] = {
        "broken": "not-a-mapping",
        "lint": {
            "timeout-minutes": 0,
            "continue-on-error": True,
            "steps": [
                {
                    "continue-on-error": True,
                    "uses": "actions/checkout@v4",
                },
            ],
        },
    }
    errors = workflows.validate_workflow(workflow)
    joined = "\n".join(errors)
    assert "permissions must be contents: read" in joined
    assert "concurrency group must be keyed by workflow" in joined
    assert "concurrency must cancel superseded PR runs" in joined
    assert "push trigger must target main" in joined
    assert "pull_request trigger must target main" in joined
    assert "workflow_dispatch trigger is required" in joined
    assert "job broken must be a mapping" in joined
    assert "job lint must set timeout-minutes" in joined
    assert "job lint must not continue on error" in joined
    assert "job lint step must not hide failures" in joined
    assert "action unpinned" in joined
    assert "ci-gate job is required" in joined


def test_non_mapping_document_and_bad_values_are_reported() -> None:
    """Treat malformed parsed documents as empty policy failures."""
    errors = workflows.validate_workflow([])
    assert "ci-gate job is required" in errors

    workflow = _valid_workflow()
    workflow["jobs"]["lint"]["needs"] = 123
    workflow["jobs"]["ci-gate"]["if"] = "success()"
    workflow["jobs"]["ci-gate"]["needs"] = "lint"
    errors = workflows.validate_workflow(workflow)
    assert "ci-gate must run with if: always()" in errors


def test_workflows_main_validates_repository(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Validate the real workflow and report failures."""
    assert workflows.main() == 0
    assert "CI workflow policy passed." in capsys.readouterr().out

    def failing_validate(data: object) -> list[str]:
        """Return a forced workflow policy failure."""
        assert data is not None
        return ["forced failure"]

    monkeypatch.setattr(workflows, "validate_workflow", failing_validate)
    assert workflows.main() == 1
    assert "forced failure" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# Tooling dispatcher
# ---------------------------------------------------------------------------


def test_tooling_main_usage_unknown_and_workflows(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Print usage, reject unknown commands, and dispatch workflows."""
    assert tooling_main.main([]) == 0
    assert "usage: python -m ignite.tooling" in capsys.readouterr().out

    assert tooling_main.main(["missing"]) == 1
    assert "Unknown tooling command" in capsys.readouterr().err

    monkeypatch.setattr(workflows, "main", lambda: 0)
    assert tooling_main.main(["workflows"]) == 0
    assert tooling_main.main(["workflows", "extra"]) == 1
    assert "accepts no arguments" in capsys.readouterr().err


def test_tooling_main_dispatches_postman_collection_generation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Load the Postman generator only for its tooling subcommand."""
    calls: list[str] = []

    def generate(arguments: list[str]) -> int:
        calls.extend(arguments)
        return 7

    monkeypatch.setattr(tooling_main, "_generate_postman_collection", generate)
    assert tooling_main.main(["postman-collection"]) == 7
    assert calls == []


@pytest.mark.parametrize(
    ("command", "module_name"),
    [
        ("python-standards", "python_standards"),
        ("licenses", "licenses"),
        ("comments", "comments"),
    ],
)
def test_tooling_main_dispatches_modules(
    monkeypatch: pytest.MonkeyPatch,
    command: str,
    module_name: str,
) -> None:
    """Pass remaining arguments to the selected tooling module."""
    calls: list[list[str]] = []

    def fake_main(argv: list[str]) -> int:
        calls.append(argv)
        return 7

    monkeypatch.setitem(
        tooling_main._MODULE_COMMANDS,
        command,
        SimpleNamespace(main=fake_main),
    )
    assert tooling_main.main([command, "--root", "x"]) == 7
    assert calls == [["--root", "x"]]


# ---------------------------------------------------------------------------
# Commented-out code scanner
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("body", "is_code"),
    [
        ("", False),
        ("* item", False),
        ("const value = 1;", True),
        ("export function run() {}", True),
        ("callSomething()", True),
        ("value = 2", True),
        ("left === right", True),
        ("{ key: 1 }", True),
        ('<Widget prop="x" />', True),
        ("statement();", True),
        ("prose; words", False),
        ("Explain why this works.", False),
    ],
)
def test_looks_like_code_classifies_comments(
    body: str,
    is_code: bool,
) -> None:
    """Distinguish commented-out code from prose comments."""
    assert comments._looks_like_code(body) is is_code


def test_comment_body_strips_delimiters() -> None:
    """Strip line, block, and leading-asterisk comment markers."""
    assert comments._comment_body("// hello") == " hello"
    assert comments._comment_body("/*\n * hello\n */") == "\n hello\n"
    assert comments._comment_body("/*unterminated") == "unterminated"


def test_scanner_handles_literals_and_comments() -> None:
    """Scan comments without confusing strings, templates, or regexes."""
    source = "\n".join(
        [
            "const pattern = /a\\/[b/]c/gi;",
            "const doubled = 'it\\'s';",
            'const text = "// not comment";',
            "const template = `line ${`nested ${1}`} \\` $plain`;",
            "let amount = 12.5;",
            "if (amount > 1) { // real line",
            "  // const hidden = 1;",
            "}",
            "return /slash/;",
            "const ratio = amount / 2;",
            "/* block",
            " * const hidden = 2;",
            " */",
            '// <Widget prop="x" />',
            "// const obj = { key: 1 };",
            "// call();",
            "// x = 1;",
            "// a && b;",
            "// doThing(); word",
            '/// <reference types="vite/client" />',
            "}",
        ],
    )
    result = comments._CommentScanner(source).scan()
    raw = [comment for _, comment in result]
    assert "// real line" in raw
    assert "// const hidden = 1;" in raw
    assert "/* block\n * const hidden = 2;\n */" in raw
    assert all("not comment" not in comment for comment in raw)
    assert all(
        "const hidden = 2" in comment for comment in raw if "block" in comment
    )


def test_scanner_handles_multiline_strings_regex_and_escapes() -> None:
    """Scan edge-case literals that span lines or contain escapes."""
    text = (
        "const s = 'a\\\nb\nc';\n"
        "const r = /abc\\\n/;\n"
        "const t = `a\\\n$plain`;\n"
        "const c = `ok ${ {x: 1} }`;\n"
        "// const after = 1;\n"
    )
    result = comments._CommentScanner(text).scan()
    assert [comment for _, comment in result] == ["// const after = 1;"]


def test_find_commented_code_and_triple_slash_directive(
    tmp_path: Path,
) -> None:
    """Report commented-out code with relative locations."""
    root = tmp_path
    directory = root / "src/ignite/resources/js"
    directory.mkdir(parents=True)
    path = directory / "example.ts"
    path.write_text(
        "\n".join(
            [
                "// prose explanation",
                "// const hidden = 1;",
                '/// <reference types="vite/client" />',
                "/* call(); */",
            ],
        ),
        encoding="utf-8",
    )
    findings = comments.find_commented_code(path, root)
    display = "src/ignite/resources/js/example.ts"
    assert findings == [
        f"{display}:2",
        f"{display}:4",
    ]


def test_scan_files_filters_extensions_and_ignored_dirs(
    tmp_path: Path,
) -> None:
    """Collect source files recursively while ignoring generated dirs."""
    root = tmp_path
    js = root / "src/ignite/resources/js"
    (js / "nested").mkdir(parents=True)
    (js / "node_modules").mkdir()
    (js / "a.ts").write_text("", encoding="utf-8")
    (js / "nested/b.tsx").write_text("", encoding="utf-8")
    (js / "nested/c.txt").write_text("", encoding="utf-8")
    (js / "node_modules/skip.ts").write_text("", encoding="utf-8")
    files = comments._scan_files(root)
    assert files == sorted([js / "a.ts", js / "nested/b.tsx"])
    assert comments._scan_files(tmp_path / "empty") == []


def test_comments_main_passes_and_fails(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Check repository frontend sources and return status codes."""
    root = tmp_path
    js = root / "src/ignite/resources/js"
    js.mkdir(parents=True)
    (js / "clean.ts").write_text(
        "// Explain the intent.\nexport const value = 1;\n",
        encoding="utf-8",
    )
    assert comments.main(["--root", str(root)]) == 0
    assert "no commented-out code" in capsys.readouterr().out

    (js / "dirty.ts").write_text(
        "// const hidden = 1;\n",
        encoding="utf-8",
    )
    assert comments.main(["--root", str(root)]) == 1
    err = capsys.readouterr().err
    assert "Commented-out code found" in err
    assert "dirty.ts:1" in err
