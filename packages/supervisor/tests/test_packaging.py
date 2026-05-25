import json
from pathlib import Path

from godot_sight_supervisor.cli import main


ROOT = Path(__file__).resolve().parents[3]


def run_cli(args: list[str], monkeypatch) -> tuple[int, dict]:
    captured: list[str] = []
    monkeypatch.setattr("builtins.print", lambda value: captured.append(value))

    exit_code = main(args)

    assert captured, "CLI should print a JSON response"
    return exit_code, json.loads(captured[0])


def test_addon_install_helper_copies_bridge(tmp_path, monkeypatch) -> None:
    _, response = run_cli(["install-addon", "--project", str(tmp_path), "--json"], monkeypatch)

    assert response["status"] == "success"
    assert (tmp_path / "addons" / "godot_sight_bridge" / "plugin.cfg").exists()
    assert response["data"]["addon"]["installed"] is True


def test_readme_setup_documents_install_and_mcp_config() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf8")

    assert "python -m pip install -e packages/supervisor" in readme
    assert "godot-sight install-addon --project" in readme
    assert "packages/examples/mcp/codex.mcp.json" in readme


def test_example_mcp_config_exists() -> None:
    config = ROOT / "packages" / "examples" / "mcp" / "codex.mcp.json"

    assert config.exists()
    parsed = json.loads(config.read_text(encoding="utf8"))
    assert "godot-sight" in parsed["mcpServers"]
