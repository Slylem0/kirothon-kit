"""Everything a person can do in Kirothon Kit. The web, the demo and AWS all go through here.

Errors are codes, not sentences: the web translates them with locales/<language>.json.
"""

import datetime
import hashlib
import hmac
import re
import secrets
import unicodedata

from . import github, mail, scoring
from .store import Conflict

EMAIL = re.compile(r"[^@\s<>\"(),:;\\]{1,64}@[A-Za-z0-9-]{1,63}(\.[A-Za-z0-9-]{1,63})+")
CODE_LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # without 0/O, 1/I/L
EMAIL_BATCH = 40


class ApiError(Exception):
    """Never use status 404: CloudFront would replace the answer with the web page for wrong addresses."""

    def __init__(self, code, status=400):
        super().__init__(code)
        self.code, self.status = code, status


def clean(value, limit=200):
    """Plain text on one line, without control or invisible characters."""
    if not isinstance(value, str):
        return ""
    text = "".join(" " if c.isspace() else c for c in unicodedata.normalize("NFKC", value))
    return " ".join("".join(c for c in text if unicodedata.category(c)[0] != "C").split())[:limit]


def team_id(name):
    """Stable id for any alphabet: two spellings of the same name share it."""
    key = unicodedata.normalize("NFKC", name).casefold()
    ascii_part = unicodedata.normalize("NFKD", key).encode("ascii", "ignore").decode()
    slug = re.sub("[^a-z0-9]+", "-", ascii_part).strip("-")[:30].strip("-")
    return "-".join(filter(None, [slug, hashlib.sha256(key.encode()).hexdigest()[:8]]))


