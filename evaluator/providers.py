"""The places that can answer. Each function returns `ask(system, user) -> text`.

None of them gives tools to the model: all it can do is write text.
Keys come only from environment variables, never from event.yaml.
"""

import json
import os
import subprocess
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

MAX_TOKENS = 16000
KEYS = {"anthropic": "ANTHROPIC_API_KEY", "openai-compatible": "EVALUATOR_API_KEY"}


def bedrock(settings):
    import boto3
    from botocore.config import Config

    client = boto3.client("bedrock-runtime", config=Config(
        read_timeout=300, retries={"max_attempts": 6, "mode": "adaptive"}
    ))

    def ask(system, user):
        response = client.converse(
            modelId=settings["model"], system=[{"text": system}],
            messages=[{"role": "user", "content": [{"text": user}]}],
            inferenceConfig={"maxTokens": MAX_TOKENS},
        )
        usage = response["usage"]
        print(f"tokens: {usage['inputTokens']} in, {usage['outputTokens']} out")
        # Some models also return reasoning blocks. Only the text matters here.
        return "".join(part.get("text", "") for part in response["output"]["message"]["content"])

    return ask


def anthropic(settings):
    from anthropic import Anthropic

    client = Anthropic(max_retries=5)  # finds ANTHROPIC_API_KEY or the session of `ant auth login`

    def ask(system, user):
        with client.messages.stream(
            model=settings["model"], max_tokens=MAX_TOKENS, system=system,
            messages=[{"role": "user", "content": user}],
        ) as stream:
            message = stream.get_final_message()
        print(f"tokens: {message.usage.input_tokens} in, {message.usage.output_tokens} out")
        if message.stop_reason == "refusal":
            raise RuntimeError("the model declined to review this repo")
        return "".join(block.text for block in message.content if block.type == "text")

    return ask


def openai_compatible(settings):
    """Any server with POST /chat/completions: Ollama, LM Studio, vLLM and most providers."""
    url = settings["base_url"].rstrip("/") + "/chat/completions"
    headers = {"Content-Type": "application/json"}
    if key := os.environ.get(KEYS["openai-compatible"]):  # local servers do not need one
        headers["Authorization"] = f"Bearer {key}"

    body = {"model": settings["model"], "response_format": {"type": "json_object"}}

    def post(messages):
        data = json.dumps(body | {"messages": messages}).encode()
        request = urllib.request.Request(url, data, headers)  # noqa: S310 (checked in event_file.py)
        with urllib.request.urlopen(request, timeout=900) as response:  # noqa: S310
            return json.load(response)

    def ask(system, user):
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        try:
            answer = post(messages)
        except urllib.error.HTTPError as error:
            detail = error.read(500).decode(errors="replace")
            if "response_format" not in detail or not body.pop("response_format", None):
                raise RuntimeError(f"HTTP {error.code}: {detail}") from None
            return ask(system, user)  # this server has no JSON mode; the prompt already asks for JSON
        usage = answer.get("usage") or {}
        print(f"tokens: {usage.get('prompt_tokens', '?')} in, {usage.get('completion_tokens', '?')} out")
        return answer["choices"][0]["message"].get("content") or ""

    return ask


def kiro_cli(settings):
    """Kiro CLI with the account of this computer, in an empty folder and without tools."""
    allowed = ("PATH", "HOME", "LANG", "LC_ALL", "KIRO_API_KEY", "XDG_CONFIG_HOME", "XDG_DATA_HOME",
               "XDG_STATE_HOME", "XDG_CACHE_HOME", "XDG_RUNTIME_DIR")
    env = {k: os.environ[k] for k in allowed if k in os.environ} | {"NO_COLOR": "1"}
    agent = {"name": "evaluator", "description": "Reviews text. It has no tools.",
             "tools": [], "allowedTools": [], "resources": [], "includeMcpJson": False}
    command = ["kiro-cli", "chat", "--no-interactive", "--trust-tools=", "--agent", "evaluator", "--wrap", "never"]
    if settings["model"] != "auto":
        command += ["--model", settings["model"]]

    def ask(system, user):
        with tempfile.TemporaryDirectory() as folder:
            agents = Path(folder, ".kiro", "agents")
            agents.mkdir(parents=True)
            (agents / "evaluator.json").write_text(json.dumps(agent))
            done = subprocess.run(command, input=f"{system}\n\n{user}", cwd=folder, env=env, timeout=600,
                                  capture_output=True, text=True, encoding="utf-8", errors="replace")
        if done.returncode:
            raise RuntimeError(f"kiro-cli: {done.stderr.strip()[-500:]}")
        return done.stdout

    return ask


PROVIDERS = {"bedrock": bedrock, "anthropic": anthropic, "openai-compatible": openai_compatible, "kiro-cli": kiro_cli}


def connect(settings):
    """`settings` is the evaluator section of event.yaml."""
    return PROVIDERS[settings["provider"]](settings)
