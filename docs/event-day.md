# Event day

## A week before

- Deploy, and create one account per person on staff.
- **Rehearse everything with a fake team**: register, submit a repo, wait for the report, score it as jury. To do it before registration opens, change the dates, deploy, and put them back afterwards.
- If the AI runs on your computer, leave it plugged in, with sleep turned off, and try `./kirothon evaluate --watch`.
- Check your Bedrock quota for the model. New accounts can have a low one, and an increase takes days.
- If you use feedback emails, press **Send me a test** and confirm that it reached your inbox.
- Delete the rehearsal data before you open: run `./kirothon destroy` and `./kirothon deploy`, then invite staff again. The address changes if you do not use your own domain.

## During the event

- A team that lost its code asks an admin, who opens the team and presses **New team code**. The old code stops working.
- Teams can submit as many times as they want until the deadline. The last commit of the default branch at the moment of submitting is the one that counts.
- Each team gets a limited number of automatic reviews (`evaluator.max_per_team`). So does the whole event (`evaluator.max_total`). Past either limit the submission is saved, the page tells the team, and the team leaves the AI ranking until an admin reviews it.
- To extend a deadline, change it in `event.yaml` and run `./kirothon deploy`.

## The final

1. When submissions close, press **Review pending projects** in the Manage tab, and refresh until no team is waiting.
2. Look at failed reviews and at teams with alerts. An alert is a reason to look, never a verdict.
3. If the AI was wrong about a team, use **Swap a finalist**. The change is saved with your name.
4. Each judge scores every finalist from 1 to 5. Judges can correct their scores. After publishing, a correction shows on the home page only if you publish again.
5. Check the final ranking and press **Publish results**. The home page shows them. Admins can hide them or publish again.
6. Send the feedback emails.

## Afterwards

Download the CSV and run `./kirothon destroy` when you no longer need the page.
