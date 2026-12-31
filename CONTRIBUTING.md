# Contributing

Issues and pull requests are welcome in English or Spanish.

## Prepare your computer

```bash
./kirothon demo                                      # creates .venv and builds the website
.venv/bin/pip install -r requirements-dev.txt
cd web && npx playwright install chromium
```

## Before you open a pull request

```bash
.venv/bin/ruff check . && .venv/bin/pytest
cd web && npm run check && npm run build && npm test
cd ../infra && terraform fmt -check && terraform init -backend=false && terraform validate
```

No test uses AWS. The model is simulated and DynamoDB runs in memory.

## What fits

- **Yes:** translations, clearer texts, accessibility, bugs, lower cost, and options that several communities need.
- **Ask first in an issue:** new AWS services, new dependencies and new sections in `event.yaml`. Fewer pieces make Kirothon Kit easier to run.
- **No:** settings of one event inside the code. They belong in `event.yaml`.

A new text goes in every file of `locales/`, and a new setting goes in `event.yaml` and `event.schema.json`. `AGENTS.md` lists the other rules.
