# What the repository already has, adopted into the state on the first
# `terraform apply`, so that plan shows changes rather than creations. Once
# applied, these blocks do nothing and can stay or go. The new
# `blocked_branches` ruleset has no import: it does not exist yet.

import {
  to = module.nutrisho.github_repository.this
  id = "nutrisho-django-prototype"
}

import {
  to = module.nutrisho.github_branch_default.this
  id = "nutrisho-django-prototype"
}

# The ruleset id is in the address of its page under Settings, Rules.
import {
  to = module.nutrisho.github_repository_ruleset.default_branch
  id = "nutrisho-django-prototype:11612873"
}

import {
  for_each = local.nutrisho_labels
  to       = module.nutrisho.github_issue_label.this[each.key]
  id       = "nutrisho-django-prototype:${each.key}"
}
