#!/usr/bin/env -S uv run
# /// script
# dependencies = [
#   "codecarbon>=3.0,<4",
# ]
# requires-python = ">=3.8"
# ///
"""
Sustainable Code Helper — Measure Python code CO2 emissions with CodeCarbon.

Run with uv:
    uv run scripts/helpers.py measure <file.py>
    uv run scripts/helpers.py compare <before.py> <after.py>
    uv run scripts/helpers.py --help

Usage as library:
    from scripts.helpers import SustainableCodeAnalyzer
    metrics = SustainableCodeAnalyzer.measure_code(code_string)
    print(metrics.to_dict())
"""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
from pathlib import Path
from typing import Any

from codecarbon import EmissionsTracker


class CodeMetrics:
    """Wrapper around CodeCarbon for measuring code emissions."""

    def __init__(self, *, emissions_kg: float, energy_kwh: float, duration_s: float) -> None:
        """Initialize metrics from CodeCarbon output.

        Args:
            emissions_kg: CO2 emissions in kg CO2eq
            energy_kwh: Energy consumed in kWh
            duration_s: Execution duration in seconds
        """
        self.emissions_kg = emissions_kg
        self.energy_kwh = energy_kwh
        self.duration_s = duration_s

    @property
    def emissions_g(self) -> float:
        """Emissions in grams."""
        return self.emissions_kg * 1000

    @property
    def emissions_rate_g_per_s(self) -> float:
        """Emissions rate in g CO2/second."""
        if self.duration_s == 0:
            return 0
        return self.emissions_g / self.duration_s

    def to_dict(self) -> dict[str, float]:
        """Convert metrics to dictionary."""
        return {
            "emissions_kg": round(self.emissions_kg, 6),
            "emissions_g": round(self.emissions_g, 4),
            "energy_kwh": round(self.energy_kwh, 8),
            "duration_s": round(self.duration_s, 2),
            "emissions_rate_g_per_s": round(self.emissions_rate_g_per_s, 4),
        }

    def to_string(self) -> str:
        """Format metrics as readable string."""
        return (
            f"CO₂: {self.emissions_kg:.6f} kg CO₂eq\n"
            f"Energy: {self.energy_kwh:.8f} kWh\n"
            f"Duration: {self.duration_s:.2f} seconds\n"
            f"Rate: {self.emissions_rate_g_per_s:.4f} g CO₂/s"
        )

    def compare(self, other: CodeMetrics) -> dict[str, Any]:
        """Compare with another CodeMetrics object.

        Args:
            other: Another CodeMetrics instance

        Returns
        -------
            Dictionary with comparison results (reduction %, etc.)
        """
        reduction_kg = self.emissions_kg - other.emissions_kg
        reduction_pct = (reduction_kg / self.emissions_kg * 100) if self.emissions_kg > 0 else 0

        return {
            "baseline_kg": round(self.emissions_kg, 6),
            "optimized_kg": round(other.emissions_kg, 6),
            "reduction_kg": round(reduction_kg, 6),
            "reduction_pct": round(reduction_pct, 2),
            "direction": "reduction" if reduction_kg > 0 else "increase",
        }


class SustainableCodeAnalyzer:
    """Main analyzer for measuring and comparing code implementations."""

    @staticmethod
    def measure_code(
        code: str, *, project_name: str = "sustainable-code", setup_code: str = "", file_path: Path | None = None
    ) -> CodeMetrics:
        """Measure emissions of a code snippet.

        Args:
            code: Python code as string (the main code to measure)
            project_name: Name for tracking (default: sustainable-code)
            setup_code: Optional setup code (imports, initialization) that runs but isn't tracked
            file_path: Optional path to the measured file, exposed as ``__file__``

        Returns
        -------
            CodeMetrics object with measurements
        """
        namespace: dict[str, Any] = {"__name__": "__main__"}
        if file_path is not None:
            namespace["__file__"] = str(file_path)
        filename = str(file_path) if file_path is not None else "<string>"

        with contextlib.redirect_stdout(sys.stderr):
            tracker = EmissionsTracker(project_name=project_name, output_methods=[], log_level="error")
            tracker.start()
            try:
                if setup_code:
                    exec(setup_code, namespace)
                exec(compile(code, filename, "exec"), namespace)
            finally:
                emissions = tracker.stop()

        final_data = tracker.final_emissions_data
        return CodeMetrics(
            emissions_kg=float(emissions or 0.0),
            energy_kwh=final_data.energy_consumed if final_data else 0.0,
            duration_s=final_data.duration if final_data else 0.0,
        )

    @staticmethod
    def compare_implementations(
        *,
        original: str,
        optimized: str,
        setup_code: str = "",
        project_name: str = "sustainable-code",
        original_path: Path | None = None,
        optimized_path: Path | None = None,
    ) -> dict[str, Any]:
        """Compare emissions between two code implementations.

        Args:
            original: Original code as string
            optimized: Optimized code as string
            setup_code: Optional setup code (imports, data) run before both
            project_name: Name for tracking
            original_path: Optional path to the original file, exposed as ``__file__``
            optimized_path: Optional path to the optimized file, exposed as ``__file__``

        Returns
        -------
            Dictionary with comparison results
        """
        original_metrics = SustainableCodeAnalyzer.measure_code(
            original, project_name=f"{project_name}-original", setup_code=setup_code, file_path=original_path
        )
        optimized_metrics = SustainableCodeAnalyzer.measure_code(
            optimized, project_name=f"{project_name}-optimized", setup_code=setup_code, file_path=optimized_path
        )

        comparison = original_metrics.compare(optimized_metrics)

        return {
            "original": original_metrics.to_dict(),
            "optimized": optimized_metrics.to_dict(),
            "comparison": comparison,
        }


