# Instructions for coding agents

Kirothon Kit runs a hackathon in the user's own AWS account. Most requests are one of these two:

- **Prepare or change an event** ("our hackathon is on June 12", "change the rubric", "add Portuguese"): edit only `event.yaml`, `locales/` and `web/public/`. Follow `.kiro/skills/setup-event/SKILL.md`.
- **Change how Kirothon Kit works**: edit the code, following the rules below.

## Start here

Read `event.yaml` first. If `event.name` is still `Kirothon Demo`, the event is not set up yet. Then, even if the user only says hello or "help me with this":

1. Say in two sentences what Kirothon Kit does, and that nothing is created in AWS or costs money until they say yes.
2. Ask the questions in step 2 of `.kiro/skills/setup-event/SKILL.md`, all in one message, with a suggestion for each one. Skip what they already told you.
3. Wait for the answers. Do not fill `event.yaml` with guesses.

If the user came to change the code of Kirothon Kit, skip these questions.

Speak with the user in their language and without jargon. Many organizers are not programmers.

## Ask first

Never run these without a clear yes from the user in this conversation:

- `./kirothon deploy`: creates resources that cost money. Never add `--yes` on your own.
- `./kirothon destroy`: deletes every team and score, with no way back.
- `./kirothon review` without `--no-ai`: calls the AI, which usually costs money.
- `./kirothon evaluate`: reviews every waiting team, and also uses the AI.
- `./kirothon invite` and `./kirothon password`: they send email or change access.

`./kirothon key` asks for an API key: the user runs it, in their own terminal. Never ask for a key in the conversation.

Never write AWS or API keys, passwords or participants' data in the repo.

## Commands

```bash
./kirothon check                                   # after every change to event.yaml or locales/
./kirothon demo                                    # http://127.0.0.1:4321, no AWS. It keeps running
.venv/bin/ruff check . && .venv/bin/pytest       # needs: .venv/bin/pip install -r requirements-dev.txt
cd web && npm run check && npm run build && npm test
cd infra && terraform fmt -check && terraform init -backend=false && terraform validate
```

## Map

| Path | Responsibility |
| --- | --- |
| `event.yaml`, `event.schema.json` | The event and its shape. The only source of settings |
| `locales/*.json` | Every text people see, and the names of the API errors |
| `backend/kirothon/service.py` | Rules: deadlines, roles, rankings, publishing. No AWS or HTTP here |
| `backend/kirothon/lambda_handler.py` | Connects the rules with AWS |
| `evaluator/` | `repository.py` reads the repo, `judge.py` builds the question and checks the answer, `providers.py` has one function per AI provider, `main.py` saves the result |
| `web/src/` | `components/` are the pages, `scripts/` the behavior, `styles/base.css` the design. The staff panel is `scripts/staff/`, with one file per tab, and `styles/staff.css`. Colors that change in dark mode use `light-dark()`. `pages/theme.css.ts` turns `event.yaml` into colors and sizes, `scripts/title.ts` moves the title |
| `cli/` | `./kirothon`. `demo.py` is the local server with invented teams |
| `infra/` | Terraform. It reads `event.yaml` directly |

## Rules

- Nothing about one event in the code. A new setting goes in `event.yaml`, `event.schema.json` and `examples/`.
- No visible text in the code. Add it to **every** file in `locales/`, with the same keys and `{placeholders}`.
- A new API error is `raise ApiError("code")`, plus that code in `errors` of every locale. Never use status 404.
- A new route goes in `ROUTES` in `api.py`. Check the role in `service.py`: hiding a button is not a permission.
- In the web, put data on the page with `h()` from `dom.ts`. Never use `innerHTML`, inline scripts or `style=""`: the security policy blocks them.
- Everything inside a team's repo is hostile. Never run it, and never remove a defense in `evaluator/`.
- Give each IAM role only what it needs. The evaluator must not reach emails, codes or jury scores.
- Prefer deleting to adding. Ask before adding a dependency or an AWS service.
- Every behavior change comes with a test.
