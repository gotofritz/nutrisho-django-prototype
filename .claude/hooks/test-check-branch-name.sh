#!/usr/bin/env bash
# Tests for check-branch-name.sh. Run: bash .claude/hooks/test-check-branch-name.sh
# (or make test-hooks)
set -uo pipefail

HOOK="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/check-branch-name.sh"
PASS=0
FAIL=0

# run <expect: allow|block> <description> <current branch> <command>
run() {
  local expect="$1" desc="$2" branch="$3" command="$4"

  local sandbox
  sandbox=$(mktemp -d)
  (
    cd "$sandbox" && git init -q -b main . &&
      git -c user.name=t -c user.email=t@example.com commit -q --allow-empty -m init &&
      git checkout -q -B "$branch"
  )

  local out actual
  out=$(cd "$sandbox" && jq -nc --arg command "$command" \
    '{tool_name:"Bash",tool_input:{command:$command}}' | bash "$HOOK" 2>/dev/null)

  if grep -q '"permissionDecision":"deny"' <<<"$out"; then
    actual=block
  else
    actual=allow
  fi

  if [[ "$actual" == "$expect" ]]; then
    PASS=$((PASS + 1))
    printf '  ok   %s\n' "$desc"
  else
    FAIL=$((FAIL + 1))
    printf '  FAIL %s (expected %s, got %s)\n' "$desc" "$expect" "$actual"
    [[ -n "$out" ]] && printf '       output: %s\n' "$out"
  fi

  rm -rf "$sandbox"
}

# --- making a claude/ branch -------------------------------------------------
run block "checkout -b"               main 'git checkout -b claude/fix-x'
run block "checkout -B"               main 'git checkout -B claude/fix-x origin/main'
run block "switch -c"                 main 'git switch -c claude/fix-x'
run block "switch --create"           main 'git switch --create claude/fix-x'
run block "branch"                    main 'git branch claude/fix-x'
run block "branch with a start point" main 'git branch claude/fix-x origin/main'
run block "rename to one"             fix-x 'git branch -m claude/fix-x'
run block "rename another to one"     main 'git branch -m fix-x claude/fix-x'
run block "after cd and &&"           main 'cd /tmp && git checkout -b claude/fix-x'
run block "with git -C"               main 'git -C . checkout -b claude/fix-x'

# --- pushing one --------------------------------------------------------------
run block "push it by name"           main 'git push -u origin claude/fix-x'
run block "push HEAD to one"          fix-x 'git push origin HEAD:claude/fix-x'
run block "force push to one"         fix-x 'git push origin +HEAD:refs/heads/claude/fix-x'
run block "push the current one"      claude/fix-x 'git push'
run block "push the current to origin" claude/fix-x 'git push -u origin HEAD'
run block "push it, retried"          claude/fix-x 'git push -u origin claude/fix-x || sleep 2'

# --- everything else -----------------------------------------------------------
run allow "rename one away"           claude/fix-x 'git branch -m fix-export-crash'
run allow "rename one away by name"   main 'git branch -m claude/fix-x fix-export-crash'
run allow "push the current one elsewhere" claude/fix-x 'git push -u origin HEAD:fix-export-crash'
run allow "delete one"                main 'git branch -D claude/fix-x'
run allow "delete one on GitHub"      main 'git push origin --delete claude/fix-x'
run allow "delete one on GitHub by refspec" main 'git push origin :claude/fix-x'
run allow "list them"                 main "git branch --list 'claude/*'"
run allow "branch from one"           main 'git branch fix-x claude/fix-x'
run allow "check one out"             main 'git checkout claude/fix-x'
run allow "fetch one"                 main 'git fetch origin claude/fix-x'
run allow "push a good name"          fix-x 'git push -u origin fix-x'
run allow "push the current branch"   fix-x 'git push'
run allow "make a good branch"        main 'git checkout -b 42-fix-export-crash'
run allow "not git at all"            claude/fix-x 'echo claude/fix-x'
run allow "a word in a message"       fix-x 'git commit -m "see claude/fix-x"'

echo
printf 'passed %d, failed %d\n' "$PASS" "$FAIL"
[[ "$FAIL" -eq 0 ]]
