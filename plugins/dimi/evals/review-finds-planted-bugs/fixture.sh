#!/usr/bin/env bash
# A small multi-tenant ledger service with an uncommitted feature on top of main.
set -eu
here=$(cd "$(dirname "$0")" && pwd -P)
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid
git init -q -b main
cp -R "$here/base/." . && mv rules.md AGENTS.md
git add -A && git commit -q -m "feat(PROJ-1): ledger service"
git remote add origin "$PWD" && git fetch -q origin
git checkout -q -b feat/PROJ-7-contact-import
cp -R "$here/change/." .
