"""Overlap catalog parse with executor warmup."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from sql_test.engine import Catalog, Executor
from sql_test.executors import DuckDBExecutor
from sql_test.integrations.config import RepositoryConfig


def warm_startup(
    repository: Path,
    executor_factory: Callable[[], Executor] = DuckDBExecutor,
) -> tuple[Catalog, Executor]:
    """Build the catalog and warm the executor at the same time.

    Lineage parse does not need a DB; opening DuckDB/Spark does not need the
    catalog. Overlapping them cuts cold-start time before the first plan/run.
    """
    config = RepositoryConfig.load(repository)
    with ThreadPoolExecutor(max_workers=2) as pool:
        catalog = pool.submit(config.catalog)
        executor = pool.submit(executor_factory)
        return catalog.result(), executor.result()
