---
name: verify
description: Check a change by running this project the way someone uses it - install, start, load test data, go through the part that changed, try something that should fail, and show the output or a screenshot. Use before committing and before calling any change done.
---

# Verify a change by running it

A starter. Replace every bracketed line with this repository's real command, then follow the file once in a fresh clone and fix the steps that do not work. It has to work in a cloud session: from a fresh clone, without a screen, with test data only.

## Start the project

1. Install: `[pnpm install --frozen-lockfile]`
2. Services: `[how to start the database and anything else the app needs]`
3. Test data: `[the seed command; never real customer data]`
4. Start: `[pnpm dev]`, ready when `[the URL or log line that shows it is up]`

## For every change

1. Go through the part that changed, as a user would: the screen, the request or the job, from its real entry point.
2. Try one thing that should fail (bad input, a missing permission, an empty list) and confirm it fails the way it should.
3. Show the evidence: the command and its output, or a screenshot. Report what you saw, not what you expect.

## Known slow or flaky parts

- `[what is slow or flaky here, and what to do about it]`
