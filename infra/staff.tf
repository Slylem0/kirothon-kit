# Staff accounts. Only an admin of the AWS account can create them: ./kirothon invite

resource "aws_cognito_user_pool" "staff" {
  name                     = local.name
  username_attributes      = ["email"]
  auto_verified_attributes = ["email"]

  username_configuration {
    case_sensitive = false
  }
  admin_create_user_config {
    allow_admin_create_user_only = true

    invite_message_template {
      email_subject = "${local.event.event.name}: your staff account"
      email_message = "Sign in at ${local.url}/staff/ with {username} and this temporary password: {####}"
      sms_message   = "{username} {####}"
    }
  }
  password_policy {
    minimum_length                   = 12
    require_lowercase                = true
    require_uppercase                = true
    require_numbers                  = true
    require_symbols                  = false
    temporary_password_validity_days = 7
  }
}

resource "aws_cognito_user_pool_client" "web" {
  name                          = "web"
  user_pool_id                  = aws_cognito_user_pool.staff.id
  explicit_auth_flows           = ["ALLOW_USER_PASSWORD_AUTH", "ALLOW_REFRESH_TOKEN_AUTH"]
  prevent_user_existence_errors = "ENABLED"
  id_token_validity             = 12 # hours: one sign-in lasts the whole event
  access_token_validity         = 12
  read_attributes               = ["email"]
  write_attributes              = ["email"]
}

resource "aws_cognito_user_group" "role" {
  for_each     = { admin = "Runs the event", jury = "Scores finalists", staff = "Sees teams and rankings" }
  name         = each.key
  description  = each.value
  user_pool_id = aws_cognito_user_pool.staff.id
}
