"""Loads event.yaml and explains, in plain words, what is wrong with it."""

import datetime
import json
import re
import zoneinfo
from pathlib import Path

import jsonschema
import yaml
from kirothon.config import Event

ROOT = Path(__file__).resolve().parents[1]
PHASES = ["registration_opens", "registration_closes", "hacking_starts", "submissions_close", "finals"]


class _Loader(yaml.SafeLoader):
    """Safe loader that keeps dates as text, exactly as Terraform and the web read them."""


_Loader.yaml_implicit_resolvers = {
    key: [r for r in resolvers if r[0] != "tag:yaml.org,2002:timestamp"]
    for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def read(path=None):
    return yaml.load(Path(path or ROOT / "event.yaml").read_text(encoding="utf-8"), Loader=_Loader)  # noqa: S506 (a SafeLoader)


def load(path=None):
    return Event(read(path))


def _luminance(color):
    parts = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    red, green, blue = (p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(one, two):
    light, dark = sorted((_luminance(one), _luminance(two)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


# CodeBuild on Lambda, which runs the evaluator, exists only here:
# https://docs.aws.amazon.com/codebuild/latest/userguide/lambda.html#lambda.regions
EVALUATOR_REGIONS = {
    "us-east-1", "us-east-2", "us-west-2", "ap-south-1", "ap-southeast-1", "ap-southeast-2", "ap-northeast-1",
    "eu-central-1", "eu-west-1", "sa-east-1",
}


def _evaluator_problems(evaluator, region):
    provider, model, url = evaluator["provider"], evaluator["model"], evaluator["base_url"]
    if evaluator["runs_on"] == "aws":
        if region not in EVALUATOR_REGIONS:
            yield (f"deploy.region: the AI evaluator does not run in {region}. Use one of "
                   f"{', '.join(sorted(EVALUATOR_REGIONS))}, or set evaluator.runs_on to computer")
        if provider == "kiro-cli":
            yield "evaluator.provider: kiro-cli uses the account of a person, so it needs runs_on: computer"
        if url and not url.startswith("https://"):
            yield "evaluator.base_url: AWS can only reach a public https:// address. For a local model use runs_on: computer"
    if provider == "openai-compatible" and not url:
        yield "evaluator.base_url is empty. Example for Ollama: http://localhost:11434/v1"
    if provider == "bedrock" and "." not in model:
        yield f"evaluator.model: {model} is not a Bedrock name. Example: global.anthropic.claude-sonnet-5-6"
    if provider == "anthropic" and "anthropic." in model:
        yield f"evaluator.model: {model} is a Bedrock name. Here use {model.split('anthropic.')[-1]}"


def problems(data):
    """Returns (errors, warnings). Errors block a deploy."""
    schema = json.loads((ROOT / "event.schema.json").read_text(encoding="utf-8"))
    found = sorted(jsonschema.Draft202012Validator(schema).iter_errors(data), key=lambda e: str(e.json_path))
    if found:
        return [f"{e.json_path.removeprefix('$.')}: {e.message}" for e in found], []

    errors, warnings = [], []
    event = Event(data)
    info, deploy = data["event"], data["deploy"]

    weight = sum(c["weight"] for c in data["rubric"])
    if weight != 100:
        errors.append(f"rubric: weights add up to {weight}, and they must add up to 100")
    if len(event.weights) != len(data["rubric"]):
        errors.append("rubric: two criteria share the same id")
    if data["evaluator"]["enabled"] and not event.ai_criteria:
        errors.append('evaluator: no criterion uses "judged_by: both", so the AI has nothing to score')
    for criterion in data["rubric"]:
        for cap in criterion.get("caps", []):
            if criterion["judged_by"] == "jury":
                errors.append(f"rubric.{criterion['id']}: caps only work with judged_by: both")
            try:
                re.compile(cap.get("contains", ""))
            except re.error as error:
                errors.append(f"rubric.{criterion['id']}: the regular expression in contains is not valid ({error})")

    dates = []
    for name in PHASES:
        try:
            dates.append(event.date(name))
        except ValueError:
            errors.append(f"schedule.{name}: {data['schedule'][name]} is not a real date")
    if len(dates) == len(PHASES):
        for before, after, a, b in zip(PHASES, PHASES[1:], dates, dates[1:], strict=False):
            if a > b:
                errors.append(f"schedule: {before} is later than {after}")
        if dates[3] < datetime.datetime.now(datetime.UTC):
            warnings.append("schedule.submissions_close is in the past, so no team can submit")
    try:
        zoneinfo.ZoneInfo(info["timezone"])
    except (zoneinfo.ZoneInfoNotFoundError, ValueError):
        errors.append(f"event.timezone: {info['timezone']} does not exist. Example: Europe/Madrid")

    if data["teams"]["min_members"] > data["teams"]["max_members"]:
        errors.append("teams: min_members is bigger than max_members")
    if info["default_language"] not in info["languages"]:
        errors.append("event.default_language must be one of event.languages")
    for language in info["languages"]:
        if not (ROOT / "locales" / f"{language}.json").exists():
            errors.append(f"event.languages: locales/{language}.json is missing. Copy locales/en.json and translate it")

    def texts(value, where):
        if isinstance(value, dict) and value and all(re.fullmatch("[a-z]{2}", k) for k in value):
            missing = [lang for lang in info["languages"] if lang not in value]
            if missing:
                warnings.append(f"{where}: no text for {', '.join(missing)}")
        elif isinstance(value, dict):
            for key, item in value.items():
                texts(item, f"{where}.{key}".strip("."))
        elif isinstance(value, list):
            for index, item in enumerate(value):
                texts(item, f"{where}[{index}]")

    texts({k: data[k] for k in ("event", "rubric", "prizes")}, "")

    if bool(deploy["domain"]) != bool(deploy["hosted_zone_id"]):
        errors.append("deploy: domain and hosted_zone_id go together. Fill in both or none")
    for key in ("logo", "mascot"):
        image = data["theme"][key]
        if image and not (ROOT / "web" / "public" / image).is_file():
            errors.append(f"theme.{key}: web/public/{image} does not exist")
    if contrast(data["theme"]["primary"], "#FFFFFF") < 4.5:
        errors.append("theme.primary is too light for white text on top. Choose a darker color")
    if contrast(data["theme"]["accent"], "#000000") < 4.5:
        errors.append("theme.accent is too dark for dark text on top. Choose a lighter color")
    if data["theme"]["mascot"] == "kiro.svg":
        warnings.append('theme.mascot is the Kiro ghost. Ask the Kiro team for permission, or set mascot: ""')
    if info["contact_email"].endswith("@example.com"):
        warnings.append("event.contact_email is still the example")
    if data["evaluator"]["enabled"]:
        errors += _evaluator_problems(data["evaluator"], data["deploy"]["region"])
    if data["emails"]["enabled"] and data["emails"]["from"].endswith("@example.com"):
        errors.append("emails.from is still the example")
    return errors, warnings
