terraform {
  # 1.7 for `for_each` on an import block (imports.tf).
  required_version = ">= 1.7"

  required_providers {
    github = {
      source  = "integrations/github"
      version = "~> 6.6"
    }
  }
}

# The token comes from GITHUB_TOKEN (`export GITHUB_TOKEN=$(gh auth token)`).
provider "github" {
  owner = "gotofritz"
}
