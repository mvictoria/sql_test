from pathlib import Path

from sql_test.engine import Engine
from sql_test.integrations.warm import warm_startup

FIXTURE = Path(__file__).parent / "fixtures/repos/lineage-demo"


def test_warm_startup_returns_a_usable_catalog_and_executor():
    catalog, executor = warm_startup(FIXTURE)

    engine = Engine(catalog, executor)
    plan = engine.plan("medicaid_members", rows={})
    assert plan.target.name == "medicaid_members"
    assert catalog.operations
