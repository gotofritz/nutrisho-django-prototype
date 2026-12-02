# One repository as these repositories are kept: squash merges only, titled
# from the pull request, branches deleted once merged; a default branch
# changed only through a pull request whose checks pass, with linear
# history; and no claude/ branches.

resource "github_repository" "this" {
  name         = var.name
  description  = var.description
  homepage_url = var.homepage_url
  visibility   = var.visibility
  topics       = var.topics

  has_issues      = var.has_issues
  has_projects    = var.has_projects
  has_wiki        = var.has_wiki
  has_discussions = var.has_discussions
  has_downloads   = false

  allow_merge_commit          = false
  allow_rebase_merge          = false
  allow_squash_merge          = true
  squash_merge_commit_title   = "COMMIT_OR_PR_TITLE"
  squash_merge_commit_message = "COMMIT_MESSAGES"
  allow_auto_merge            = true
  allow_update_branch         = true
  delete_branch_on_merge      = true
  web_commit_signoff_required = false

  # Archived rather than deleted, should the block ever go.
  archive_on_destroy = true

  lifecycle {
    prevent_destroy = true
  }
}

resource "github_branch_default" "this" {
  repository = github_repository.this.name
  branch     = var.default_branch
}

resource "github_repository_ruleset" "default_branch" {
  name        = "main"
  repository  = github_repository.this.name
  target      = "branch"
  enforcement = "active"

  conditions {
    ref_name {
      include = ["~DEFAULT_BRANCH"]
      exclude = []
    }
  }

  rules {
    deletion                = true
    non_fast_forward        = true
    required_linear_history = true

    pull_request {
      required_approving_review_count   = 0
      dismiss_stale_reviews_on_push     = false
      require_code_owner_review         = false
      require_last_push_approval        = false
      required_review_thread_resolution = false
      allowed_merge_methods             = ["squash"]
    }

    dynamic "required_status_checks" {
      for_each = length(var.required_checks) == 0 ? [] : [var.required_checks]

      content {
        strict_required_status_checks_policy = true
        do_not_enforce_on_create             = false

        # integration_id is the GitHub Actions app, which runs every check here.
        dynamic "required_check" {
          for_each = required_status_checks.value

          content {
            context        = required_check.value
            integration_id = 15368
          }
        }
      }
    }
  }
}

# A cloud session is told to push to claude/<something>; AGENTS.md names
# branches otherwise. Deleting one stays allowed, so old ones can go.
resource "github_repository_ruleset" "blocked_branches" {
  count = length(var.blocked_branches) == 0 ? 0 : 1

  name        = "blocked branches"
  repository  = github_repository.this.name
  target      = "branch"
  enforcement = "active"

  conditions {
    ref_name {
      include = [for pattern in var.blocked_branches : "refs/heads/${pattern}"]
      exclude = []
    }
  }

  rules {
    creation = true
    update   = true
  }
}

resource "github_issue_label" "this" {
  for_each = var.labels

  repository  = github_repository.this.name
  name        = each.key
  color       = each.value.color
  description = each.value.description
}
