import fcntl
import os
import pty
import subprocess
import termios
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


def run_interactive_installer(env: dict[str, str], *, answer: str) -> subprocess.CompletedProcess[str]:
    master, slave = pty.openpty()

    def set_controlling_terminal() -> None:
        os.setsid()
        fcntl.ioctl(slave, termios.TIOCSCTTY, 0)

    try:
        process = subprocess.Popen(
            ["sh"],
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            preexec_fn=set_controlling_terminal,
        )
        os.write(master, f"{answer}\n".encode())
        script = (Path(__file__).resolve().parents[1] / "install.sh").read_text()
        stdout, stderr = process.communicate(script, timeout=10)
        return subprocess.CompletedProcess(process.args, process.returncode, stdout, stderr)
    finally:
        os.close(master)
        os.close(slave)


@pytest.mark.parametrize("answer", ["y", "Y", "yes", "YES"])
def test_reinstall_replaces_existing_skill(
    install_environment: tuple[dict[str, str], Path, Path], *, answer: str
) -> None:
    env, destination, _ = install_environment
    destination.mkdir(parents=True)
    (destination / "SKILL.md").write_text("existing")
    (destination / "obsolete").write_text("old file")

    result = run_interactive_installer(env, answer=answer)

    assert result.returncode == 0, result.stderr
    assert "Replace it" in result.stderr
    assert (destination / "SKILL.md").read_text() == "skill definition"
    assert (destination / "references" / "guide.md").read_text() == "reference"
    assert not (destination / "obsolete").exists()


@pytest.mark.parametrize("answer", ["", "n", "no", "other"])
def test_declining_reinstall_preserves_existing_skill(
    install_environment: tuple[dict[str, str], Path, Path], *, answer: str
) -> None:
    env, destination, _ = install_environment
    destination.mkdir(parents=True)
    (destination / "SKILL.md").write_text("existing")

    result = run_interactive_installer(env, answer=answer)

    assert result.returncode != 0
    assert "Installation cancelled" in result.stderr
    assert (destination / "SKILL.md").read_text() == "existing"


def test_reinstall_without_terminal_preserves_existing_skill(
    install_environment: tuple[dict[str, str], Path, Path],
) -> None:
    env, destination, _ = install_environment
    destination.mkdir(parents=True)
    (destination / "SKILL.md").write_text("existing")

    result = subprocess.run(
        ["sh", str(Path(__file__).resolve().parents[1] / "install.sh")],
        env=env,
        capture_output=True,
        text=True,
        start_new_session=True,
        check=False,
    )

    assert result.returncode != 0
    assert "confirmation requires a terminal" in result.stderr
    assert (destination / "SKILL.md").read_text() == "existing"


def test_reinstall_clone_failure_preserves_existing_skill(
    install_environment: tuple[dict[str, str], Path, Path],
) -> None:
    env, destination, _ = install_environment
    destination.mkdir(parents=True)
    (destination / "SKILL.md").write_text("existing")
    env["MOCK_GIT_FAIL"] = "1"

    result = run_interactive_installer(env, answer="y")

    assert result.returncode != 0
    assert "clone failed" in result.stderr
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
