
import duckdb
import pytest

from query_doctor.agent import Agent


@pytest.fixture
def agent():
    # Avoid the normal constructor and its database-file dependency.
    obj = Agent.__new__(Agent)
    obj.original = "SELECT 1"
    obj.con = duckdb.connect(":memory:")
    yield obj
    obj.con.close()


def test_valid_select_is_accepted(agent):
    assert agent.validate_sql("SELECT 1") is True


def test_delete_is_rejected(agent):
    with pytest.raises(ValueError):
        agent.validate_sql("DELETE FROM customer")


def test_multiple_statements_are_rejected(agent):
    with pytest.raises(ValueError):
        agent.validate_sql("SELECT 1; SELECT 2")


def test_equivalent_queries_are_accepted(agent):
    agent.original = "SELECT 1"
    assert agent.equivalent("SELECT 1") is True


def test_different_queries_are_rejected(agent):
    agent.original = "SELECT 1"
    assert agent.equivalent("SELECT 2") is False


def test_duplicate_rows_are_preserved(agent):
    agent.original = "SELECT 1 UNION ALL SELECT 1"
    assert agent.equivalent("SELECT 1") is False


def test_benchmark_enforces_minimum_samples(agent, monkeypatch):
    agent.runs = 2
    agent.warmups = 0

    calls = []
    monkeypatch.setattr(
        agent,
        "benchmark_once",
        lambda sql: calls.append(sql) or 0.02
    )

    result = agent.benchmark("SELECT 1")

    assert result["runs"] == 5
    assert result["warmups"] == 1
    assert len(calls) == 6
