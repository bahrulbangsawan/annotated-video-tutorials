#!/usr/bin/env bash
# GOAL CHECK line 7: the production build output contains no tour helper and
# no recording mode. Build production first the way the project documents
# (e.g. `npm run build`), then point this at the output folder(s).
#
#   bash scripts/check_prod_build.sh <build-dir> [<build-dir>...] [-- <extra-pattern>...]
#
# Default patterns cover this skill's overlay. Add the project's own
# recording-mode markers after `--` (the query param, env var name, flag name).
set -u
DIRS=()
EXTRA=()
while [ $# -gt 0 ]; do
  if [ "$1" = "--" ]; then shift; EXTRA=("$@"); break; fi
  DIRS+=("$1"); shift
done
[ ${#DIRS[@]} -eq 0 ] && { echo "usage: check_prod_build.sh <build-dir>... [-- <pattern>...]"; exit 2; }
PATTERNS=("__tour" "__tour-root" "data-tour-helper" "recording-only" "tour.js" ${EXTRA[@]+"${EXTRA[@]}"})
FAIL=0
for d in "${DIRS[@]}"; do
  [ -d "$d" ] || { echo "FAIL $d does not exist (build production first)"; FAIL=1; continue; }
  FILES=$(find "$d" -type f \( -name '*.js' -o -name '*.mjs' -o -name '*.cjs' -o -name '*.html' -o -name '*.css' -o -name '*.json' -o -name '*.map' \) | wc -l | tr -d ' ')
  echo "== $d ($FILES text files scanned)"
  for p in "${PATTERNS[@]}"; do
    [ -z "$p" ] && continue
    N=$(grep -rIF -l -- "$p" "$d" 2>/dev/null | wc -l | tr -d ' ')
    if [ "$N" = "0" ]; then printf '   %-28s 0 files  PASS\n' "$p"
    else printf '   %-28s %s files  FAIL\n' "$p" "$N"; grep -rIF -l -- "$p" "$d" | head -5 | sed 's/^/      /'; FAIL=1; fi
  done
done
echo "== production build check $([ $FAIL = 0 ] && echo PASS || echo FAIL)"
exit $FAIL
