import argparse

import pytest

from cli import __main__ as cli


@pytest.mark.parametrize("works", [True, False])
def test_deploy_warns_when_bedrock_does_not_allow_the_model(monkeypatch, capsys, works):
    def ask(system, user):
        if not works:
            raise RuntimeError("AccessDeniedException")
        return '{"ready": true}'

    monkeypatch.setattr(cli, "ai", lambda event: ask)
    cli.check_bedrock()  # never stops the deploy: the website works without the AI
    shown = capsys.readouterr()
    assert ("can use its model" in shown.out) is works
    assert ("AccessDeniedException" in shown.err) is not works


@pytest.mark.parametrize("identities, production, expected", [
    ({"example.com": "SUCCESS"}, True, "have a verified domain"),
    ({"hello@mail.example.com": "NOT_STARTED"}, True, "Only the address"),
    ({}, True, "has not verified"),
    ({"example.com": "SUCCESS"}, False, "sandbox"),
])
def test_deploy_warns_when_the_emails_would_not_arrive(monkeypatch, capsys, identities, production, expected):
    class NotFound(Exception):
        pass

    class Ses:
        exceptions = type("Exceptions", (), {"NotFoundException": NotFound})

        def get_email_identity(self, EmailIdentity):
            if EmailIdentity not in identities:
                raise NotFound
            return {"VerifiedForSendingStatus": True, "DkimAttributes": {"Status": identities[EmailIdentity]}}

        def get_account(self):
            return {"ProductionAccessEnabled": production}

    monkeypatch.setattr(cli, "aws", lambda service, region: Ses())
    cli.check_emails({"emails": {"from": "hello@mail.example.com"}, "deploy": {"region": "us-east-1"}})
    shown = capsys.readouterr()
    assert expected in shown.out + shown.err


def test_temporary_passwords_copy_whole_and_meet_the_policy():
    for _ in range(200):
        new = cli.temporary_password()
        # Letters and digits only: email apps cut what they offer to copy at the first symbol.
        assert len(new) == 16 and new.isascii() and new.isalnum()
        assert any(c.isupper() for c in new) and any(c.islower() for c in new) and any(c.isdigit() for c in new)


def test_invite_and_password_use_a_temporary_password_that_copies_whole(monkeypatch, capsys):
    calls = []

    class Cognito:
        class exceptions:
            UsernameExistsException = type("UsernameExistsException", (Exception,), {})

        def admin_list_groups_for_user(self, **kwargs):
            return {"Groups": []}

        def __getattr__(self, name):
            return lambda **kwargs: calls.append((name, kwargs))

    monkeypatch.setattr(cli, "outputs", lambda: {"region": "us-east-1", "user_pool_id": "p", "url": "https://example.com"})
    monkeypatch.setattr(cli, "aws", lambda *_: Cognito())
    cli.invite(argparse.Namespace(email="Judge@example.com", roles=["jury"]))
    created = dict(calls)["admin_create_user"]
    assert created["Username"] == "judge@example.com" and created["TemporaryPassword"].isalnum()

    cli.password(argparse.Namespace(email="judge+one@example.com"))
    new = dict(calls)["admin_set_user_password"]["Password"]
    assert f"https://example.com/staff/#invite={new}&email=judge%2Bone@example.com" in capsys.readouterr().out
