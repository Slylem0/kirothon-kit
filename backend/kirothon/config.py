"""Reads the event configuration. In AWS it is JSON made by Terraform from event.yaml."""

import datetime
import json
import os
from pathlib import Path


class Event:
    def __init__(self, data):
        self.data = data
        self.rubric = data["rubric"]
        self.weights = {c["id"]: c["weight"] for c in self.rubric}
        self.ai_criteria = [c["id"] for c in self.rubric if c["judged_by"] == "both"]
        self.language = data["event"]["default_language"]

    @property
    def has_first_cut(self):
        """False when the jury scores every team instead of a short list."""
        return bool(self.data["evaluator"]["enabled"] and self.data["finalists"] and self.ai_criteria)

    def date(self, name):
        return datetime.datetime.fromisoformat(self.data["schedule"][name])

    def text(self, value, language=None):
        """Resolves a text that may have one version per language."""
        if isinstance(value, str):
            return value
        return value.get(language or self.language) or value.get(self.language) or next(iter(value.values()))


def load():
    path = Path(os.environ.get("KIROTHON_EVENT") or Path(__file__).resolve().parents[1] / "event.json")
    return Event(json.loads(path.read_text(encoding="utf-8")))


def locale(language):
    folder = Path(os.environ.get("KIROTHON_LOCALES") or Path(__file__).resolve().parents[1] / "locales")
    return json.loads((folder / f"{language}.json").read_text(encoding="utf-8"))
