# Costs

**These are estimates, not bills.** The number of tokens comes from a real rehearsal. Prices are for `us-east-1` in December 2026. Check the [AWS calculator](https://calculator.aws).

## AI reviewer

This is for the default: Bedrock, on AWS. Each review asks the model twice. In our rehearsal with small repos, each question used 2,200 to 8,300 tokens in and 1,400 to 2,100 out. Larger repos use more, so this counts 10,000 in and 3,000 out, with the default model at $2 in and $10 out per million tokens:

> 2 × (10,000 × $2 + 3,000 × $10) ÷ 1,000,000 = **$0.10 per review**

| Event | Reviews | Estimate |
| --- | --- | --- |
| 10 teams, 2 reviews each | 20 | $2 |
| 50 teams, 2 reviews each | 100 | $10 |
| 200 teams, 3 reviews each | 600 | $60 |

**The ceiling is `evaluator.max_total`.** Registration is open to anyone and does not verify emails, so a person could sign up fake teams to use up reviews. When the event reaches this number, no more reviews start by themselves: with the default of 300, about $30. Submissions are still saved, and an admin can review them from the Manage tab.

To spend less, in `event.yaml`:

- `evaluator.runs: 1` costs half, and you lose the comparison that detects unstable scores.
- `evaluator.max_per_team` and `evaluator.max_total` limit automatic reviews.
- `evaluator.model` accepts a cheaper model.
- `evaluator.runs_on: computer` with Ollama or Kiro CLI adds nothing to your AWS bill for AI. Kiro uses the credits of your plan. [Compare the options](evaluator.md#choose-where-it-runs).
- `evaluator.enabled: false` turns the AI off. The jury then scores every team.

## Everything else

DynamoDB, Lambda, API Gateway, S3 and CloudFront are paid per use, and one community event uses very little of each. We expect a few dollars at most. CodeBuild charges for the minutes of each review. Between events, what is left is mostly storage.

A domain and its Route 53 zone are extra.

## Budget alert

`deploy.monthly_budget_usd` makes AWS write to `event.contact_email` when the **whole account** reaches 80 % of that amount in a month. It is a warning: it does not stop anything, and AWS updates the data a few times a day.
