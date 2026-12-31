# Security

Report problems in private with **Report a vulnerability**, in the Security tab of this repo. Please do not open a public issue. Include how to reproduce it and what someone could do with it.

Only the latest version of `main` gets fixes. If you run an event, bring those changes into your copy and run `./kirothon deploy`.

Useful places to look: permissions by role (`backend/kirothon/service.py`), IAM policies (`infra/`), the download of team repos (`evaluator/repository.py`) and prompt injection (`evaluator/judge.py`, explained in [docs/evaluator.md](docs/evaluator.md)).
