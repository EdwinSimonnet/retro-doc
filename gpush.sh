#!/usr/bin/env bash
# Usage : ./gpush.sh "message de commit"
set -e

if [ $# -eq 0 ] || [ -z "$*" ]; then
  echo "Usage : $0 \"message de commit\"" >&2
  exit 1
fi

git add --all
git commit -m "$*"
git push
