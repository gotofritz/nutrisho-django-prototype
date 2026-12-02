locals {
  # The labels as they are, Dependabot's among them.
  nutrisho_labels = {
    "Backlog"          = { color = "999026" }
    "bug"              = { color = "d73a4a", description = "Something isn't working" }
    "dependencies"     = { color = "0366d6", description = "Pull requests that update a dependency file" }
    "documentation"    = { color = "0075ca", description = "Improvements or additions to documentation" }
    "duplicate"        = { color = "cfd3d7", description = "This issue or pull request already exists" }
    "enhancement"      = { color = "a2eeef", description = "New feature or request" }
    "github_actions"   = { color = "000000", description = "Pull requests that update GitHub Actions code" }
    "good first issue" = { color = "7057ff", description = "Good for newcomers" }
    "help wanted"      = { color = "008672", description = "Extra attention is needed" }
    "invalid"          = { color = "e4e669", description = "This doesn't seem right" }
    "javascript"       = { color = "168700", description = "Pull requests that update javascript code" }
    "P1"               = { color = "d32cb8" }
    "P2"               = { color = "8fc111" }
    "P3"               = { color = "4560f4" }
    "pre_commit"       = { color = "000000", description = "Pull requests that update pre_commit code" }
    "production"       = { color = "c904ed", description = "needed before going to production" }
    "python:uv"        = { color = "2b67c6", description = "Pull requests that update python:uv code" }
    "question"         = { color = "d876e3", description = "Further information is requested" }
    "redesign"         = { color = "ededed" }
    "wontfix"          = { color = "ffffff", description = "This will not be worked on" }
  }
}

# One block per repository. Another repository is another module block, and
# an import block per resource it already has (imports.tf), the first time.

module "nutrisho" {
  source = "./modules/repository"

  name        = "nutrisho-django-prototype"
  description = "quick and dirty throw-away prototpe"
  visibility  = "public"

  has_wiki     = true
  has_projects = true

  # The checks a pull request into main waits for: .github/workflows/.
  required_checks = ["qa", "ext-qa", "e2e"]

  labels = local.nutrisho_labels
}
