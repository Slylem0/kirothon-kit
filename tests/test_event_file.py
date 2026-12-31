import json
import re

import pytest
from kirothon.config import Event

from cli import event_file
from cli.demo import build
from cli.event_file import ROOT


def edit(data, path, value):
    *keys, last = path.split(".")
    for key in keys:
        data = data[int(key)] if key.isdigit() else data[key]
    data[int(last) if last.isdigit() else last] = value


@pytest.mark.parametrize("path", [ROOT / "event.yaml", *sorted((ROOT / "examples").glob("*.yaml"))], ids=lambda p: p.name)
def test_included_files_are_valid(path):
    assert event_file.problems(event_file.read(path))[0] == []


@pytest.mark.parametrize("path, value, message", [
    ("rubric.0.weight", 10, "add up to 85"), ("rubric.0.id", "pitch", "same id"), ("rubric.0.color", "red", "color"),
    ("schedule.finals", "2027-05-15", "schedule.finals"), ("schedule.finals", "2027-02-31T10:00:00Z", "real date"),
    ("schedule.finals", "2027-01-01T10:00:00Z", "later than"), ("event.timezone", "Mars/Base", "does not exist"),
    ("event.default_language", "fr", "one of"), ("event.languages", ["en", "xx"], "xx.json is missing"),
    ("teams.min_members", 9, "bigger"), ("theme.primary", "#FFFFFF", "too light"), ("theme.accent", "#000000", "too dark"),
    ("theme.logo", "no.svg", "does not exist"), ("theme.mascot", "no.svg", "does not exist"), ("deploy.domain", "a.example.com", "go together"), ("deploy.region", "eu-north-1", "does not run in"),
    ("emails.enabled", True, "still the example"), ("rubric.0.caps", [{"missing": "a", "contains": "(", "max_score": 1}], "regular"),
])
def test_mistakes_are_explained(data, path, value, message):
    edit(data, path, value)
    assert any(message in e for e in event_file.problems(data)[0])


@pytest.mark.parametrize("changes, message", [
    ({"provider": "kiro-cli"}, "needs runs_on: computer"), ({"provider": "openai-compatible"}, "base_url is empty"),
    ({"provider": "openai-compatible", "base_url": "http://localhost:11434/v1"}, "can only reach"),
    ({"model": "claude-sonnet-5-6"}, "not a Bedrock name"), ({"provider": "anthropic"}, "Here use claude-sonnet-5-6"),
])
def test_evaluator_options_that_cannot_work(data, changes, message):
    data["evaluator"].update(changes)
    assert any(message in e for e in event_file.problems(data)[0])


@pytest.mark.parametrize("changes", [
    {"provider": "kiro-cli", "model": "auto"},
    {"provider": "openai-compatible", "base_url": "http://localhost:11434/v1", "model": "qwen3"},
])
def test_a_computer_works_from_any_region(data, changes):
    data["evaluator"].update(changes, runs_on="computer")
    data["deploy"]["region"] = "eu-north-1"
    assert event_file.problems(data)[0] == []


def test_missing_translations_are_a_warning(data):
    data["event"]["tagline"] = {"en": "Hi"}
    errors, warnings = event_file.problems(data)
    assert not errors and "event.tagline: no text for es" in warnings


def test_dates_stay_as_text(data):
    assert isinstance(data["schedule"]["finals"], str)


def test_every_locale_has_the_same_texts():
    def flat(value, path=""):
        if isinstance(value, dict):
            return {k: v for key, item in value.items() for k, v in flat(item, f"{path}.{key}").items()}
        if isinstance(value, list):
            return flat(dict(enumerate(value)), path)
        return {path: sorted(re.findall(r"{\w+}", value))}

    files = {p.name: flat(json.loads(p.read_text())) for p in (ROOT / "locales").glob("*.json")}
    assert all(texts == files["en.json"] for texts in files.values())


def test_every_error_code_has_a_text():
    source = (ROOT / "backend/kirothon/service.py").read_text() + (ROOT / "backend/kirothon/api.py").read_text()
    codes = set(re.findall(r'ApiError\("(\w+)"', source)) | set(re.findall(r'"error": "(\w+)"', source))
    codes |= set(re.findall(r'"(\w+_(?:closed|not_open))"', source)) | {"team_taken", "email_taken"}
    texts = json.loads((ROOT / "locales/en.json").read_text())["errors"]
    assert codes - texts.keys() == set()


@pytest.mark.parametrize("name", ["event.yaml", "examples/kirothon.yaml"])
def test_the_demo_works_with_any_event(name):
    event = Event(event_file.read(ROOT / name))
    seen = build(event).dashboard({"id": "a", "roles": {"admin"}})
    assert len(seen["finalists"]) == event.data["finalists"] and len(seen["final"]) == 3


def test_past_dates_and_the_ghost_are_a_warning(data):
    data["schedule"] = {key: value.replace("2027", "2020") for key, value in data["schedule"].items()}
    errors, warnings = event_file.problems(data)
    assert not errors and "in the past" in " ".join(warnings) and "Kiro ghost" in " ".join(warnings)
