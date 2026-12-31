import copy
import datetime
import os

import pytest

os.environ["KIROTHON_LOCALES"] = os.path.join(os.path.dirname(__file__), "..", "locales")

from kirothon import github  # noqa: E402
from kirothon.config import Event  # noqa: E402
from kirothon.service import Service  # noqa: E402
from kirothon.store import MemoryStore  # noqa: E402

from cli import event_file  # noqa: E402

ADMIN = {"id": "admin@example.com", "roles": {"admin"}}
STAFF = {"id": "staff@example.com", "roles": {"staff"}}
JUDGE = {"id": "judge@example.com", "roles": {"jury"}}
COMMIT = "a" * 40


class World:
    """One event with a clock and a fake GitHub that each test can move."""

    def __init__(self, data):
        self.event = Event(data)
        self.store = MemoryStore()
        self.commit, self.started, self.mails = COMMIT, [], []
        self.at("registration_opens")
        self.service = Service(self.event, self.store, evaluate=self.started.append,
                               send=lambda *mail: self.mails.append(mail), now=lambda: self.time)

    def at(self, phase, minutes=1):
        self.time = self.event.date(phase) + datetime.timedelta(minutes=minutes)

    def register(self, name, **changes):
        slug = str(len(self.store.list("TEAM")))
        data = {"team": name, "members": [{"name": "Ana Test", "email": f"ana{slug}@example.com"}], "consent": True}
        return self.service.register({**data, **changes})["code"]

    def submit(self, name, code, **changes):
        return self.service.submit({"team": name, "code": code, "repo": "https://github.com/o/r", **changes})

    def review(self, team, score):
        """Saves an AI result without calling any model."""
        scores = dict.fromkeys(self.event.ai_criteria, score)
        commit = self.store.get("SUBMISSION", team)["commit"]
        self.store.put("SUMMARY", team, {"status": "done", "commit": commit, "scores": scores})
        self.store.put("REPORT", team, {
            "commit": commit, "headline": "<b>Good</b>", "scores": {k: {"score": score} for k in scores},
            "feedback": {k: {"did_well": "Works", "missing": "Tests",
                             "how_to": [{"step": "Add <script>", "file": "", "new_file": False}]} for k in scores},
        })


@pytest.fixture
def data():
    return copy.deepcopy(event_file.read())


@pytest.fixture
def world(data, monkeypatch):
    world = World(data)
    monkeypatch.setattr(github, "latest_commit", lambda url: world.commit)
    return world


@pytest.fixture
def judged(world):
    """Seven teams, already reviewed: team 0 is the best and team 6 the worst."""
    codes = {f"Team {n}": world.register(f"Team {n}") for n in range(7)}
    world.at("hacking_starts")
    for name, code in codes.items():
        world.submit(name, code)
    world.ids = [next(k for k, t in world.store.list("TEAM").items() if t["name"] == f"Team {n}") for n in range(7)]
    for n, team in enumerate(world.ids):
        world.review(team, max(1, 5 - n))
    world.at("submissions_close")
    return world
