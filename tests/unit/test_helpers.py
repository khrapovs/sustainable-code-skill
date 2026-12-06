import argparse
import json
import sys
from pathlib import Path
from typing import Generator

import pytest
from scripts.helpers import CodeMetrics, SustainableCodeAnalyzer, cli_compare, cli_measure, main


@pytest.fixture(scope="session", autouse=True)
def cleanup_emissions_csv() -> Generator[None, None, None]:
    """Clean up emissions.csv file created by CodeCarbon after tests complete."""
    yield
    csv_file = Path("emissions.csv")
    if csv_file.exists():
        csv_file.unlink()
        print(f"\nCleaned up {csv_file.name}")


class TestCodeMetrics:
    """Tests for CodeMetrics class."""

    def test_initialization(self) -> None:
        """Test CodeMetrics initialization with valid values."""
        metrics = CodeMetrics(emissions_kg=0.001, energy_kwh=0.00001, duration_s=5.0)
        assert metrics.emissions_kg == 0.001
        assert metrics.energy_kwh == 0.00001
        assert metrics.duration_s == 5.0

    def test_emissions_g_conversion(self) -> None:
        """Test conversion from kg to grams."""
        metrics = CodeMetrics(emissions_kg=0.001, energy_kwh=0.00001, duration_s=1.0)
        assert metrics.emissions_g == 1.0

    def test_emissions_rate_g_per_s(self) -> None:
        """Test emissions rate calculation."""
        metrics = CodeMetrics(emissions_kg=0.001, energy_kwh=0.00001, duration_s=5.0)
        assert metrics.emissions_rate_g_per_s == pytest.approx(0.2, abs=0.001)

    def test_emissions_rate_with_zero_duration(self) -> None:
        """Test emissions rate returns 0 when duration is 0."""
        metrics = CodeMetrics(emissions_kg=0.001, energy_kwh=0.00001, duration_s=0)
        assert metrics.emissions_rate_g_per_s == 0

    def test_to_dict(self) -> None:
        """Test conversion to dictionary."""
        metrics = CodeMetrics(emissions_kg=0.001, energy_kwh=0.00001, duration_s=5.0)
        result = metrics.to_dict()

        assert isinstance(result, dict)
        assert "emissions_kg" in result
        assert "emissions_g" in result
        assert "energy_kwh" in result
        assert "duration_s" in result
        assert "emissions_rate_g_per_s" in result
        assert result["emissions_kg"] == 0.001
        assert result["emissions_g"] == 1.0

    def test_to_string(self) -> None:
        """Test string formatting."""
        metrics = CodeMetrics(emissions_kg=0.001, energy_kwh=0.00001, duration_s=5.0)
        result = metrics.to_string()

        assert isinstance(result, str)
        assert "CO₂" in result
        assert "0.001000" in result
        assert "kg CO₂eq" in result
        assert "kWh" in result
        assert "seconds" in result

    def test_compare_reduction(self) -> None:
        """Test comparison showing reduction."""
        baseline = CodeMetrics(emissions_kg=0.002, energy_kwh=0.00002, duration_s=10.0)
        optimized = CodeMetrics(emissions_kg=0.001, energy_kwh=0.00001, duration_s=5.0)

        result = baseline.compare(optimized)

        assert result["baseline_kg"] == 0.002
        assert result["optimized_kg"] == 0.001
        assert result["reduction_kg"] == 0.001
        assert result["reduction_pct"] == 50.0
        assert result["direction"] == "reduction"

    def test_compare_increase(self) -> None:
        """Test comparison showing increase."""
        baseline = CodeMetrics(emissions_kg=0.001, energy_kwh=0.00001, duration_s=5.0)
        worse = CodeMetrics(emissions_kg=0.002, energy_kwh=0.00002, duration_s=10.0)

        result = baseline.compare(worse)

        assert result["reduction_kg"] == -0.001
        assert result["direction"] == "increase"

    def test_compare_zero_baseline(self) -> None:
        """Test comparison with zero baseline."""
        baseline = CodeMetrics(emissions_kg=0.0, energy_kwh=0.0, duration_s=0.0)
        other = CodeMetrics(emissions_kg=0.001, energy_kwh=0.00001, duration_s=5.0)

        result = baseline.compare(other)

        assert result["reduction_pct"] == 0


