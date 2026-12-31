output "url" {
  value = local.url
}

output "region" {
  value = local.region
}

output "bucket" {
  value = aws_s3_bucket.web.id
}

output "distribution_id" {
  value = aws_cloudfront_distribution.web.id
}

output "user_pool_id" {
  value = aws_cognito_user_pool.staff.id
}

output "table" {
  value = aws_dynamodb_table.data.name
}