class Service:
    def __init__(self, event, store, evaluate=None, send=None, now=None, open_all=False):
        self.event = event
        self.store = store
        self.evaluate = evaluate  # function(team_id) that starts an evaluation
        self.send = send  # function(to, subject, text, html)
        self.now = now or (lambda: datetime.datetime.now(datetime.UTC))
        self.open_all = open_all  # the demo ignores the schedule

    def _stamp(self):
        return self.now().astimezone(datetime.UTC).isoformat(timespec="seconds")

    def _window(self, opens, closes, early, late):
        if self.open_all:
            return
        if self.now() < self.event.date(opens):
            raise ApiError(early, 403)
        if self.now() > self.event.date(closes):
            raise ApiError(late, 403)

    # --- Public ---------------------------------------------------------------

    def register(self, data):
        if data.get("website"):  # hidden field: only bots fill it in
            return {"team": clean(data.get("team"), 60), "code": self._new_code()}
        self._window("registration_opens", "registration_closes", "registration_not_open", "registration_closed")
        name = clean(data.get("team"), 61)
        if not 2 <= len(name) <= 60:
            raise ApiError("team_name_length")
        members = data.get("members")
        teams = self.event.data["teams"]
        if not isinstance(members, list) or not teams["min_members"] <= len(members) <= teams["max_members"]:
            raise ApiError("team_size")
        if data.get("consent") is not True:
            raise ApiError("consent_required")
        people = []
        for member in members:
            member = member if isinstance(member, dict) else {}
            person = {"name": clean(member.get("name"), 100), "email": clean(member.get("email")).lower()}
            if len(person["name"]) < 2:
                raise ApiError("member_name")
            if not EMAIL.fullmatch(person["email"]):
                raise ApiError("member_email")
            people.append(person)
        emails = {p["email"] for p in people}
        if len(emails) != len(people):
            raise ApiError("repeated_email")
        team, code = team_id(name), self._new_code()
        entry = {"name": name, "members": people, "at": self._stamp(), "code": self._hash(team, code)}
        try:
            self.store.create([("TEAM", team, entry)] + [("EMAIL", e, {"team": team}) for e in sorted(emails)])
        except Conflict:
            taken = self.store.get("TEAM", team)
            raise ApiError("team_taken" if taken else "email_taken", 409) from None
        return {"team": name, "code": code}

    def submit(self, data):
        self._window("hacking_starts", "submissions_close", "submissions_not_open", "submissions_closed")
        received = self._stamp()
        team = team_id(clean(data.get("team"), 61))
        entry = self.store.get("TEAM", team)
        code = re.sub("[^A-Z0-9]", "", clean(data.get("code")).upper())
        # Same answer for both mistakes, so nobody can find out which teams exist.
        if not entry or not hmac.compare_digest(entry["code"], self._hash(team, code)):
            raise ApiError("wrong_team_or_code", 403)
        repo = github.clean_url(data.get("repo"))
        if not repo:
            raise ApiError("repo_url")
        demo = clean(data.get("demo"), 500)
        if demo and not re.fullmatch(r"https://[^\s\"'<>]+", demo):
            raise ApiError("demo_url")
        try:
            commit = github.latest_commit(repo)
        except github.RepoError:
            raise ApiError("repo_not_found") from None
        old = self.store.get("SUBMISSION", team) or {}
        same = (old.get("repo"), old.get("commit")) == (repo, commit)
        limits = self.event.data["evaluator"]
        automatic = (
            bool(self.evaluate) and not same
            and self.store.count(f"team#{team}", limits["max_per_team"])
            and self.store.count("event", limits["max_total"])
        )
        self.store.put("SUBMISSION", team, {
            "repo": repo, "commit": commit, "demo": demo, "notes": clean(data.get("notes"), 1000),
            "at": old["at"] if same else received,  # resending the same work keeps its place
            "count": old.get("count", 0) + 1,
        })
        if automatic:
            self._start(team, commit)
        elif not same:
            self.store.put("SUMMARY", team, {"status": "waiting", "commit": commit})
        by_hand = bool(self.evaluate) and not same and not automatic  # an admin has to start the review
        return {"team": entry["name"], "repo": repo, "commit": commit, "by_hand": by_hand}

    def results(self):
        return (self.store.get("STATE", "results") or {"published": False})

    # --- Staff ----------------------------------------------------------------

    def dashboard(self, user):
        user = self._allow(user, "admin", "staff", "jury")
        view = self._view()
        only_jury = not user["roles"] & {"admin", "staff"}
        chosen = set(view["finalists"])
        teams = {}
        for key, team in view["teams"].items():
            if only_jury and key not in chosen:
                continue
            teams[key] = {
                "name": team["name"], "at": team["at"], "size": len(team["members"]),
                "submission": view["submissions"].get(key), "evaluation": view["summaries"].get(key),
            }
            if not only_jury:
                teams[key]["members"] = team["members"]
        full = "admin" in user["roles"]
        return {
            "user": {"id": user["id"], "roles": sorted(user["roles"])},
            "now": self._stamp(),
            "teams": teams,
            "ranking": view["ranking"] if not only_jury else [],
            "finalists": view["finalists"],
            "final": view["final"] if full else [],
            "scores": [s for s in view["scores"] if full or s["judge"] == user["id"]],
            "swaps": view["swaps"] if full else [],
            "published": self.results()["published"],
            "judging_open": self._judging_open(),
            "emails_sent": len(self.store.list("SENT")) if full else 0,
        }

    def report(self, user, data):
        user = self._allow(user, "admin", "staff", "jury")
        team = str(data.get("team"))
        if not user["roles"] & {"admin", "staff"} and team not in self._view()["finalists"]:
            raise ApiError("not_found")
        report = self.store.get("REPORT", team)
        if not report:
            raise ApiError("not_found")
        return report

    def score(self, user, data):
        user = self._allow(user, "admin", "jury")
        if not self._judging_open():
            raise ApiError("judging_not_open", 403)
        team, scores = str(data.get("team")), data.get("scores")
        if team not in self._view()["finalists"]:
            raise ApiError("not_finalist")
        if not scoring.valid_scores(scores, self.event.weights):
            raise ApiError("scores")
        self.store.put("SCORE", f"{team}#{user['id']}", {
            "team": team, "judge": user["id"], "scores": scores,
            "comment": clean(data.get("comment"), 1000), "at": self._stamp(),
        })
        return {}

    def evaluate_team(self, user, data):
        """Evaluates one team, or every team whose latest commit has no report."""
        self._allow(user, "admin")
        if not self.evaluate:
            raise ApiError("evaluator_disabled")
        submissions, summaries = self.store.list("SUBMISSION"), self.store.list("SUMMARY")
        team = data.get("team")
        if team:
            if team not in submissions:
                raise ApiError("not_found")
            pending = [team]
        else:
            pending = [
                t for t, s in submissions.items()
                if summaries.get(t, {}).get("status") != "done" or summaries[t]["commit"] != s["commit"]
            ]
        for key in pending:
            self._start(key, submissions[key]["commit"])
        return {"started": len(pending)}

    def swap(self, user, data):
        user = self._allow(user, "admin")
        state = self.store.get("STATE", "swaps") or {"swaps": []}
        if data.get("reset") is True:
            state["swaps"] = []
        else:
            view = self._view()
            out, into = data.get("out"), data.get("in")
            if out not in view["finalists"] or into in view["finalists"] or into not in view["submissions"]:
                raise ApiError("swap")
            state["swaps"].append({"out": out, "in": into, "by": user["id"], "at": self._stamp()})
        self.store.put("STATE", "swaps", state)
        return {}

    def publish(self, user, data):
        """Saves a frozen copy, so later changes never leak to the public page."""
        self._allow(user, "admin")
        if data.get("published") is not True:
            self.store.put("STATE", "results", {"published": False})
            return {}
        view = self._view()
        if not view["final"]:
            raise ApiError("nothing_to_publish")
        self.store.put("STATE", "results", {"published": True, "at": self._stamp(), "podium": [
            {"place": r["place"], "team": view["teams"][r["team"]]["name"], "total": r["total"],
             "repo": view["submissions"][r["team"]]["repo"]} for r in view["final"]
        ]})
        return {}

    def new_code(self, user, data):
        """For teams that lost their code. The old one stops working."""
        self._allow(user, "admin")
        team = str(data.get("team"))
        entry = self.store.get("TEAM", team)
        if not entry:
            raise ApiError("not_found")
        code = self._new_code()
        self.store.put("TEAM", team, dict(entry, code=self._hash(team, code)))
        return {"code": code}

    def send_feedback(self, user, data):
        """Emails each leader once per commit, in batches. The web calls it until left = 0."""
        user = self._allow(user, "admin")
        if not self.send:
            raise ApiError("emails_disabled")
        submissions, summaries = self.store.list("SUBMISSION"), self.store.list("SUMMARY")
        sent = self.store.list("SENT")
        ready = [
            t for t, s in submissions.items()
            if summaries.get(t, {}).get("status") == "done" and summaries[t]["commit"] == s["commit"]
            and f"{t}#{s['commit']}" not in sent
        ]
        test = data.get("test") is True  # sends one example to the admin
        done = failed = 0
        for team in ready[: 1 if test else EMAIL_BATCH]:
            entry, report = self.store.get("TEAM", team), self.store.get("REPORT", team)
            to = user["id"] if test else entry["members"][0]["email"]
            try:
                self.send(to, *mail.feedback(self.event, entry["name"], report))
            except Exception as error:  # one bad address must not stop the rest
                print(f"email to team {team} failed: {type(error).__name__}")
                failed += 1
                continue
            done += 1
            if not test:
                self.store.put("SENT", f"{team}#{submissions[team]['commit']}", {"at": self._stamp()})
        left = 0 if test else max(0, len(ready) - EMAIL_BATCH)
        return {"sent": done, "failed": failed, "left": left}

    # --- Helpers --------------------------------------------------------------

    def _view(self):
        view = {
            "teams": self.store.list("TEAM"), "submissions": self.store.list("SUBMISSION"),
            "summaries": self.store.list("SUMMARY"), "scores": list(self.store.list("SCORE").values()),
            "swaps": (self.store.get("STATE", "swaps") or {"swaps": []})["swaps"],
        }
        view["ranking"] = scoring.ai_ranking(self.event, view["submissions"], view["summaries"])
        view["finalists"] = scoring.finalists(self.event, view["submissions"], view["ranking"], view["swaps"])
        view["final"] = scoring.final_ranking(self.event, view["finalists"], view["submissions"], view["scores"])
        return view

    def _judging_open(self):
        return self.open_all or self.now() > self.event.date("submissions_close")

    def _start(self, team, commit):
        self.store.put("SUMMARY", team, {"status": "queued", "commit": commit})
        try:
            self.evaluate(team)
        except Exception as error:  # the submission is already saved and must not be lost
            print(f"could not start the evaluation of {team}: {error}")
            self.store.put("SUMMARY", team, {"status": "failed", "commit": commit})

    @staticmethod
    def _allow(user, *roles):
        if not user:
            raise ApiError("sign_in", 401)
        if not user["roles"] & set(roles):
            raise ApiError("not_allowed", 403)
        return user

    @staticmethod
    def _new_code():
        letters = "".join(secrets.choice(CODE_LETTERS) for _ in range(8))
        return letters[:4] + "-" + letters[4:]

    @staticmethod
    def _hash(team, code):
        return hashlib.sha256(f"{team}:{code.replace('-', '')}".encode()).hexdigest()