class TestSustainableCodeAnalyzer:
    """Tests for SustainableCodeAnalyzer class."""

    def test_measure_simple_code(self) -> None:
        """Test measuring a simple code snippet."""
        code = "x = 1 + 1"
        metrics = SustainableCodeAnalyzer.measure_code(code)

        assert isinstance(metrics, CodeMetrics)
        assert metrics.emissions_kg >= 0
        assert metrics.energy_kwh >= 0
        assert metrics.duration_s > 0

    def test_measure_code_with_setup(self) -> None:
        """Test measuring code with setup code."""
        setup = "data = [1, 2, 3, 4, 5]"
        code = "result = sum(data)"

        metrics = SustainableCodeAnalyzer.measure_code(code, setup_code=setup)

        assert isinstance(metrics, CodeMetrics)
        assert metrics.emissions_kg >= 0

    def test_measure_code_custom_project_name(self) -> None:
        """Test measuring with custom project name."""
        code = "x = 42"
        metrics = SustainableCodeAnalyzer.measure_code(code, project_name="test-project")

        assert isinstance(metrics, CodeMetrics)

    def test_compare_implementations(self) -> None:
        """Test comparing two implementations."""
        original = "result = sum(range(10))"
        optimized = "result = 45"

        result = SustainableCodeAnalyzer.compare_implementations(original=original, optimized=optimized)

        assert isinstance(result, dict)
        assert "original" in result
        assert "optimized" in result
        assert "comparison" in result
        assert isinstance(result["original"], dict)
        assert isinstance(result["optimized"], dict)
        assert isinstance(result["comparison"], dict)

    def test_compare_with_setup_code(self) -> None:
        """Test comparison with setup code."""
        setup = "data = range(100)"
        original = "result = sum(data)"
        optimized = "result = sum(range(100))"

        result = SustainableCodeAnalyzer.compare_implementations(
            original=original, optimized=optimized, setup_code=setup
        )

        assert "original" in result
        assert "optimized" in result
        assert "comparison" in result

    def test_compare_returns_correct_structure(self) -> None:
        """Test comparison result has expected structure."""
        original = "x = 1"
        optimized = "y = 1"

        result = SustainableCodeAnalyzer.compare_implementations(original=original, optimized=optimized)
        comp = result["comparison"]

        assert "baseline_kg" in comp
        assert "optimized_kg" in comp
        assert "reduction_kg" in comp
        assert "reduction_pct" in comp
        assert "direction" in comp

    def test_measure_code_runs_main_guard(self, tmp_path: Path) -> None:
        """Test measure_code executes code inside if __name__ == '__main__'."""
        marker = tmp_path / "ran.txt"
        code = f"from pathlib import Path\nif __name__ == '__main__':\n    Path({str(marker)!r}).write_text('ok')"

        SustainableCodeAnalyzer.measure_code(code)

        assert marker.read_text() == "ok"

    def test_cli_measure_runs_main_guard_with_file_path(self, tmp_path: Path) -> None:
        """Test cli_measure executes __main__ with __file__ set to the script path."""
        script = tmp_path / "target.py"
        marker = tmp_path / "out.txt"
        script.write_text(
            f"from pathlib import Path\nif __name__ == '__main__':\n    Path({str(marker)!r}).write_text(__file__)"
        )

        cli_measure(argparse.Namespace(file=str(script), json=False))

        assert marker.read_text() == str(script)

    def test_cli_compare_runs_main_guards_with_file_paths(self, tmp_path: Path) -> None:
        """Test cli_compare executes __main__ with __file__ set for both files."""
        before, after = tmp_path / "before.py", tmp_path / "after.py"
        before_out, after_out = tmp_path / "before.txt", tmp_path / "after.txt"
        for script, out in ((before, before_out), (after, after_out)):
            script.write_text(
                f"from pathlib import Path\nif __name__ == '__main__':\n    Path({str(out)!r}).write_text(__file__)"
            )

        cli_compare(argparse.Namespace(before=str(before), after=str(after), json=False))

        assert before_out.read_text() == str(before)
        assert after_out.read_text() == str(after)

    def test_measure_code_avoids_emissions_csv_and_redirects_stdout(
        self, *, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Test measure_code leaves stdout clean and creates no emissions.csv."""
        monkeypatch.chdir(tmp_path)

        SustainableCodeAnalyzer.measure_code("print('target noise')")

        captured = capsys.readouterr()
        assert captured.out == ""
        assert "target noise" in captured.err
        assert not (tmp_path / "emissions.csv").exists()

    def test_cli_measure_json_outputs_pure_json(self, *, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        """Test cli_measure --json writes only JSON to stdout and diagnostics to stderr."""
        script = tmp_path / "sample.py"
        script.write_text("print('noisy')\nx = sum(range(10))")

        cli_measure(argparse.Namespace(file=str(script), json=True))

        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert "emissions_kg" in data
        assert "Measuring" in captured.err

    def test_cli_compare_json_outputs_pure_json(self, *, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        """Test cli_compare --json writes only JSON to stdout and diagnostics to stderr."""
        before, after = tmp_path / "before.py", tmp_path / "after.py"
        before.write_text("print('b')\nx = 1")
        after.write_text("print('a')\nx = 2")

        cli_compare(argparse.Namespace(before=str(before), after=str(after), json=True))

        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert set(data) == {"original", "optimized", "comparison"}
        assert "Comparing" in captured.err

    @pytest.mark.parametrize(
        ("subcommand", "use_existing"),
        [("measure", (False,)), ("compare", (False, True)), ("compare", (True, False))],
    )
    def test_main_missing_file_exits_3(
        self,
        *,
        subcommand: str,
        use_existing: tuple[bool, ...],
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Test missing target files print an error to stderr and exit with code 3."""
        existing = tmp_path / "exists.py"
        existing.write_text("x = 1")
        missing = tmp_path / "missing.py"
        paths = [str(existing if flag else missing) for flag in use_existing]
        monkeypatch.setattr(sys, "argv", ["helpers.py", subcommand, *paths])

        with pytest.raises(SystemExit) as exc:
            main()

        assert exc.value.code == 3
        assert "Error: Python file not found" in capsys.readouterr().err

    @pytest.mark.parametrize(
        ("code", "expected_err"),
        [
            ("def broken(:", "Invalid Python syntax"),
            ("raise ValueError('boom')", "Measured code raised ValueError: boom"),
        ],
    )
    def test_main_target_error_exits_4(
        self,
        *,
        code: str,
        expected_err: str,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Test syntax and runtime errors in measured scripts exit 4 with stderr details."""
        script = tmp_path / "bad.py"
        script.write_text(code)
        monkeypatch.setattr(sys, "argv", ["helpers.py", "measure", str(script)])

        with pytest.raises(SystemExit) as exc:
            main()

        assert exc.value.code == 4
        assert expected_err in capsys.readouterr().err

    def test_main_missing_subcommand_exits_2(
        self, *, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Test invoking CLI without a subcommand exits with code 2."""
        monkeypatch.setattr(sys, "argv", ["helpers.py"])

        with pytest.raises(SystemExit) as exc:
            main()

        assert exc.value.code == 2
        assert "usage:" in capsys.readouterr().err
