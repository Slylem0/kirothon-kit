# Staff accounts. Only an admin of the AWS account can create them: ./kirothon invite

locals {
  invitation = jsondecode(file("${path.module}/../locales/${local.event.event.default_language}.json")).invitation
  event_name = local.event.event.name
  event_html = replace(replace(replace(local.event_name, "&", "&amp;"), "<", "&lt;"), "\"", "&quot;")
  staff_url  = "${local.url}/staff/"
  # Everything after # stays in the browser: it never reaches a server or its logs.
  # Cognito replaces {username} and {####}. The website reads them in web/src/scripts/staff/entry.ts.
  invitation_link = "${local.staff_url}#invite={####}&email={username}"
}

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
      email_subject = replace(local.invitation.subject, "{event}", local.event_name)
      email_message = join("", [
        "<div style=\"max-width:32rem;font:16px/1.5 sans-serif\">",
        "<p>${replace(local.invitation.text, "{event}", local.event_html)}</p>",
        "<p><a href=\"${replace(local.invitation_link, "&", "&amp;")}\" style=\"display:inline-block;padding:14px 26px;border-radius:99px;background:${local.event.theme.primary};color:#ffffff;font-weight:bold;text-decoration:none\">${local.invitation.button}</a></p>",
        "<p>${replace(local.invitation.backup, "{url}", local.staff_url)}<br><b>{####}</b></p>",
        "<p>${local.invitation.expires}</p></div>",
      ])
      sms_message = "{username} {####}"
    }
  }
  # "I forgot my password": Cognito emails a 6-digit code.
  account_recovery_setting {
    recovery_mechanism {
      name     = "verified_email"
      priority = 1
    }
  }
  verification_message_template {
    default_email_option = "CONFIRM_WITH_CODE"
    email_subject        = replace(local.invitation.code_subject, "{event}", local.event_name)
    email_message        = replace(local.invitation.code_text, "{code}", "{####}")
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
