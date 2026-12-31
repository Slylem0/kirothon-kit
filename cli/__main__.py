"""Commands of ./kirothon. Run ./kirothon --help to see them."""

import argparse
import json
import secrets
import shutil
import subprocess
import sys
import urllib.parse

from . import event_file
from .event_file import ROOT

INFRA, WEB = ROOT / "infra", ROOT / "web"
ROLES = ("admin", "jury", "staff")


def fail(message):
    print(message, file=sys.stderr)
    sys.exit(1)


def run(*command, cwd=ROOT):
    try:
        subprocess.run(command, cwd=cwd, check=True)
    except subprocess.CalledProcessError as error:
        fail(f"\nThis step failed: {' '.join(command)}")
        raise error


def need(*tools):
    missing = [t for t in tools if not shutil.which(t)]
    if missing:
        fail(f"Install first: {', '.join(missing)}. The links are in the README.")


def check(args=None):
    try:
        errors, warnings = event_file.problems(event_file.read(getattr(args, "file", None)))
    except (OSError, ValueError) as error:
        fail(f"event.yaml could not be read: {error}")
    except Exception as error:  # YAML syntax errors explain the line by themselves
        fail(f"event.yaml has a syntax error:\n{error}")
    for text in warnings:
        print(f"warning  {text}")
    for text in errors:
        print(f"error    {text}")
    if errors:
        sys.exit(1)
    print("event.yaml is ready")


def build_web():
    need("npm")
    if not (WEB / "node_modules").exists():
        run("npm", "ci", "--no-audit", "--no-fund", cwd=WEB)
    run("npm", "run", "build", cwd=WEB)


def demo(args):
    check()
    if not args.skip_build:
        build_web()
    from .demo import serve

    serve(args.port)


def outputs():
    need("terraform")
    result = subprocess.run(["terraform", "output", "-json"], cwd=INFRA, capture_output=True, text=True)
    values = {k: v["value"] for k, v in json.loads(result.stdout or "{}").items()}
    if not values:
        fail("There is nothing deployed yet. Run: ./kirothon deploy")
    return values


def aws(service, region):
    import boto3

    return boto3.client(service, region_name=region)


def deploy(args):
    check()
    need("terraform", "npm")
    from botocore.exceptions import BotoCoreError, ClientError

    region = event_file.read()["deploy"]["region"]
    try:
        account = aws("sts", region).get_caller_identity()["Account"]
    except (BotoCoreError, ClientError) as error:
        fail(f"AWS did not accept your credentials: {error}\nRun: aws login  (or aws configure)")
    print(f"AWS account {account}, region {region}")
    build_web()
    run("terraform", "init", "-input=false", cwd=INFRA)
    run("terraform", "apply", *(["-auto-approve"] if args.yes else []), cwd=INFRA)
    out = outputs()
    upload(out)
    print(f"\nYour event is live: {out['url']}")
    print("Create the first admin:  ./kirothon invite you@example.com admin")
    event = event_file.read()
    settings = event["evaluator"]
    if settings["enabled"] and settings["runs_on"] == "aws" and settings["provider"] == "bedrock":
        check_bedrock()
    if event["emails"]["enabled"]:
        check_emails(event)
    if name := key_name(event):
        ssm = aws("ssm", region)
        if not ssm.describe_parameters(ParameterFilters=[{"Key": "Name", "Values": [name]}])["Parameters"]:
            print("The AI evaluator still needs its key:  ./kirothon key")
    elif settings["enabled"] and settings["runs_on"] == "computer":
        print("During the event, leave this running on your computer:  ./kirothon evaluate --watch")


def check_bedrock():
    """The website works without the AI, so this only warns. Otherwise the first team would find out."""
    event = event_file.load()
    try:
        say_ready(ai(event))
        print("The AI reviewer can use its model")
    except Exception as error:
        print(f"\nwarning  The AI reviewer cannot use its model yet, and every review will fail:\n{error}", file=sys.stderr)
        print('Get access or choose another model: docs/deploy.md, "Access to the model"', file=sys.stderr)


def check_emails(event):
    """SES accepts emails that the inbox rejects later, and the panel would still say "sent". So this looks before."""
    from botocore.exceptions import BotoCoreError, ClientError

    sender = event["emails"]["from"]
    labels = sender.split("@")[-1].split(".")
    domains = [".".join(labels[n:]) for n in range(len(labels) - 1)]  # a domain also covers its subdomains
    ses = aws("sesv2", event["deploy"]["region"])
    problems, verified, signed = [], False, False
    try:
        for identity in [sender, *domains]:
            try:
                found = ses.get_email_identity(EmailIdentity=identity)
            except ses.exceptions.NotFoundException:
                continue
            verified = verified or found["VerifiedForSendingStatus"]
            signed = signed or found["VerifiedForSendingStatus"] and found.get("DkimAttributes", {}).get("Status") == "SUCCESS"
        if not verified:
            problems.append(f"SES has not verified {sender} or its domain, so no email will leave")
        elif not signed:
            problems.append(f"Only the address {sender} is verified, not its domain. Gmail and others can reject these emails")
        if not ses.get_account()["ProductionAccessEnabled"]:
            problems.append("SES is in the sandbox, so it only writes to verified addresses")
    except (BotoCoreError, ClientError) as error:
        problems.append(f"SES could not be checked: {error}")
    for problem in problems:
        print(f"\nwarning  {problem}", file=sys.stderr)
    print('What to do: docs/deploy.md, "Feedback emails"' if problems else "The feedback emails have a verified domain",
          file=sys.stderr if problems else sys.stdout)


