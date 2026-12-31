"""Every provider against a fake server or a fake program. No network and no keys."""

import http.server
import json
import threading

import pytest
from conftest import ADMIN

from evaluator import main
from evaluator.providers import connect


@pytest.fixture
def server():
    """Answers with server.reply and remembers what it received."""
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            self.server.seen = (self.path, dict(self.headers), json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            status, kind, body = self.server.reply
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *_):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.url = f"http://127.0.0.1:{server.server_port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def compatible(server):
    return connect({"provider": "openai-compatible", "model": "m", "base_url": f"{server.url}/v1/"})


@pytest.mark.parametrize("key", [None, "test-key"])
def test_openai_compatible(server, monkeypatch, key):
    monkeypatch.delenv("EVALUATOR_API_KEY", raising=False)
    if key:
        monkeypatch.setenv("EVALUATOR_API_KEY", key)
    server.reply = 200, "application/json", json.dumps({"choices": [{"message": {"content": "hi"}}]})
    assert compatible(server)("rules", "repo") == "hi"
    path, headers, body = server.seen
    assert path == "/v1/chat/completions"
    assert headers.get("Authorization") == (f"Bearer {key}" if key else None)
    assert [m["content"] for m in body["messages"]] == ["rules", "repo"]


def test_a_server_without_json_mode_still_works(server):
    server.reply = 400, "application/json", '{"error": "unknown field response_format"}'
    with pytest.raises(RuntimeError, match="response_format"):  # asks again without it, and this fake fails again
        compatible(server)("rules", "repo")
    assert "response_format" not in server.seen[2]


def test_openai_compatible_explains_errors(server):
    server.reply = 404, "application/json", '{"error": "model not found"}'
    with pytest.raises(RuntimeError, match="404.*model not found"):
        compatible(server)("rules", "repo")


def message_stream(reason):
    events = [
        {"type": "message_start", "message": {"id": "m", "type": "message", "role": "assistant", "model": "m", "content": [],
                                              "stop_reason": None, "usage": {"input_tokens": 3, "output_tokens": 0}}},
        {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
        {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "hi"}},
        {"type": "content_block_stop", "index": 0},
        {"type": "message_delta", "delta": {"stop_reason": reason}, "usage": {"output_tokens": 1}},
        {"type": "message_stop"},
    ]
    return 200, "text/event-stream", "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)


def test_anthropic(server, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_BASE_URL", server.url)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    ask = connect({"provider": "anthropic", "model": "test-model"})
    server.reply = message_stream("end_turn")
    assert ask("rules", "repo") == "hi"
    assert server.seen[2]["system"] == "rules" and server.seen[2]["model"] == "test-model"
    server.reply = message_stream("refusal")
    with pytest.raises(RuntimeError, match="declined"):
        ask("rules", "repo")


def test_kiro_cli_gets_no_tools_and_no_secrets(tmp_path, monkeypatch):
    program = tmp_path / "kiro-cli"
    program.write_text('#!/bin/sh\necho "$@"; cat .kiro/agents/evaluator.json; env; cat\n')
    program.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "do-not-leak")
    seen = connect({"provider": "kiro-cli", "model": "auto"})("rules", "repo")
    assert "--trust-tools= " in seen and '"tools": []' in seen and "--model" not in seen
    assert "rules" in seen and "repo" in seen and "do-not-leak" not in seen
    program.write_text("#!/bin/sh\necho no credits >&2; exit 1\n")
    with pytest.raises(RuntimeError, match="no credits"):
        connect({"provider": "kiro-cli", "model": "auto"})("rules", "repo")


def test_the_queue_of_a_computer(world):
    code = world.register("Team")
    team = next(iter(world.store.list("TEAM")))
    world.at("hacking_starts")
    world.submit("Team", code)
    assert main.queue(world.store) == [team]
    world.review(team, 4)
    assert main.queue(world.store) == []
    world.service.evaluate_team(ADMIN, {"team": team})
    assert main.queue(world.store) == [team]
