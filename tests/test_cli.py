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