def say_ready(ask):
    """The cheapest question that proves that the provider, the key and the model work."""
    return ask('Answer only with this JSON: {"ready": true}', "Are you ready?")


def key_name(event):
    """Where AWS keeps the key of the AI provider, encrypted. None when no key is needed."""
    evaluator = event["evaluator"]
    if evaluator["enabled"] and evaluator["runs_on"] == "aws" and evaluator["provider"] != "bedrock":
        return f"/{event['deploy']['name']}/evaluator-key"
    return None


def key(args):
    """Asks for the key without showing it and saves it encrypted in AWS."""
    import getpass

    check()
    event = event_file.read()
    name = key_name(event)
    if not name:
        fail("With this event.yaml AWS needs no key. On a computer, use an environment variable: docs/evaluator.md")
    value = getpass.getpass(f"API key for {event['evaluator']['provider']} (it is not shown): ").strip()
    if not value:
        fail("Nothing was saved")
    aws("ssm", event["deploy"]["region"]).put_parameter(Name=name, Value=value, Type="SecureString", Overwrite=True)
    print(f"Saved, encrypted, in {name}. ./kirothon destroy also deletes it.")


def upload(out):
    """Copies the web to S3. Hashed files first, so no page ever points to a missing file."""
    import mimetypes
    import time

    s3, bucket, dist = aws("s3", out["region"]), out["bucket"], WEB / "dist"
    files = sorted((p for p in dist.rglob("*") if p.is_file()), key=lambda p: (p.suffix == ".html", str(p)))
    keys = {"config.json"}  # this one belongs to Terraform
    for path in files:
        key = path.relative_to(dist).as_posix()
        keys.add(key)
        forever = key.startswith("_astro/")
        s3.upload_file(str(path), bucket, key, ExtraArgs={
            "ContentType": mimetypes.guess_type(key)[0] or "application/octet-stream",
            "CacheControl": "public,max-age=31536000,immutable" if forever else "no-cache",
        })
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket):
        for item in page.get("Contents", []):
            if item["Key"] not in keys:
                s3.delete_object(Bucket=bucket, Key=item["Key"])
    aws("cloudfront", out["region"]).create_invalidation(
        DistributionId=out["distribution_id"],
        InvalidationBatch={"Paths": {"Quantity": 1, "Items": ["/*"]}, "CallerReference": str(time.time())},
    )


def destroy(args):
    need("terraform")
    print("This deletes the website, the teams, the scores and the staff accounts. There is no way back.")
    print("Export the CSV from the staff panel first if you want to keep the data.\n")
    run("terraform", "destroy", cwd=INFRA)
    deploy = event_file.read()["deploy"]
    aws("ssm", deploy["region"]).delete_parameters(Names=[f"/{deploy['name']}/evaluator-key"])


def temporary_password():
    """No symbols: email apps offer to copy it, and they stop at the first symbol. No lookalikes either (0 and O, 1 and l)."""
    kinds = ("ABCDEFGHJKLMNPQRSTUVWXYZ", "abcdefghijkmnpqrstuvwxyz", "23456789")
    letters = [secrets.choice(kind) for kind in kinds] + [secrets.choice("".join(kinds)) for _ in range(13)]
    secrets.SystemRandom().shuffle(letters)
    return "".join(letters)


def invite(args):
    out = outputs()
    cognito = aws("cognito-idp", out["region"])
    email = args.email.lower()
    try:
        cognito.admin_create_user(
            UserPoolId=out["user_pool_id"], Username=email, DesiredDeliveryMediums=["EMAIL"],
            TemporaryPassword=temporary_password(),
            UserAttributes=[{"Name": "email", "Value": email}, {"Name": "email_verified", "Value": "true"}],
        )
        print(f"{email} will get an email with a button to enter {out['url']}/staff/")
    except cognito.exceptions.UsernameExistsException:
        print(f"{email} already had an account")
    current = cognito.admin_list_groups_for_user(UserPoolId=out["user_pool_id"], Username=email)["Groups"]
    for group in {g["GroupName"] for g in current} - set(args.roles):
        cognito.admin_remove_user_from_group(UserPoolId=out["user_pool_id"], Username=email, GroupName=group)
    for role in args.roles:
        cognito.admin_add_user_to_group(UserPoolId=out["user_pool_id"], Username=email, GroupName=role)
    print(f"Roles: {', '.join(args.roles)}")


def password(args):
    out = outputs()
    new, email = temporary_password(), args.email.lower()
    aws("cognito-idp", out["region"]).admin_set_user_password(
        UserPoolId=out["user_pool_id"], Username=email, Password=new, Permanent=False
    )
    link = f"{out['url']}/staff/#invite={new}&email={urllib.parse.quote(email, safe='@')}"
    print(f"Send this link only to {email}. It opens the page to choose a password, works once and lasts 7 days:\n{link}")
    print(f"Without the link: {out['url']}/staff/ and this temporary password: {new}")


