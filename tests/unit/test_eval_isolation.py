import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    ("target", "api_key", "expected_returncode"),
    [
        ("tests/unit/test_eval_isolation.py", None, 0),
        ("tests/eval", None, 3),
        ("tests/eval", "GOOGLE_API_KEY", 0),
        ("tests/eval", "GEMINI_API_KEY", 0),
    ],
)
def test_api_key_is_only_required_for_evals(*, target: str, api_key: str | None, expected_returncode: int) -> None:
    env = os.environ.copy()
    env.pop("GOOGLE_API_KEY", None)
    env.pop("GEMINI_API_KEY", None)
    if api_key:
        env[api_key] = "test-key"

    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", target],
        cwd=Path(__file__).resolve().parents[2],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == expected_returncode, result.stdout + result.stderr
    if target == "tests/eval" and api_key is None:
        assert "GOOGLE_API_KEY or GEMINI_API_KEY" in result.stdout + result.stderr
