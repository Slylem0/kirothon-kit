---
name: setup-event
description: Prepare or change a hackathon in Kirothon Kit. Use when the user wants to set up their event, opens the repo without knowing where to start, or change its name, dates, rubric, prizes, colors, languages, emails or AWS settings.
---

# Set up an event

The user may not be a programmer. Do the work yourself, and explain results in plain words.

1. **Read `event.yaml`.** Its comments explain every value. If the user already said something, do not ask for it again.
2. **Ask for what is missing, in one message.** Offer a suggestion for each point so they can answer "yes to all":
   - name, community, contact email and place
   - date, time zone, and when registration and submissions close
   - languages, and which one is the main one
   - team size
   - what they want to reward (this becomes the rubric) and the prizes
   - whether the AI makes the first cut, and how many finalists there are
   - where the AI runs: on AWS (recommended), on their computer, or with an API key they already have. The table in `docs/evaluator.md` compares them
   - whether they already have an AWS account, and the most they want to spend. They can try everything on their computer without one
   - colors and mascot. The Kiro ghost needs permission from the Kiro team: without it, use `mascot: ""` or their own image
3. **Edit `event.yaml`.** Keep the comments.
   - Write each date with the UTC offset of that place **on that date**. Daylight saving time can change it.
   - Weights add up to 100. Three to six criteria are enough.
   - Each `guide` says what a good project does, in terms that can be verified in a repo. What a repo cannot show is `judged_by: jury`.
   - Do not invent prizes, sponsors or places. Leave what the user has not decided and list it at the end.
   - `deploy.name` is unique for each event. Never change it, or the region, after the first deploy.
4. **For a new language**, copy `locales/en.json`, translate every value, and keep keys and `{placeholders}`. Ask a native speaker to read it.
5. **Run `./kirothon check`** and fix what it says.
6. **Show it.** Run `./kirothon demo` in the background and give the user http://127.0.0.1:4321. Stop it when they finish.
7. **Before deploying**, follow "Before you start" in `docs/deploy.md`. Tell the user which AWS account will be used and the estimate from `docs/costs.md`. Then **wait for a clear yes**.

Finish with what you changed, what is still undecided, and the next step.
