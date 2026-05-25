from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[3]
STATUS_FILE = ROOT / "STATUS.md"

_SOURCE_REPO_ONLY = pytest.mark.skipif(
    not STATUS_FILE.exists(),
    reason=(
        "STATUS.md only exists in the upstream development repo; "
        "distributed copies do not ship the dev-process log."
    ),
)


def test_readme_lists_release_gate_commands() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf8")
    required = [
        "godot-sight doctor --json",
        "godot-sight project-info --project",
        "godot-sight verify --project",
        "godot-sight run --project",
        "godot-sight stop --project",
        "godot-sight logs --project",
        "godot-sight scene-tree --project",
        "godot-sight screenshot --project",
        "godot-sight input --project",
        "godot-sight playtest --project",
        "godot-sight report latest --project",
    ]

    for command in required:
        assert command in readme


@_SOURCE_REPO_ONLY
def test_status_records_release_gate_completion() -> None:
    status = STATUS_FILE.read_text(encoding="utf8")

    assert "Current slice: Complete" in status
    assert "Slice: 15 - Release Gate" in status
    assert "Release gate green" in status


@_SOURCE_REPO_ONLY
def test_status_has_no_undocumented_blockers() -> None:
    status = STATUS_FILE.read_text(encoding="utf8")

    assert "## Blockers\n\nNone known." in status