def _read_python_file(file_path: Path) -> str:
    """Read a target Python file or exit with code 3 on missing/invalid path."""
    if not file_path.is_file():
        print(f"Error: Python file not found: {file_path}. Pass an existing .py file path.", file=sys.stderr)
        sys.exit(3)
    return file_path.read_text(encoding="utf-8")


def cli_measure(args: argparse.Namespace) -> None:
    """CLI: Measure emissions from a file."""
    file_path = Path(args.file)
    code = _read_python_file(file_path)
    print(f"Measuring {file_path}...", file=sys.stderr)

    metrics = SustainableCodeAnalyzer.measure_code(code, project_name=file_path.stem, file_path=file_path)
    if args.json:
        print(json.dumps(metrics.to_dict(), indent=2))
        return

    print("Results:")
    print(metrics.to_string())


def cli_compare(args: argparse.Namespace) -> None:
    """CLI: Compare two implementations."""
    before_path = Path(args.before)
    after_path = Path(args.after)
    before_code = _read_python_file(before_path)
    after_code = _read_python_file(after_path)
    print(f"Comparing {before_path} vs {after_path}...", file=sys.stderr)

    result = SustainableCodeAnalyzer.compare_implementations(
        original=before_code,
        optimized=after_code,
        project_name=before_path.stem,
        original_path=before_path,
        optimized_path=after_path,
    )
    if args.json:
        print(json.dumps(result, indent=2))
        return

    print("Original Code:")
    print("  CO₂: {:.6f} kg CO₂eq".format(result["original"]["emissions_kg"]))
    print("  Energy: {:.8f} kWh".format(result["original"]["energy_kwh"]))
    print("  Duration: {:.2f} seconds".format(result["original"]["duration_s"]))

    print("\nOptimized Code:")
    print("  CO₂: {:.6f} kg CO₂eq".format(result["optimized"]["emissions_kg"]))
    print("  Energy: {:.8f} kWh".format(result["optimized"]["energy_kwh"]))
    print("  Duration: {:.2f} seconds".format(result["optimized"]["duration_s"]))

    comp = result["comparison"]
    reduction_pct = comp["reduction_pct"]
    print("\nComparison:")
    print(f"  Reduction: {reduction_pct:.2f}%")
    print(f"  CO₂ saved: {comp['reduction_kg']:.6f} kg CO₂eq")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Measure Python code for CO2 emissions.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  uv run scripts/helpers.py measure my_code.py
  uv run scripts/helpers.py compare before.py after.py
  uv run scripts/helpers.py measure my_code.py --json

Output:
  With --json, writes JSON to stdout and diagnostics to stderr.

Exit codes:
  0  Success
  2  Invalid CLI arguments
  3  Input file not found
  4  Error executing measured code
        """,
    )

    subparsers = parser.add_subparsers(dest="command", required=True, help="Commands")

    # Measure command
    measure_parser = subparsers.add_parser("measure", help="Measure emissions of a Python file")
    measure_parser.add_argument("file", help="Python file to measure")
    measure_parser.add_argument("--json", action="store_true", help="Output JSON to stdout")
    measure_parser.set_defaults(func=cli_measure)

    # Compare command
    compare_parser = subparsers.add_parser("compare", help="Compare two Python implementations")
    compare_parser.add_argument("before", help="Original Python file")
    compare_parser.add_argument("after", help="Optimized Python file")
    compare_parser.add_argument("--json", action="store_true", help="Output JSON to stdout")
    compare_parser.set_defaults(func=cli_compare)

    args = parser.parse_args()

    try:
        args.func(args)
    except SystemExit:
        raise
    except SyntaxError as exc:
        print(f"Error: Invalid Python syntax in {exc.filename}:{exc.lineno}: {exc.msg}", file=sys.stderr)
        sys.exit(4)
    except Exception as exc:
        print(f"Error: Measured code raised {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(4)


if __name__ == "__main__":
    main()
