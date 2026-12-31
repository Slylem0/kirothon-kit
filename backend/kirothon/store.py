"""Storage. One DynamoDB table with a simple key: pk = kind of item, sk = its id.

Kinds: TEAM, EMAIL (keeps emails unique), SUBMISSION, SUMMARY (short AI result),
REPORT (full AI result), SCORE (one per judge and team), STATE, SENT (emails sent)
and COUNT (automatic reviews, one counter per team and one for the event).
"""

import copy
import json
import threading
from decimal import Decimal


class Conflict(Exception):
    """At least one of the new items already exists."""


class MemoryStore:
    """Same interface as DynamoStore, for tests and `./kirothon demo`."""

    def __init__(self):
        self.items = {}
        self.lock = threading.Lock()

    def get(self, kind, key):
        with self.lock:
            return copy.deepcopy(self.items.get((kind, key)))

    def put(self, kind, key, item):
        with self.lock:
            self.items[kind, key] = copy.deepcopy(item)

    def create(self, entries):
        with self.lock:
            if any((kind, key) in self.items for kind, key, _ in entries):
                raise Conflict
            for kind, key, item in entries:
                self.items[kind, key] = copy.deepcopy(item)

    def count(self, key, limit):
        with self.lock:
            n = self.items.get(("COUNT", key), {"n": 0})["n"]
            if n < limit:
                self.items["COUNT", key] = {"n": n + 1}
            return n < limit

    def list(self, kind):
        with self.lock:
            return {k: copy.deepcopy(v) for (found, k), v in sorted(self.items.items()) if found == kind}


class DynamoStore:
    def __init__(self, table, client=None):
        import boto3

        self.table = boto3.resource("dynamodb").Table(table)
        self.client = client or self.table.meta.client

    @staticmethod
    def _pack(kind, key, item):
        # DynamoDB does not accept floats.
        return {"pk": kind, "sk": key, **json.loads(json.dumps(item), parse_float=Decimal)}

    @staticmethod
    def _unpack(item):
        def plain(value):
            if isinstance(value, Decimal):
                return int(value) if value == value.to_integral_value() else float(value)
            if isinstance(value, dict):
                return {k: plain(v) for k, v in value.items()}
            if isinstance(value, list):
                return [plain(v) for v in value]
            return value

        return {k: plain(v) for k, v in item.items() if k not in ("pk", "sk")}

    def get(self, kind, key):
        item = self.table.get_item(Key={"pk": kind, "sk": key}, ConsistentRead=True).get("Item")
        return self._unpack(item) if item else None

    def put(self, kind, key, item):
        self.table.put_item(Item=self._pack(kind, key, item))

    def create(self, entries):
        """All or nothing, so two teams can never share a name or an email."""
        try:
            self.client.transact_write_items(TransactItems=[
                {"Put": {"TableName": self.table.name, "Item": self._pack(*entry),
                         "ConditionExpression": "attribute_not_exists(pk)"}}
                for entry in entries
            ])
        except self.client.exceptions.TransactionCanceledException as error:
            raise Conflict from error

    def count(self, key, limit):
        """Adds one and returns True, unless the limit was reached. Safe with requests at the same time."""
        try:
            self.table.update_item(
                Key={"pk": "COUNT", "sk": key}, UpdateExpression="ADD n :one",
                ConditionExpression="attribute_not_exists(n) OR n < :limit",
                ExpressionAttributeValues={":one": 1, ":limit": limit},
            )
        except self.client.exceptions.ConditionalCheckFailedException:
            return False
        return True

    def list(self, kind):
        found, extra = {}, {}
        while True:
            page = self.table.query(
                KeyConditionExpression="pk = :kind", ExpressionAttributeValues={":kind": kind},
                ConsistentRead=True, **extra,
            )
            found.update({i["sk"]: self._unpack(i) for i in page["Items"]})
            if "LastEvaluatedKey" not in page:
                return found
            extra = {"ExclusiveStartKey": page["LastEvaluatedKey"]}
