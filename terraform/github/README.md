# GitHub settings

The repository's settings on GitHub, kept as Terraform so that another
repository can be set up the same way. Each repository is one `module` block in
`main.tf`. The house rules are in `modules/repository/`: squash merges only, a
default branch that changes only through a pull request whose checks pass, and
no `claude/…` branches. A Claude Code cloud session is told to push to
`claude/<something>`. The `blocked branches` ruleset refuses both creating such
a branch and pushing to one. Deleting one is still allowed, so old ones can be
cleared up.

## Apply

You need Terraform 1.7 or later, and a token that may change the repository's
administration and its issues. `gh auth token` gives one when `gh` is signed in
as the owner.

```bash
cd terraform/github
export GITHUB_TOKEN=$(gh auth token)
terraform init
terraform plan
terraform apply
```

The first plan imports what the repository already has (`imports.tf`). It
should show those imports, the new `blocked branches` ruleset, and no other
changes. Any other change is a setting that differs from what is written here:
correct the Terraform, not the repository, unless the change is wanted.

The state stays on the machine that applies it, ignored by git. Move it to a
remote backend before a second machine applies it.

## What it does not cover yet

These settings could not be read when this was written, because the token used
did not have access to them. Add them once you know their values. Until then
Terraform leaves them as they are:

- Actions: allowed actions, workflow permissions, secrets and variables
- Dependabot: alerts, security updates and secrets
- code security and analysis (secret scanning, push protection)
- environments, webhooks, deploy keys, collaborators, Pages and autolinks

Private vulnerability reporting is off, and was left out.

## Before the first apply

These have not been through `terraform validate` yet:

- `allowed_merge_methods` on the ruleset needs a recent 6.x provider. If
  `validate` refuses it, update the provider rather than dropping it: without
  it, an apply would allow every merge method on `main` again.
- The `main` ruleset also has *Require approval for unattributed changes* on.
  The provider has no field for it, so check that it is still on after the
  first apply.
- `has_downloads` is deprecated in the provider, and gives a warning.

## Another repository

Add a `module` block to `main.tf` with its name and its checks. If it already
exists, add an import block for each resource it already has, as `imports.tf`
does for this one. A new repository needs no imports.
