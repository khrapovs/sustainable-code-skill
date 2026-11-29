import os
import subprocess
from pathlib import Path

import pytest


@pytest.fixture
def install_environment(tmp_path: Path) -> tuple[dict[str, str], Path, Path]:
    repo = tmp_path / "repo"
    skill = repo / "skills" / "sustainable-code"
    (skill / "references").mkdir(parents=True)
    (skill / "scripts").mkdir()
    (skill / "SKILL.md").write_text("skill definition")
    (skill / "references" / "guide.md").write_text("reference")
    (skill / "scripts" / "measure.py").write_text("measurement")

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    git = bin_dir / "git"
    git.write_text(
        "#!/bin/sh\n"
        'if [ "${MOCK_GIT_FAIL:-}" = 1 ]; then echo "clone failed" >&2; exit 1; fi\n'
        'cp -R "$MOCK_REPO" "$5"\n'
    )
    git.chmod(0o755)
    home = tmp_path / "home"
    home.mkdir()
    env = os.environ | {"HOME": str(home), "PATH": f"{bin_dir}:{os.environ['PATH']}", "MOCK_REPO": str(repo)}
    return env, home / ".agents" / "skills" / "sustainable-code", skill


def run_installer(env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["sh", str(Path(__file__).resolve().parents[1] / "install.sh")],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_installs_complete_skill(install_environment: tuple[dict[str, str], Path, Path]) -> None:
    env, destination, _ = install_environment
    result = run_installer(env)

    assert result.returncode == 0, result.stderr
    assert (destination / "SKILL.md").read_text() == "skill definition"
    assert (destination / "references" / "guide.md").read_text() == "reference"
    assert (destination / "scripts" / "measure.py").read_text() == "measurement"
    assert str(destination) in result.stdout


def test_refuses_to_overwrite_existing_skill(install_environment: tuple[dict[str, str], Path, Path]) -> None:
    env, destination, _ = install_environment
    destination.mkdir(parents=True)
    (destination / "SKILL.md").write_text("existing")

    result = run_installer(env)

    assert result.returncode != 0
    assert "already exists" in result.stderr
    assert (destination / "SKILL.md").read_text() == "existing"


@pytest.mark.parametrize("failure", ["clone", "missing-skill"])
def test_reports_installation_failure(install_environment: tuple[dict[str, str], Path, Path], *, failure: str) -> None:
    env, destination, skill = install_environment
    if failure == "clone":
        env["MOCK_GIT_FAIL"] = "1"
    else:
        (skill / "SKILL.md").unlink()

    result = run_installer(env)

    assert result.returncode != 0
    assert ("clone failed" if failure == "clone" else "skill definition not found") in result.stderr
    assert not destination.exists()
