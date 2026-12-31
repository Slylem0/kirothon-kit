"""Commands of ./kirothon. Run ./kirothon --help to see them."""

import argparse
import json
import secrets
import shutil
import string
import subprocess
import sys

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


def invite(args):
    out = outputs()
    cognito = aws("cognito-idp", out["region"])
    email = args.email.lower()
    try:
        cognito.admin_create_user(
            UserPoolId=out["user_pool_id"], Username=email, DesiredDeliveryMediums=["EMAIL"],
            UserAttributes=[{"Name": "email", "Value": email}, {"Name": "email_verified", "Value": "true"}],
        )
        print(f"{email} will get an email with a temporary password for {out['url']}/staff")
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
    letters = string.ascii_letters + string.digits
    new = "".join(secrets.choice(letters) for _ in range(16)) + "aA7"
    aws("cognito-idp", out["region"]).admin_set_user_password(
        UserPoolId=out["user_pool_id"], Username=args.email.lower(), Password=new, Permanent=False
    )
    print(f"Temporary password: {new}\nThe person chooses a new one at {out['url']}/staff")


def review(args):
    """Tries the evaluator on one repo from this computer. Nothing is saved."""
    need("git")
    from kirothon.github import RepoError, clean_url, latest_commit
    from kirothon.store import MemoryStore

    from evaluator import repository
    from evaluator.main import bedrock, evaluate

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
    import os

    os.environ.setdefault("AWS_DEFAULT_REGION", event.data["deploy"]["region"])
    if not evaluate(event, store, "test", bedrock(event.data["evaluator"]["model"])):
        sys.exit(1)
    print(json.dumps(store.get("REPORT", "test"), indent=2, ensure_ascii=False))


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
    command = add("deploy", deploy, "create or update everything in your AWS account")
    command.add_argument("--yes", action="store_true", help="do not ask for confirmation (for CI)")
    command = add("invite", invite, "create a staff account, or change its roles")
    command.add_argument("email")
    command.add_argument("roles", nargs="+", choices=ROLES)
    add("password", password, "create a temporary password for a staff account").add_argument("email")
    add("destroy", destroy, "delete everything from your AWS account")

    args = parser.parse_args()
    try:
        args.function(args)
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
