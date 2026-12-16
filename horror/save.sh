#!/bin/bash
# Keep the upload history in the repository. Safe to call any number of times.
cd "$(dirname "$0")/.."
git config user.name "horror-bot"
git config user.email "booksaar-bot@users.noreply.github.com"
git add horror/data
git diff --cached --quiet || git commit -qm "${1:-Horror data}"
for i in 1 2 3 4 5; do git pull --rebase -q && git push -q && exit 0; sleep $((i * 7)); done
exit 1
