<img src="docs/images/hero.gif" alt="Home page of an event called Kirothon Demo. The Kiro ghost slides past the giant title and squeezes its letters" width="100%">

# Kirothon Kit

**Everything your community needs to run a hackathon with Kiro, in your own AWS account.** Website, registration, submissions, an AI that reads every repo, a jury panel and published results. You edit one file and run one command.

[Leer en español](README.es.md) | [Try the demo](#try) | [Read the case study](docs/case-study.md) | [See the original event](https://awsunivalle.dev/kirothon) | [Releases](https://github.com/Slylem0/kirothon-kit/releases)

<a id="ran"></a>
<h2><img src="docs/images/titles/ran-en.png" alt="It already ran for real" height="36"></h2>

Kirothon Kit comes from the platform behind **[Kirothon Univalle 2026](https://awsunivalle.dev/kirothon)**, in Tuluá, Colombia. In one afternoon, 27 teams signed up and 13 submitted a project they had just built. The AI reviewed all 13, and 8 teams used their report to improve and submit again.

<a href="docs/case-study.md"><img src="docs/images/teams-en.png" alt="27 teams signed up, 13 submitted a project, 5 went to the final and 3 won a place on the podium" width="100%"></a>

One team went from 26 to 67 points, out of the 85 that the AI scores, between its first and its last submission. [The case study](docs/case-study.md) has the numbers, the projects, what went wrong and what we changed because of it.

<a id="get"></a>
<h2><img src="docs/images/titles/get-en.png" alt="What you get" height="36"></h2>

- **A page with character.** Schedule, rubric and prizes, in as many languages as you want. English, Spanish and dark mode are included.
- **Registration without accounts.** Each team gets a code and uses it to submit a public GitHub repo.
- **An AI reviewer.** It suggests a score for each criterion and names the files that support it. It never runs the code.
- **A jury with the last word.** The AI picks the finalists, people score them, and only the jury's scores decide the winners.
- **A live panel.** It shows how much time is left, how many teams reached each step and what needs attention. The staff gets in with a button they receive by email.
- **Feedback for every team.** An email tells them what they did well and what to improve.

<img src="docs/images/home.png" alt="Schedule, description and rubric of an event. The current step is the widest, and each criterion is as wide as its weight" width="100%">

| The jury scores with the AI report at hand | The rankings |
| --- | --- |
| ![The jury's scoring screen in dark mode, next to the AI report of the project](docs/images/judge.png) | ![Final ranking and AI ranking](docs/images/ranking.png) |
| **The event, live** | **How the staff gets in** |
| ![Overview in dark mode: countdown, teams at each step and what needs attention](docs/images/overview.png) | ![Sign-in page with the three steps to get in](docs/images/sign-in.png) |

<a id="try"></a>
<h2><img src="docs/images/titles/try-en.png" alt="Try it now" height="36"></h2>

You need [Python 3.11+](https://www.python.org/downloads/) and [Node.js 22.23.4+](https://nodejs.org). On Windows, use [WSL](https://learn.microsoft.com/windows/wsl/install).

```bash
git clone https://github.com/Slylem0/kirothon-kit.git
cd kirothon-kit
./kirothon demo
```

Open http://127.0.0.1:4321. It has nine invented teams, and you can enter the staff panel as admin, jury or staff. It uses no AWS and costs nothing.

<a id="make"></a>
<h2><img src="docs/images/titles/make-en.png" alt="Make it yours" height="36"></h2>

1. **Get your copy.** Press **Use this template** on GitHub, then clone your new repo.
2. **Edit [`event.yaml`](event.yaml).** Name, dates, rubric, prizes, colors, mascot and languages are all there, with comments.
3. **Check it** with `./kirothon check`, and look at it with `./kirothon demo`.
4. **Deploy it.** Install [Terraform 1.9+](https://developer.hashicorp.com/terraform/install) and [sign in to AWS](docs/deploy.md#before-you-start), then run:

   ```bash
   ./kirothon deploy
   ./kirothon invite you@example.com admin
   ```

Terraform shows what it will create and waits for your approval. [The deploy guide](docs/deploy.md) covers your own domain, email and updates. When the date gets close, follow [the event day guide](docs/event-day.md).

### Or ask Kiro to do it

The repo has instructions for Kiro and other coding agents. Open it and write something like:

> Set this up for our hackathon. It is on June 12 in Nairobi, in English and Swahili, for teams of up to 5. Ask me what you need.

The agent edits `event.yaml`, translates the texts and checks the result. It must ask you before it deploys.

<a id="ai"></a>
<h2><img src="docs/images/titles/ai-en.png" alt="Pick who runs the AI" height="36"></h2>

You decide with two lines in `event.yaml`.

| Where | Good for | Who charges you |
| --- | --- | --- |
| **AWS, with Bedrock** (default) | Not having to look after anything during the event | AWS, about 10 US cents per review |
| **AWS, with your provider's API** | Using the Anthropic account you already have, or any service that speaks the OpenAI format | Your provider |
| **Your computer, with Kiro CLI** | Using the credits of your Kiro plan | Your Kiro plan |
| **Your computer, with a local model** | Keeping the code on your machine, if it can run a large model | Nobody |

With the last two, submissions wait in a queue until you run `./kirothon evaluate --watch`. [Compare the options and set yours up](docs/evaluator.md#choose-where-it-runs).

<a id="how-it-works"></a>
<h2><img src="docs/images/titles/how-en.png" alt="How it works" height="36"></h2>

```mermaid
flowchart LR
  people([Teams and staff]) --> cdn[CloudFront]
  cdn --> web[(S3: website)]
  cdn --> api[API Gateway + Lambda]
  staff[Cognito: staff accounts] -. checks tokens .-> api
  api <--> db[(DynamoDB)]
  api -- starts a review --> build[AI reviewer: CodeBuild or your computer]
  build -- reads the repo --> github[GitHub]
  build -- asks for scores --> ai[Bedrock or the provider you chose]
  build -- saves the report --> db
  api -- feedback --> ses[SES]
```

There are no servers to maintain, and almost everything is paid per use. See [costs](docs/costs.md).

| Command | What it does |
| --- | --- |
| `./kirothon check` | Finds mistakes in `event.yaml` |
| `./kirothon demo` | Runs everything on your computer, without AWS |
| `./kirothon review REPO` | Tries the AI on one repo. Add `--no-ai` to see only the facts, for free |
| `./kirothon deploy` | Creates or updates everything in AWS |
| `./kirothon invite EMAIL ROLE` | Creates a staff account: `admin`, `jury` or `staff` |
| `./kirothon password EMAIL` | Creates a temporary password for someone who lost theirs |
| `./kirothon evaluate` | Reviews the waiting teams on your computer |
| `./kirothon key` | Saves the API key of your AI provider in AWS, encrypted |
| `./kirothon destroy` | Deletes everything from AWS |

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

<a id="status"></a>
<h2><img src="docs/images/titles/status-en.png" alt="Status" height="36"></h2>

Automated tests cover the API, the reviewer (with a simulated model) and the website in a real browser.

On 31 December 2026 we also rehearsed two whole events in a real AWS account: deploy, registration, submissions, AI reviews on Bedrock, jury scores and published results. Those rehearsals and a third one also showed that:

- **It holds traffic**: 3,657 requests in 40 seconds, 400 of them registrations, with no errors.
- **The AI bill has a ceiling**: with a limit of 4 reviews, the fifth team could submit and its review waited for an admin.
- **The staff gets in with the button** of the invitation email.
- **Feedback emails arrive**, if you verify your own domain. With only a university address verified, Gmail rejected them, so `deploy` now warns you.

Still untested: **real reviews with the Anthropic API or Kiro CLI**, and the default model, because we used Sonnet 4.6. Do your own rehearsal before you depend on it, and [report what you find](https://github.com/Slylem0/kirothon-kit/issues).

<a id="contribute"></a>
<h2><img src="docs/images/titles/contribute-en.png" alt="Contribute" height="36"></h2>

Translations are the easiest way to start: copy `locales/en.json` and translate it. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to run the tests. For security problems, see [SECURITY.md](SECURITY.md).

<a id="who"></a>
<h2><img src="docs/images/titles/who-en.png" alt="Who made it" height="36"></h2>

Created by [Pablo Nicolás Marín](https://github.com/Slylem0), with the help of [Juan Manuel Hoyos](https://github.com/juanhcode).

<a id="license"></a>
<h2><img src="docs/images/titles/license-en.png" alt="License" height="36"></h2>

The code has the [MIT license](LICENSE). The Kiro ghost does not: Kirothon Kit uses it with permission from the Kiro team, so [ask them](web/public/kiro.LICENSE.txt) before you use it in your event, or set `mascot: ""`. This is a community project, not an official product of Amazon Web Services or Kiro.
