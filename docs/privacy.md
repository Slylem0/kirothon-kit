# Privacy

You run Kirothon Kit in your own account, so **you are responsible for the data**. Kirothon Kit sends nothing to its authors.

| Data | Where it is | Who sees it |
| --- | --- | --- |
| Names and emails of members | DynamoDB, in your region | Admins and staff. Jury members do not |
| Team code | DynamoDB, only as a hash | Nobody. An admin can create a new one |
| Repo, demo link and notes | DynamoDB, in your region | Staff. Published results show the finalists' repos |
| Staff emails | Cognito, in your region | Admins of the AWS account |
| Jury scores and comments | DynamoDB, in your region | Admins, and each judge their own |

The website has no cookies, analytics or third-party content.

## What the AI receives

Parts of the public repo and its commit messages. It does not receive members' names or emails from the registration, but a repo can contain personal data of its own.

It goes to the provider in `evaluator.provider`: AWS by default, or Anthropic, Kiro or the service in `base_url`. With a model on your own computer it goes nowhere else. Read your provider's terms, and tell teams which one you use.

The default model, `global.anthropic...`, lets Bedrock process the request in **any AWS region**. If your rules require a place, use a model with a regional prefix such as `eu.` in `evaluator.model`. [Bedrock's list](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-support.html) shows which ones exist.

## Your part

- The registration form asks for consent with a short text (`register.consent` in `locales/`). Adapt it to the law where you are, and link your own policy if you need one.
- If minors take part, check what consent your country requires.
- To delete one team, delete its items in the DynamoDB table. To delete everything, run `./kirothon destroy`. AWS can keep recovery backups of the table for up to 35 days.
- The CSV contains personal data. Do not put it in a public repo.
