# One short CodeBuild build per evaluation. It clones the repo, asks the AI and stops.
# With runs_on: computer nothing in this file is created.
# The builder has no access to emails, team codes or scores of the jury.

locals {
  evaluator = local.event.evaluator.enabled && local.event.evaluator.runs_on == "aws" ? 1 : 0
  provider  = local.event.evaluator.provider
  model     = local.event.evaluator.model
  # `./kirothon key` saves the key of other providers here. Terraform never sees its value.
  key_name = "/${local.name}/evaluator-key"
  key_env  = { anthropic = "ANTHROPIC_API_KEY", openai-compatible = "EVALUATOR_API_KEY" }
  # Inference profiles start with a place: us.anthropic..., eu.anthropic..., global.anthropic...
  profile          = can(regex("^(global|us|us-gov|eu|apac|jp|au|ca)\\.", local.model))
  foundation_model = local.profile ? join(".", slice(split(".", local.model), 1, length(split(".", local.model)))) : local.model
}

data "archive_file" "evaluator" {
  type        = "zip"
  output_path = "${path.module}/build/evaluator.zip"

  dynamic "source" {
    for_each = concat(local.code, local.evaluator_code)
    content {
      filename = source.value.to
      content  = file("${local.root}/${source.value.from}")
    }
  }
  source {
    filename = "event.json"
    content  = jsonencode(local.event)
  }
}

resource "aws_s3_bucket" "code" {
  count         = local.evaluator
  bucket_prefix = "${local.name}-code-"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "code" {
  count                   = local.evaluator
  bucket                  = aws_s3_bucket.code[0].id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_object" "evaluator" {
  count       = local.evaluator
  bucket      = aws_s3_bucket.code[0].id
  key         = "evaluator.zip"
  source      = data.archive_file.evaluator.output_path
  source_hash = data.archive_file.evaluator.output_base64sha256
}

resource "aws_cloudwatch_log_group" "evaluator" {
  count             = local.evaluator
  name              = "/aws/codebuild/${local.name}-evaluator"
  retention_in_days = 30
}

resource "aws_codebuild_project" "evaluator" {
  count         = local.evaluator
  name          = "${local.name}-evaluator"
  description   = "Reads one team repo and saves the AI report"
  service_role  = aws_iam_role.evaluator[0].arn
  build_timeout = 15

  artifacts {
    type = "NO_ARTIFACTS"
  }
  environment {
    type         = "ARM_LAMBDA_CONTAINER"
    compute_type = "BUILD_LAMBDA_2GB"
    image        = "aws/codebuild/amazonlinux-aarch64-lambda-standard:python3.14"

    environment_variable {
      name  = "TABLE"
      value = aws_dynamodb_table.data.name
    }
    environment_variable {
      name  = "KIROTHON_EVENT"
      value = "event.json"
    }
    dynamic "environment_variable" {
      for_each = [for provider, variable in local.key_env : variable if provider == local.provider]
      content {
        name  = environment_variable.value
        value = local.key_name
        type  = "PARAMETER_STORE"
      }
    }
  }
  source {
    type     = "S3"
    location = "${aws_s3_bucket.code[0].id}/${aws_s3_object.evaluator[0].key}"
    buildspec = yamlencode({
      version = "0.2"
      phases = {
        install = { commands = ["pip install --quiet --target /tmp/libs 'boto3>=1.40,<2'${local.provider == "anthropic" ? " 'anthropic>=2.25,<3'" : ""}"] }
        build   = { commands = ["PYTHONPATH=/tmp/libs:. python -m evaluator.main"] }
      }
    })
  }
  logs_config {
    cloudwatch_logs {
      group_name = aws_cloudwatch_log_group.evaluator[0].name
    }
  }
}

resource "aws_iam_role" "evaluator" {
  count = local.evaluator
  name  = "${local.name}-evaluator"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "codebuild.amazonaws.com" }
      Condition = { StringEquals = { "aws:SourceAccount" = local.account } }
    }]
  })
}

resource "aws_iam_role_policy" "evaluator" {
  count = local.evaluator
  name  = "evaluator"
  role  = aws_iam_role.evaluator[0].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat([
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.evaluator[0].arn}:*"
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:GetObjectVersion"]
        Resource = "${aws_s3_bucket.code[0].arn}/*"
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetBucketAcl", "s3:GetBucketLocation"]
        Resource = aws_s3_bucket.code[0].arn
      },
      {
        Effect    = "Allow"
        Action    = "dynamodb:GetItem"
        Resource  = aws_dynamodb_table.data.arn
        Condition = { "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = ["SUBMISSION"] } }
      },
      {
        Effect    = "Allow"
        Action    = "dynamodb:PutItem"
        Resource  = aws_dynamodb_table.data.arn
        Condition = { "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = ["REPORT", "SUMMARY"] } }
      },
      ], [for provider in [local.provider] : {
        Effect = "Allow"
        Action = "bedrock:InvokeModel"
        Resource = concat(
          ["arn:aws:bedrock:*::foundation-model/${local.foundation_model}"],
          local.profile ? ["arn:aws:bedrock:${local.region}:${local.account}:inference-profile/${local.model}"] : [],
        )
        } if provider == "bedrock"], [for provider in [local.provider] : {
        Effect   = "Allow"
        Action   = "ssm:GetParameters"
        Resource = "arn:aws:ssm:${local.region}:${local.account}:parameter${local.key_name}"
    } if provider != "bedrock"])
  })
}
