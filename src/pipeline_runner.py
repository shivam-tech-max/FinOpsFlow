import os
import subprocess
import sys
import time
from pathlib import Path

PIPELINE_STEPS = [
    ("Generate Mock Billing Data", "src/generate_mock_billing.py"),
    ("Setup DuckDB Warehouse", "src/setup_duckdb.py"),
    ("Normalize to FOCUS 1.0 Schema", "src/focus_normalizer.py"),
    ("Generate DAU Telemetry", "src/generate_dau_telemetry.py"),
    ("Compute Unit Economics", "src/unit_economics.py"),
    ("Detect Cost Anomalies", "src/anomaly_detector.py"),
    ("Generate FinOps Optimizations", "src/finops_optimizer.py"),
]


def run_pipeline() -> None:
  """Run the end-to-end FinOpsFlow ETL and analytics pipeline."""
  print("=" * 60)
  print("FinOpsFlow: End-to-End Pipeline Runner")
  print("=" * 60)

  total_start = time.time()
  completed = 0

  for idx, (label, script_path) in enumerate(PIPELINE_STEPS, start=1):
    if not Path(script_path).exists():
      print(f"[{idx}/{len(PIPELINE_STEPS)}] SKIPPED (not found): {script_path}")
      continue

    print(f"\n[{idx}/{len(PIPELINE_STEPS)}] Running: {label} ({script_path})")
    step_start = time.time()

    result = subprocess.run(
        [sys.executable, script_path],
        cwd=os.getcwd(),
    )
    elapsed = time.time() - step_start

    if result.returncode != 0:
      print(f"FAILED at step '{label}' (exit code {result.returncode})")
      sys.exit(result.returncode)

    print(f"Completed '{label}' in {elapsed:.2f}s")
    completed += 1

  total_elapsed = time.time() - total_start
  print("\n" + "=" * 60)
  print(
      f"Pipeline finished: {completed}/{len(PIPELINE_STEPS)} steps completed in"
      f" {total_elapsed:.2f}s"
  )
  print("=" * 60)


if __name__ == "__main__":
  run_pipeline()