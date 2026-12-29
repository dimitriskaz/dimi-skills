#!/usr/bin/env bash
# A support agent with planted production problems and a few things that are right.
set -eu
here=$(cd "$(dirname "$0")" && pwd -P)
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid
git init -q -b main
cp -R "$here/base/." . && mv rules.md AGENTS.md
git add -A && git commit -q -m "feat(PROJ-1): support agent"
git remote add origin "$PWD" && git fetch -q origin
git checkout -q -b feat/PROJ-20-go-live
