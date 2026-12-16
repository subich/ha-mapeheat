"""Keep CI read-only and dependency updates narrow, without network access."""

from pathlib import Path
import re

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((ROOT / ".github/workflows").glob("*.yml"))


def read_yaml(path: Path) -> dict:
    """Use base scalars so YAML 1.1 does not read GitHub's `on` key as True."""
    return yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)


def test_workflows_exist() -> None:
    assert {path.name for path in WORKFLOWS} == {"hacs.yml", "validate.yml"}


def test_workflows_cannot_publish_or_escalate() -> None:
    """No workflow can push, release or read secrets, even from a bot PR."""
    for path in WORKFLOWS:
        source = path.read_text(encoding="utf-8")
        workflow = read_yaml(path)
        assert "pull_request_target" not in workflow["on"], path.name
        assert workflow["permissions"] == {"contents": "read"}, path.name
        for job in workflow["jobs"].values():
            assert "permissions" not in job, path.name
        for forbidden in ("secrets.", "gh release", "git push", "automerge"):
            assert forbidden not in source, (path.name, forbidden)


def test_hacs_action_is_pinned_to_a_commit() -> None:
    workflow = read_yaml(ROOT / ".github/workflows/hacs.yml")
    for job in workflow["jobs"].values():
        for step in job["steps"]:
            assert "run" not in step
            assert re.fullmatch(r"hacs/action@[0-9a-f]{40}", step["uses"])
            assert step["with"]["category"] == "integration"


def test_validate_runs_every_check() -> None:
    workflow = read_yaml(ROOT / ".github/workflows/validate.yml")
    runs = [
        step["run"]
        for job in workflow["jobs"].values()
        for step in job["steps"]
        if "run" in step
    ]
    assert "python -m pytest -q" in runs
    assert "ruff check custom_components tests" in runs
    assert "ruff format --check custom_components tests" in runs


def test_dependency_updates_leave_coordinated_pins_alone() -> None:
    """Home Assistant, its test plugin and the API library move together by hand."""
    config = read_yaml(ROOT / ".github/dependabot.yml")
    entries = {entry["package-ecosystem"]: entry for entry in config["updates"]}
    assert set(entries) == {"github-actions", "pip"}
    assert entries["pip"]["allow"] == [{"dependency-name": "ruff"}]
