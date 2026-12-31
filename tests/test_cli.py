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
