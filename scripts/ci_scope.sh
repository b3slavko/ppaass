#!/usr/bin/env bash
set -euo pipefail

publish_scope() {
  printf 'historical=%s\nbrowser_v2=%s\nbrowser_v3=%s\n' "$@" | tee -a "$GITHUB_OUTPUT"
}

case "$GITHUB_EVENT_NAME" in
  workflow_dispatch)
    publish_scope true true true
    exit 0
    ;;
  pull_request)
    # Checkout uses the synthetic PR merge, so its first parent is the tested base.
    if ! git rev-parse --verify --quiet HEAD^2 >/dev/null; then
      echo "PR merge base unavailable. Running all suites."
      publish_scope true true true
      exit 0
    fi
    base=HEAD^1
    ;;
  push)
    base=${PUSH_BEFORE:-}
    ;;
  *)
    publish_scope true true true
    exit 0
    ;;
esac

changed_paths=$(mktemp)
trap 'rm -f -- "$changed_paths"' EXIT

# Treat renames as deletion plus addition so both paths affect the selection.
if [[ -z "$base" ]] || ! git diff --name-only --no-renames -z "$base" HEAD -- > "$changed_paths"; then
  echo "Changed paths unavailable. Running all suites."
  publish_scope true true true
  exit 0
fi

historical=false
browser_v2=false
browser_v3=false
while IFS= read -r -d '' path; do
  case "$path" in
    docs/evaluation/fixtures/*)
      historical=true
      browser_v2=true
      browser_v3=true
      ;;
    AGENTS.md|LICENSE|.gitignore|docs/*.md|frontend/e2e/workspace.spec.mjs|frontend/e2e/evidence-v4.spec.mjs|frontend/src/EvidenceWorkspace.tsx)
      ;;
    frontend/e2e/knowledge-v2.spec.mjs)
      browser_v2=true
      ;;
    frontend/e2e/knowledge-v3.spec.mjs)
      browser_v3=true
      ;;
    frontend/*)
      browser_v2=true
      browser_v3=true
      ;;
    *)
      # Backend, dependencies, shared fixtures, CI configuration and unknown paths.
      historical=true
      browser_v2=true
      browser_v3=true
      ;;
  esac
done < "$changed_paths"
echo "Suites marked false have no matching changes in the tested revision."
publish_scope "$historical" "$browser_v2" "$browser_v3"
