from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_required_repository_skeleton_exists() -> None:
    required_paths = [
        "packages/mcp-server",
        "packages/supervisor",
        "packages/godot-addon",
        "packages/schemas",
        "packages/examples",
        "docs/features",
        "docs/testing",
    ]

    for relative_path in required_paths:
        assert (ROOT / relative_path).exists(), f"{relative_path} should exist"


def test_readme_contains_setup_and_test_commands() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf8")

    assert "## Setup" in readme
    assert "python -m pytest packages/supervisor/tests" in readme
    assert "npm test --workspace packages/mcp-server" in readme
