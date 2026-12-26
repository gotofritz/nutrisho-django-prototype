# What the repository already had on GitHub, adopted into Terraform's state by
# the first apply. After that, these blocks do nothing and can go.

import {
  to = module.nutrisho.github_repository.this
  id = "nutrisho"
}

import {
  to = module.nutrisho.github_branch_default.this
  id = "nutrisho"
}

import {
  to = module.nutrisho.github_repository_ruleset.default_branch
  id = "nutrisho:11612873"
}

import {
  for_each = local.nutrisho_labels
  to       = module.nutrisho.github_issue_label.this[each.key]
  id       = "nutrisho:${each.key}"
}
