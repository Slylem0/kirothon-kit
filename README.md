# Kirothon Kit

Run a hackathon in your own AWS account: a website, team registration, project submissions, an AI reviewer, a jury panel and published results. You edit one file and run one command.

[Leer en español](README.es.md)

![Home page of an event. Five steps show the schedule, and a spotlight marks the next moment](docs/images/home.png)

*Kirothon Kit* is Spanish for the platform you stand on to show your work.

## What you get

- **Event website** with schedule, rubric and prizes, in as many languages as you want. English and Spanish are included.
- **Registration without accounts.** Each team gets a code and uses it to submit a public GitHub repo.
- **AI reviewer** on Amazon Bedrock. It reads every repo and suggests a score for each criterion, with the files that support it. It never runs the code.
- **Jury panel.** The AI ranking picks the finalists, people score them, and the jury's scores decide the winners. An admin can swap a finalist.
- **Feedback emails** that tell each team what they did well and what to improve.

| AI report and jury scores | Rankings |
| --- | --- |
| ![Report of one team with scores and reasons](docs/images/judge.png) | ![Final and AI rankings](docs/images/ranking.png) |

## Try it on your computer

You need [Python 3.11+](https://www.python.org/downloads/) and [Node.js 22.23.4+](https://nodejs.org). On Windows, use [WSL](https://learn.microsoft.com/windows/wsl/install).

```bash
git clone https://github.com/Slylem0/kirothon-kit.git
cd kirothon-kit
./kirothon demo
```

Open http://127.0.0.1:4321. It has nine invented teams, and you can enter the staff panel as admin, jury or staff. It uses no AWS and costs nothing.

## Run your event

1. **Get your copy.** Press **Use this template** on GitHub, then clone your new repo.
2. **Edit [`event.yaml`](event.yaml).** Name, dates, rubric, prizes, colors and languages are all there, with comments. Editors with YAML support also show help and mistakes as you type.
3. **Check it** with `./kirothon check`, and look at it with `./kirothon demo`.
4. **Deploy it.** Install [Terraform 1.9+](https://developer.hashicorp.com/terraform/install) and [sign in to AWS](docs/deploy.md#before-you-start), then run:

   ```bash
   ./kirothon deploy
   ./kirothon invite you@example.com admin
   ```

Terraform shows what it will create and waits for your approval. [The deploy guide](docs/deploy.md) covers your own domain, email and updates. When the date gets close, follow [the event day guide](docs/event-day.md).

### Let an agent do it

The repo has instructions for Kiro, Claude Code, Codex and other coding agents. Open it and write something like:

> Set this up for our hackathon. It is on June 12 in Nairobi, in English and Swahili, for teams of up to 5. Ask me what you need.

The agent edits `event.yaml`, translates the texts and checks the result. It must ask you before it deploys.

## Commands

| Command | What it does |
| --- | --- |
| `./kirothon check` | Finds mistakes in `event.yaml` |
| `./kirothon demo` | Runs everything on your computer, without AWS |
| `./kirothon review REPO --no-ai` | Shows what the reviewer finds in a repo before asking the AI |
| `./kirothon review REPO` | Tries the full AI review on one repo. Bedrock charges for it |
| `./kirothon deploy` | Creates or updates everything in AWS |
| `./kirothon invite EMAIL ROLE` | Creates a staff account: `admin`, `jury` or `staff` |
| `./kirothon password EMAIL` | Creates a temporary password for someone who lost theirs |
| `./kirothon destroy` | Deletes everything from AWS |

## How it works

```mermaid
flowchart LR
  people([Teams and staff]) --> cdn[CloudFront]
  cdn --> web[(S3: website)]
  cdn --> api[API Gateway + Lambda]
  staff[Cognito: staff accounts] -. checks tokens .-> api
  api <--> db[(DynamoDB)]
  api -- starts a review --> build[CodeBuild]
  build -- reads the repo --> github[GitHub]
  build -- asks for scores --> ai[Bedrock]
  build -- saves the report --> db
  api -- feedback --> ses[SES]
```

There are no servers to maintain, and almost everything is paid per use. The AI reviewer is most of the cost: we estimate about 10 US cents per review with the default settings. See [costs](docs/costs.md).

| Folder | Contents |
| --- | --- |
| [`event.yaml`](event.yaml) | Your event. The website, the API, the reviewer and Terraform all read it |
| [`locales/`](locales) | Every text of the interface, one file per language |
| [`web/`](web) | Website and staff panel: Astro and TypeScript |
| [`backend/`](backend) | API: Python, with no framework |
| [`evaluator/`](evaluator) | AI reviewer |
| [`infra/`](infra) | Terraform |
| [`cli/`](cli) | The `./kirothon` command and the local demo |

More detail: [architecture](docs/architecture.md), [AI reviewer](docs/evaluator.md), [customize and translate](docs/customize.md), [privacy](docs/privacy.md).

## Status

Kirothon Kit is new. Automated tests cover the API, the reviewer (with a simulated model) and the website in a real browser, and the Terraform code passes validation. **It has not been deployed to a real AWS account yet.** Do a full rehearsal before you depend on it, and [report what you find](https://github.com/Slylem0/kirothon-kit/issues).

## Contribute

Translations are the easiest way to start: copy `locales/en.json` and translate it. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to run the tests. For security problems, see [SECURITY.md](SECURITY.md).

[MIT license](LICENSE). Kirothon Kit is an independent project. It is not affiliated with Amazon Web Services or Kiro.
