#!/usr/bin/env bash
# A price calculator whose symptom shows up two modules away from its cause.
set -eu
here=$(cd "$(dirname "$0")" && pwd -P)
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid
git init -q -b main
cp -R "$here/base/." .
git add -A && git commit -q -m "feat(PROJ-1): price calculator"
git remote add origin "$PWD" && git fetch -q origin
git checkout -q -b fix/PROJ-9-batch-totals
