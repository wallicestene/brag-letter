#!/bin/sh
# shot.sh URL OUT.png WIDTH HEIGHT: a screenshot of a page served on this Sprite
B=$(ls -d $HOME/chrome/chrome-headless-shell/*/chrome-headless-shell-linux64 | head -1)
P=$(mktemp -d)
$B/chrome-headless-shell --user-data-dir=$P --disable-gpu --hide-scrollbars --no-first-run --virtual-time-budget=8000 \
  --window-size=$3,$4 --screenshot=$2 "$1" >/dev/null 2>&1
rm -rf $P
