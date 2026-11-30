"""A backend pairs parse/execution dialect with the matching executor."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from sql_test.engine import Catalog, Executor
from sql_test.executors import DuckDBExecutor
from sql_test.integrations.config import RepositoryConfig


@dataclass(frozen=True)
class Backend:
    """One dialect choice: how SQL is parsed and which executor runs it.

    Catalog build and executor connect do not depend on each other; `warm`
    overlaps them for cold start. The engine is still handed a finished
    catalog and executor — it never imports a backend.
    """

    dialect: str
    executor_factory: Callable[[], Executor]

    @classmethod
    def duckdb(cls) -> Self:
        return cls(dialect="duckdb", executor_factory=DuckDBExecutor)

    def executor(self) -> Executor:
        return self.executor_factory()

    def catalog(self, config: RepositoryConfig) -> Catalog:
        return config.catalog()

    def warm(self, repository: Path) -> tuple[Catalog, Executor]:
        """Load the repository catalog while warming the executor."""
        config = RepositoryConfig.load(repository)
        with ThreadPoolExecutor(max_workers=2) as pool:
            catalog = pool.submit(self.catalog, config)
            executor = pool.submit(self.executor)
            return catalog.result(), executor.result()
