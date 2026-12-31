"""The same behavior in memory and in DynamoDB (simulated with moto)."""

import boto3
import pytest
from kirothon.store import Conflict, DynamoStore, MemoryStore
from moto import mock_aws


@pytest.fixture(params=["memory", "dynamo"])
def store(request, monkeypatch):
    if request.param == "memory":
        yield MemoryStore()
        return
    for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(name, "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    with mock_aws():
        boto3.client("dynamodb").create_table(
            TableName="t", BillingMode="PAY_PER_REQUEST",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            AttributeDefinitions=[{"AttributeName": n, "AttributeType": "S"} for n in ("pk", "sk")],
        )
        yield DynamoStore("t")


def test_values_come_back_equal(store):
    item = {"name": "ありがとう", "total": 87.5, "places": [1, 2], "ok": True, "none": None, "deep": {"x": [{"y": 0.1}]}}
    store.put("TEAM", "a", item)
    assert store.get("TEAM", "a") == item
    assert type(store.get("TEAM", "a")["places"][0]) is int
    assert store.get("TEAM", "b") is None
    assert store.list("TEAM") == {"a": item} and store.list("SCORE") == {}


def test_create_is_all_or_nothing(store):
    store.create([("TEAM", "a", {"n": 1}), ("EMAIL", "x@example.com", {"team": "a"})])
    with pytest.raises(Conflict):
        store.create([("TEAM", "b", {"n": 2}), ("EMAIL", "x@example.com", {"team": "b"})])
    assert list(store.list("TEAM")) == ["a"]


def test_long_lists_need_several_pages(store):
    for n in range(12):
        store.put("REPORT", f"{n:02}", {"text": "x" * 150_000})
    assert len(store.list("REPORT")) == 12


def test_a_counter_never_passes_its_limit(store):
    # One after another: moto does not copy how DynamoDB orders requests that arrive together.
    assert [store.count("x", 5) for _ in range(8)] == [True] * 5 + [False] * 3
    assert store.count("y", 1)
