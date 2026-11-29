import errno
import os
import pty
import select
import signal
import subprocess
import time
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
    read_fd, write_fd = os.pipe()
    pid, master = pty.fork()
    if pid == 0:
        os.close(write_fd)
        os.dup2(read_fd, 0)
        os.close(read_fd)
        os.execvpe("sh", ["sh"], env)

    os.close(read_fd)
    try:
        os.write(write_fd, (Path(__file__).resolve().parents[1] / "install.sh").read_bytes())
        os.close(write_fd)
        output = b""
        answered = False
        deadline = time.monotonic() + 10
        while True:
            ready, _, _ = select.select([master], [], [], max(0, deadline - time.monotonic()))
            assert ready, "installer timed out"
            try:
                data = os.read(master, 4096)
            except OSError as error:
                if error.errno != errno.EIO:
                    raise
                break
            if not data:
                break
            output += data
            if not answered and b"[y/N]" in output:
                os.write(master, f"{answer}\n".encode())
                answered = True
        _, status = os.waitpid(pid, 0)
        pid = 0
        return subprocess.CompletedProcess(["sh"], os.waitstatus_to_exitcode(status), "", output.decode())
    finally:
        if pid:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
        os.close(master)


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


def test_reinstall_copy_failure_preserves_existing_skill(
    install_environment: tuple[dict[str, str], Path, Path],
) -> None:
    env, destination, _ = install_environment
    destination.mkdir(parents=True)
    (destination / "SKILL.md").write_text("existing")
    cp = Path(env["PATH"].split(os.pathsep)[0]) / "cp"
    cp.write_text(
        '#!/bin/sh\ncase "$2" in */skills/sustainable-code/.) echo "copy failed" >&2; exit 1 ;; esac\n'
        'exec /bin/cp "$@"\n'
    )
    cp.chmod(0o755)

    result = run_interactive_installer(env, answer="y")

    assert result.returncode != 0
    assert "could not copy the skill" in result.stderr
    assert (destination / "SKILL.md").read_text() == "existing"
    assert not list(destination.parent.glob(".sustainable-code.*"))


def test_reinstall_replaces_symlink_without_deleting_target(
    install_environment: tuple[dict[str, str], Path, Path],
) -> None:
    env, destination, skill = install_environment
    destination.parent.mkdir(parents=True)
    destination.symlink_to(skill, target_is_directory=True)

    result = run_interactive_installer(env, answer="y")

    assert result.returncode == 0, result.stderr
    assert not destination.is_symlink()
    assert (destination / "SKILL.md").read_text() == "skill definition"
    assert (skill / "SKILL.md").read_text() == "skill definition"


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
