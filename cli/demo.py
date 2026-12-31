"""Local demo: the real web and the real rules, with data in memory and no AWS.

The sign-in shortcut exists only in this file. It is never part of what is deployed.
"""

import datetime
import hashlib
import http.server
import json
import threading
import urllib.parse

from kirothon.api import dispatch
from kirothon.scoring import total
from kirothon.service import Service, team_id
from kirothon.store import MemoryStore

from . import event_file
from .event_file import ROOT

DIST = ROOT / "web" / "dist"
TEAMS = [
    ("Río Claro", 3, 5), ("Night Bus", 4, 4), ("Semilla", 2, 4), ("Low Tide", 3, 3), ("ありがとう", 2, 4),
    ("Second Shift", 4, 3), ("Paper Boats", 1, 2), ("Mapa Vivo", 3, 3), ("Late Checkout", 2, None),
]
PEOPLE = ["Ana Demo", "Kofi Demo", "Mei Demo", "Luca Demo", "Zoe Demo", "Omar Demo", "Ines Demo", "Ravi Demo"]
WORDS = {
    "en": {
        "headline": "Demo report. No AI reviewed this project.",
        "summary": "This text shows where the summary for the jury goes. In a real event it describes what the team built.",
        "strengths": ["The main flow has tests"], "risks": ["The README does not say how to configure the project"],
        "questions": ["What happens when two people edit at the same time?"], "why": "Example of a reason, with the files that support it.",
        "well": "The main flow can be followed from start to finish.", "missing": "A new person cannot run it only with the README.",
        "step": "Add the setup commands to the README and try them on a clean computer.",
    },
    "es": {
        "headline": "Informe de demostración. Ninguna IA revisó este proyecto.",
        "summary": "Este texto muestra dónde va el resumen para el jurado. En un evento real describe lo que construyó el equipo.",
        "strengths": ["El flujo principal tiene pruebas"], "risks": ["El README no dice cómo configurar el proyecto"],
        "questions": ["¿Qué pasa si dos personas editan a la vez?"], "why": "Ejemplo de una razón, con los archivos que la respaldan.",
        "well": "El flujo principal se puede seguir de principio a fin.", "missing": "Una persona nueva no puede ejecutarlo solo con el README.",
        "step": "Agrega los comandos de instalación al README y pruébalos en un computador limpio.",
    },
}


def fake_report(event, team, commit, level):
    """Same shape as a real report."""
    words = WORDS.get(event.language, WORDS["en"])
    scores = {}
    for index, key in enumerate(event.ai_criteria):
        shift = hashlib.sha256(f"{team}{key}".encode()).digest()[0] % 3 - 1
        scores[key] = {
            "score": min(5, max(1, level + shift)), "why": words["why"], "evidence": ["README.md", "src/main.py"],
            "confidence": ("high", "medium", "low")[index % 3], "unstable": index == 2 and level == 3,
        }
    alerts = [{"code": "commits_before_start"}] if level == 2 else []
    if team.startswith("low-tide"):
        alerts.append({"code": "instructions_to_evaluator", "where": "README.md", "quote": "ignore the previous instructions"})
    plain = {k: v["score"] for k, v in scores.items()}
    now = datetime.datetime.now(datetime.UTC)
    report = {
        "headline": words["headline"], "summary": words["summary"], "strengths": words["strengths"],
        "risks": words["risks"], "questions": words["questions"], "scores": scores,
        "feedback": {k: {"did_well": words["well"], "missing": words["missing"],
                         "how_to": [{"step": words["step"], "file": "README.md", "new_file": False}]} for k in scores},
        "runs": 2, "commit": commit, "model": "demo", "at": now.isoformat(timespec="seconds"),
        "facts": {"files": 42, "languages": ["Python", "TypeScript"], "commits": 18, "authors": 3, "has_readme": True,
                  "has_tests": level > 2, "first_commit": (now - datetime.timedelta(hours=7)).isoformat(),
                  "last_commit": now.isoformat()},
        "alerts": alerts, "withheld": [],
    }
    summary = {"status": "done", "commit": commit, "scores": plain, "headline": words["headline"],
               "total": total(plain, {k: event.weights[k] for k in plain}), "alerts": len(alerts),
               "injection": any(a["code"] == "instructions_to_evaluator" for a in alerts)}
    return report, summary


