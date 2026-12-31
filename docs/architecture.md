# Architecture

One event, one AWS account, one `event.yaml`. The drawing is in the [README](../README.md#how-it-works).

## Decisions

| Decision | Why |
| --- | --- |
| Each community uses its own account | Nobody else holds its data or pays its bill, and there is no central service to maintain |
| Serverless | An event has a few busy hours and months of silence |
| Terraform | It shows the changes before making them, and many teams already know it |
| Plain Python in one Lambda function | Its only dependency is `boto3`, which Lambda already includes. There is no package to build |
| One DynamoDB table | The data of an event is small, and one query per kind of item is enough |
| Astro and plain TypeScript | The pages are static files. Only the forms and the panel need code |
| The AI provider is a setting | Some communities have AWS credits, others a Kiro plan or a good computer. All of them share the same checks, and only one function per provider changes (`evaluator/providers.py`) |
| CodeBuild for reviews | It has Git, up to 15 minutes and isolated permissions, and it costs nothing when idle |
| Teams have a code, not an account | Fewer steps for them, and fewer accounts to look after |

## Data

Every item has a kind (`pk`) and an id (`sk`). `backend/kirothon/store.py` reads and writes them, and `MemoryStore` is the version used by the demo and the tests.

The rules (deadlines, permissions, rankings) are in `backend/kirothon/service.py`, which knows nothing about AWS or HTTP. That is why the same code runs in Lambda, in the demo and in the tests.

## API

| Route | Who |
| --- | --- |
| `POST /api/register`, `POST /api/submit`, `GET /api/results` | Everyone |
| `GET /api/staff/dashboard`, `GET /api/staff/report?team=` | Staff, according to their role |
| `POST /api/staff/score` | Admin and jury |
| `POST /api/staff/evaluate`, `swap`, `publish`, `code`, `feedback` | Admin |

API Gateway rejects `/api/staff/*` without a valid Cognito token, and `service.py` checks the role. Errors look like `{"error": "code"}`, and the website translates the code with `errors` in `locales/`. The API never answers 404, because CloudFront turns that status into the web page for wrong addresses.
