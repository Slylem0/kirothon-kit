# Deploy

## Before you start

1. **An AWS account.** Sign in from the terminal with `aws login` or `aws configure` ([AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)). `aws sts get-caller-identity` shows the account you are using. Your user needs permission to create IAM roles.
2. **Terraform 1.9 or newer** and **Node.js 22.23.4 or newer**.
3. **Access to the model.** This is for Bedrock, the default. With another provider, see [AI reviewer](evaluator.md#choose-where-it-runs). Anthropic models on Bedrock ask for a short form about your use case the first time an account uses them. Open the model in the Bedrock console, in the region of your event, and send it days before the event. Some accounts cannot use the newest models even so. This shows what yours can do: the model works when `agreementAvailability` says `AVAILABLE`.

   ```bash
   aws bedrock get-foundation-model-availability --model-id anthropic.claude-sonnet-5-6
   ```

   If it does not, put another one in `evaluator.model`. We rehearsed with `global.anthropic.claude-sonnet-4-6`. `deploy` also asks the model a tiny question at the end and warns you if it cannot answer.
4. **A supported region**, in `deploy.region`. The AI reviewer runs only where CodeBuild has Lambda compute, and `./kirothon check` tells you if yours is not one of them.

Test the reviewer from your computer before you deploy. This makes one real, paid review:

```bash
./kirothon review https://github.com/owner/repo
```

## Deploy and update

```bash
./kirothon deploy
```

Terraform shows the plan and waits for you to type `yes`. The first time takes several minutes because of CloudFront. Run the same command after any change to `event.yaml`, the texts or the code. Teams and scores are kept.

Do not change `deploy.name` or `deploy.region` after the first deploy: Terraform would delete the event and create another one.

## Update to a new version

A deployed event does not update by itself. In your copy of the repo:

```bash
git pull --rebase --autostash
./kirothon check
./kirothon deploy
```

The first command brings the new code and puts your changes back on top. Read the [changelog](../CHANGELOG.md) before: it says if you need to change something. If you still see the old design, reload the page without the cache (Ctrl + Shift + R).

## Staff accounts

```bash
./kirothon invite ana@example.com admin
./kirothon invite luis@example.com jury
./kirothon invite sam@example.com jury staff
```

| Role | Can do |
| --- | --- |
| `admin` | Everything, including finalists, publishing and new team codes |
| `jury` | Read the finalists' reports and score them |
| `staff` | See teams, with the names and emails of members, and the AI ranking. Cannot change anything |

Each person gets an email with a button. It opens the panel with the email and the temporary password already filled in, and asks them to choose their own. The invitation lasts 7 days and works until they choose a password, so nobody should forward it.

Cognito's built-in sender allows about 50 emails a day. If the email does not arrive, run `./kirothon password EMAIL` and send that person the link it prints. Someone who forgets their password can change it from the sign-in page, with a code they get by email.

Running `invite` again replaces the roles. Someone who is already signed in keeps the old ones for up to 12 hours.

## Your own domain

You need a hosted zone in Route 53. Set both values and deploy:

```yaml
deploy:
  domain: hack.example.com
  hosted_zone_id: Z0123456789ABC
```

Terraform creates the certificate and the DNS records.

## Feedback emails

SES sends them. Verify a **domain** that you control:

```bash
aws sesv2 create-email-identity --region us-east-1 --email-identity example.com
```

The answer has three DKIM tokens. For each one, add a CNAME record to your DNS, from `TOKEN._domainkey.example.com` to `TOKEN.dkim.amazonses.com`. Verification usually takes minutes and can take up to 72 hours.

Do not verify only an address, such as the one from your university or a Gmail account. SES accepts it, but many of those domains tell inboxes to reject emails that did not leave from their own servers (DMARC). In our rehearsal the panel said "sent" and Gmail rejected the email. You can still use that address in `emails.reply_to`.

New SES accounts are in a sandbox: they can only write to verified addresses. [Request production access](https://docs.aws.amazon.com/ses/latest/dg/request-production-access.html) at least a week before the event. Then set `emails.enabled: true` and `emails.from`, deploy, and use **Send me a test** in the Manage tab. `deploy` warns you if the domain or the sandbox is not ready. "Sent" means that SES accepted the email, so wait until the test is in your inbox before you write to everyone.

## Share the state

Terraform remembers what it created in `infra/terraform.tfstate`. **If you lose that file, Terraform no longer knows what to update or delete**, so keep a copy. To work with other people, or to deploy from GitHub, keep it in S3 instead:

1. Create a private bucket with versioning.

   ```bash
   aws s3api create-bucket --bucket YOUR-STATE-BUCKET --region us-east-1
   aws s3api put-bucket-versioning --bucket YOUR-STATE-BUCKET --versioning-configuration Status=Enabled
   ```

   Outside `us-east-1`, add `--create-bucket-configuration LocationConstraint=YOUR-REGION` to the first command.

2. Create `infra/backend.tf` and commit it.

   ```hcl
   terraform {
     backend "s3" {
       bucket       = "YOUR-STATE-BUCKET"
       key          = "kirothon-kit.tfstate"
       region       = "us-east-1"
       use_lockfile = true
     }
   }
   ```

3. Run `terraform init -migrate-state` inside `infra/`.

## Deploy from GitHub

The **Deploy** workflow runs `./kirothon deploy --yes` when you start it by hand. It uses short-lived credentials, so no AWS key is stored in GitHub.

1. [Share the state](#share-the-state) first. Without it, the workflow stops.
2. [Create an IAM role that trusts GitHub](https://docs.github.com/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws), limited to your repo and its `production` environment.
3. In GitHub, create the `production` environment with required reviewers, and add the variables `AWS_ROLE_ARN` and `AWS_REGION`.

## Delete everything

Download the CSV from the Manage tab, then run `./kirothon destroy`. It deletes teams, scores and accounts for good. The state bucket and the SES identity were created by you, so you delete them yourself.

## Problems

| What you see | What to do |
| --- | --- |
| A review ends as **Failed** | Open the log group `/aws/codebuild/NAME-evaluator` in CloudWatch. `AccessDeniedException` means that your account cannot use the model: send the form or choose another one ([Access to the model](#before-you-start)). Then press **Review again** in the panel. `ThrottlingException` means the account's Bedrock quota is low |
| Reviews stay in **Queued** | New accounts can run few CodeBuild builds at once, and the rest wait. If the log group has no recent entries, press **Review pending projects** |
| Teams stay in **Queued** and `runs_on` is `computer` | Run `./kirothon evaluate --watch` on your computer |
| The website shows old content | Reload without cache. `deploy` already clears CloudFront |
| Feedback emails fail | The SES account is still in the sandbox, or `emails.from` is not verified in that region |
| Feedback emails say sent and do not arrive | Look in spam, and in the **Bounce** metric of SES in CloudWatch. The usual cause is a verified address without its domain ([Feedback emails](#feedback-emails)) |