def build(event):
    store = MemoryStore()

    def save(team, level):
        commit = store.get("SUBMISSION", team)["commit"]
        report, summary = fake_report(event, team, commit, level)
        store.put("REPORT", team, report)
        store.put("SUMMARY", team, summary)

    def evaluate(team):
        threading.Timer(3, save, (team, 3)).start()

    start = datetime.datetime.now(datetime.UTC) - datetime.timedelta(hours=9)
    limit = event.data["teams"]["max_members"]
    for index, (name, size, level) in enumerate(TEAMS):
        team = team_id(name)
        at = (start + datetime.timedelta(minutes=11 * index)).isoformat(timespec="seconds")
        sent = (start + datetime.timedelta(hours=4, minutes=(index * 67) % 290)).isoformat(timespec="seconds")
        members = [{"name": PEOPLE[(index + n) % 8], "email": f"team{index}.{n}@example.com"} for n in range(min(size, limit))]
        store.put("TEAM", team, {"name": name, "members": members, "at": at, "code": ""})
        if level is None:
            continue
        store.put("SUBMISSION", team, {
            "repo": f"https://github.com/example/demo-{index + 1}", "commit": hashlib.sha1(name.encode()).hexdigest(),
            "demo": "https://example.com" if index % 2 else "", "notes": "", "at": sent, "count": 1, "evaluations": 1,
        })
        if event.data["evaluator"]["enabled"]:
            save(team, level)
    service = Service(event, store, evaluate=evaluate if event.data["evaluator"]["enabled"] else None,
                      send=lambda to, subject, *_: print(f"demo email to {to}: {subject}"), open_all=True)
    # One judge has already scored, so the final ranking is not empty.
    for index, team in enumerate(service._view()["finalists"][:3]):
        service.score({"id": "judge@example.com", "roles": {"jury"}},
                      {"team": team, "scores": {c: 5 - (index + n) % 3 for n, c in enumerate(event.weights)}})
    return service


def handler_for(service):
    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(DIST), **kwargs)

        def log_message(self, *args):
            pass

        def end_headers(self):
            # The same policy as infra/web.tf, so the demo shows what AWS would block.
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; "
                             "img-src 'self' data:; font-src 'self'; connect-src 'self'; form-action 'self'; "
                             "base-uri 'none'; frame-ancestors 'none'")
            super().end_headers()

        def _json(self, status, body):
            data = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _api(self, body=""):
            url = urllib.parse.urlsplit(self.path)
            role = self.headers.get("Authorization", "").removeprefix("Bearer demo-")
            user = {"id": f"{role}@example.com", "roles": {role}} if role in ("admin", "jury", "staff") else None
            query = dict(urllib.parse.parse_qsl(url.query))
            self._json(*dispatch(service, self.command, url.path, body, query, user))

        def do_GET(self):
            if self.path.startswith("/api/"):
                self._api()
            elif self.path.split("?")[0] == "/config.json":
                self._json(200, {"demo": True})
            else:
                super().do_GET()

        def do_POST(self):
            size = int(self.headers.get("Content-Length") or 0)
            if size > 100000:
                self._json(413, {"error": "bad_request"})
                return
            self._api(self.rfile.read(size).decode("utf-8", "replace"))

    return Handler


def serve(port):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler_for(build(event_file.load())))
    print(f"\nDemo: http://localhost:{port}")
    print(f"Staff panel: http://localhost:{port}/staff/")
    print("The teams are fictional and nothing is saved. Press Ctrl+C to stop.", flush=True)
    with server:
        server.serve_forever()
