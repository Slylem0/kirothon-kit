terraform {
  required_version = ">= 1.9"

  required_providers {
    archive = { source = "hashicorp/archive", version = "~> 2.7" }
    aws     = { source = "hashicorp/aws", version = "~> 6.0" }
  }

  # The state is a local file by default. To share it with a team or use CI,
  # see docs/deploy.md#share-the-state
}

provider "aws" {
  region = local.region

  default_tags {
    tags = { Project = local.name, ManagedBy = "kirothon-kit" }
  }
}
