from pathlib import Path

from sql_test.engine import Engine
from sql_test.integrations.backend import Backend

FIXTURE = Path(__file__).parent / "fixtures/repos/lineage-demo"


def test_duckdb_backend_pairs_dialect_with_executor_and_warms():
    backend = Backend.duckdb()
    assert backend.dialect == "duckdb"

    catalog, executor = backend.warm(FIXTURE)

    engine = Engine(catalog, executor)
    plan = engine.plan("medicaid_members", rows={})
    assert plan.target.name == "medicaid_members"
    assert catalog.operations