def review(args):
    """Tries the evaluator on one repo from this computer. Nothing is saved."""
    need("git")
    from kirothon.github import RepoError, clean_url, latest_commit
    from kirothon.store import MemoryStore

    from evaluator import repository
    from evaluator.main import evaluate

    check()
    event, url = event_file.load(), clean_url(args.repo)
    if not url:
        fail("Use a link like https://github.com/owner/repo")
    try:
        commit = latest_commit(url)
    except RepoError:
        fail("That repo could not be read. Check that it is public and has at least one commit.")
    if args.no_ai:
        seen = repository.inspect(url, commit, event.date("hacking_starts"), event.rubric)
        shown = {k: seen[k] for k in ("facts", "alerts", "caps", "findings")}
        shown["files_for_the_model"] = list(seen["context"]["samples"])
        print(json.dumps(shown, indent=2, ensure_ascii=False))
        return
    store = MemoryStore()
    store.put("SUBMISSION", "test", {"repo": url, "commit": commit})
    if not evaluate(event, store, "test", ai(event)):
        sys.exit(1)
    print(json.dumps(store.get("REPORT", "test"), indent=2, ensure_ascii=False))


def ai(event):
    """Connects this computer to the provider chosen in event.yaml."""
    import os

    from evaluator.providers import connect

    evaluator = event.data["evaluator"]
    provider = evaluator["provider"]
    os.environ["AWS_DEFAULT_REGION"] = event.data["deploy"]["region"]
    if provider == "kiro-cli":
        need("kiro-cli")
    print(f"AI: {evaluator['model']} with {provider}", file=sys.stderr)
    try:
        return connect(evaluator)
    except Exception as error:
        ai_failed(provider, error)


def ai_failed(provider, error):
    from evaluator.providers import KEYS

    hint = f"\nIts key goes in the environment variable {KEYS[provider]}" if provider in KEYS else ""
    fail(f"{provider} did not answer: {error}{hint}")


def evaluate(args):
    """Reviews the queue of the deployed event from this computer."""
    need("git")
    import time

    from botocore.exceptions import BotoCoreError, ClientError
    from kirothon.store import DynamoStore

    from evaluator.main import evaluate as review_team
    from evaluator.main import queue

    check()
    event = event_file.load()
    settings = event.data["evaluator"]
    if not settings["enabled"] or settings["runs_on"] != "computer":
        fail("Set evaluator.enabled: true and evaluator.runs_on: computer in event.yaml, and run ./kirothon deploy")
    ask = ai(event)
    store = DynamoStore(outputs()["table"])
    try:  # a wrong key must stop here, not mark every team as failed
        say_ready(ask)
    except Exception as error:
        ai_failed(settings["provider"], error)
    if args.watch:
        print("Waiting for submissions. Leave this open and the computer awake. Ctrl+C stops it; nothing is lost.")
    while True:
        try:
            teams = queue(store)
            for team in teams:
                print(f"Reviewing {team}...", flush=True)
                print(f"{team}: {'done' if review_team(event, store, team, ask) else 'failed'}", flush=True)
        except (BotoCoreError, ClientError) as error:
            if not args.watch:
                fail(f"AWS did not answer: {error}")
            teams = []
            print(f"AWS did not answer, trying again: {error}", flush=True)
        if not args.watch:
            return print("The queue is empty")
        if not teams:
            time.sleep(15)


def main():
    parser = argparse.ArgumentParser(prog="./kirothon", description="Run a hackathon in your own AWS account.")
    commands = parser.add_subparsers(required=True, metavar="command")

    def add(name, function, text):
        command = commands.add_parser(name, help=text, description=text)
        command.set_defaults(function=function)
        return command

    add("check", check, "check event.yaml").add_argument("file", nargs="?", help="another file to check")
    command = add("demo", demo, "try everything on this computer, without AWS")
    command.add_argument("--port", type=int, default=4321)
    command.add_argument("--skip-build", action="store_true", help="use the web that is already built")
    command = add("review", review, "try the AI evaluator on one repo")
    command.add_argument("repo")
    command.add_argument("--no-ai", action="store_true", help="only the checks without AI; free")
    command = add("evaluate", evaluate, "review the submissions from this computer (runs_on: computer)")
    command.add_argument("--watch", action="store_true", help="keep waiting for new submissions")
    command = add("deploy", deploy, "create or update everything in your AWS account")
    command.add_argument("--yes", action="store_true", help="do not ask for confirmation (for CI)")
    command = add("invite", invite, "create a staff account, or change its roles")
    command.add_argument("email")
    command.add_argument("roles", nargs="+", choices=ROLES)
    add("password", password, "create a temporary password for a staff account").add_argument("email")
    add("key", key, "save the API key of the AI provider in AWS, encrypted")
    add("destroy", destroy, "delete everything from your AWS account")

    args = parser.parse_args()
    try:
        args.function(args)
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
