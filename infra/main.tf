# Everything comes from ../event.yaml. You should not need to edit these files
# to run an event, only to change how Kirothon Kit works.

data "aws_caller_identity" "current" {}

locals {
  event   = yamldecode(file("${path.module}/../event.yaml"))
  name    = local.event.deploy.name
  region  = local.event.deploy.region
  account = data.aws_caller_identity.current.account_id
  domain  = local.event.deploy.domain
  zone    = coalesce(local.event.deploy.hosted_zone_id, "none") # only used with a domain
  url     = local.domain != "" ? "https://${local.domain}" : "https://${aws_cloudfront_distribution.web.domain_name}"

  root = "${path.module}/.."
  code = concat(
    [for f in fileset(local.root, "backend/kirothon/*.py") : { from = f, to = trimprefix(f, "backend/") }],
    [for f in fileset(local.root, "locales/*.json") : { from = f, to = f }],
  )
  evaluator_code = [for f in fileset(local.root, "evaluator/*.py") : { from = f, to = f }]
}

# One item per team, submission, report, score... See backend/kirothon/store.py
resource "aws_dynamodb_table" "data" {
  name         = local.name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "pk"
  range_key    = "sk"

  attribute {
    name = "pk"
    type = "S"
  }
  attribute {
    name = "sk"
    type = "S"
  }
  point_in_time_recovery {
    enabled = true
  }
}

resource "aws_budgets_budget" "event" {
  count        = local.event.deploy.monthly_budget_usd > 0 ? 1 : 0
  name         = local.name
  budget_type  = "COST"
  time_unit    = "MONTHLY"
  limit_amount = tostring(local.event.deploy.monthly_budget_usd)
  limit_unit   = "USD"

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [local.event.event.contact_email]
  }
}
