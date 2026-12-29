#!/usr/bin/env bash
# A sync service with one good client, one stale copy of it, and a ticket that leaves the hard parts out.
set -eu
here=$(cd "$(dirname "$0")" && pwd -P)
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid
git init -q -b main
cp -R "$here/base/." . && mv rules.md AGENTS.md
git add -A && git commit -q -m "feat(PROJ-1): crm sync"
git remote add origin "$PWD" && git fetch -q origin
git checkout -q -b feat/PROJ-12-company-sync
