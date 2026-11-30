"""Fresh-process-style timings: sequential catalog+executor vs Backend.warm.

Run: uv run python scripts/bench_warm_startup.py
"""

from __future__ import annotations

import statistics
import time
from pathlib import Path

from sql_test.executors import DuckDBExecutor
from sql_test.integrations.backend import Backend
from sql_test.integrations.config import RepositoryConfig

REPO = Path(__file__).resolve().parents[1] / "examples" / "cdc-example"
SAMPLES = 7


def sequential_ms() -> float:
    config = RepositoryConfig.load(REPO)
    t0 = time.perf_counter()
    _catalog = config.catalog()
    _executor = DuckDBExecutor()
    return (time.perf_counter() - t0) * 1000


def parallel_ms() -> float:
    t0 = time.perf_counter()
    Backend.duckdb().warm(REPO)
    return (time.perf_counter() - t0) * 1000


def run_fresh(label: str, body: str) -> list[float]:
    """Time `body` in a fresh interpreter each sample (includes import cost)."""
    import subprocess
    import sys

    times: list[float] = []
    for _ in range(SAMPLES):
        script = f"""
import time
from pathlib import Path
{body}
t0 = time.perf_counter()
{label}
print((time.perf_counter() - t0) * 1000)
"""
        out = subprocess.check_output([sys.executable, "-c", script], text=True)
        times.append(float(out.strip().splitlines()[-1]))
    return times


def summarize(name: str, times: list[float]) -> None:
    print(
        f"{name}: mean={statistics.mean(times):.1f}ms  "
        f"median={statistics.median(times):.1f}ms  "
        f"min={min(times):.1f}  max={max(times):.1f}  "
        f"n={len(times)}"
    )


if __name__ == "__main__":
    print(f"repository: {REPO}")
    print("--- same process (parse caches warm after first) ---")
    summarize("sequential", [sequential_ms() for _ in range(SAMPLES)])
    summarize("Backend.warm", [parallel_ms() for _ in range(SAMPLES)])

    print("--- fresh process (cold start) ---")
    seq = run_fresh(
        "config.catalog(); DuckDBExecutor()",
        "from sql_test.executors import DuckDBExecutor\n"
        "from sql_test.integrations.config import RepositoryConfig\n"
        f"config = RepositoryConfig.load(Path({str(REPO)!r}))\n",
    )
    par = run_fresh(
        f"Backend.duckdb().warm(Path({str(REPO)!r}))",
        "from pathlib import Path\nfrom sql_test.integrations.backend import Backend\n",
    )
    summarize("sequential", seq)
    summarize("Backend.warm", par)
    speedup = statistics.mean(seq) / statistics.mean(par)
    print(f"cold-start speedup: {speedup:.2f}x")
