#!/usr/bin/env bash
# Stage 1 proof: prints the version or status of every required tool so the
# transcript carries the evidence (the /goal evaluator reads only the chat).
# Installs nothing. Exit 0 only when every requirement is present.
#
#   bash scripts/preflight.sh [--sound on]
set -u
SOUND=off
[ "${1:-}" = "--sound" ] && SOUND="${2:-off}"
FAIL=0
row() { printf '%-28s %-6s %s\n' "$1" "$2" "$3"; [ "$2" = "FAIL" ] && FAIL=1; return 0; }

echo "== preflight $(date '+%Y-%m-%d %H:%M') in $(pwd)"

# Node.js 22+
if command -v node >/dev/null; then
  NV=$(node --version); MAJ=${NV#v}; MAJ=${MAJ%%.*}
  [ "$MAJ" -ge 22 ] && row "node --version" PASS "$NV" || row "node --version" FAIL "$NV (need 22+)"
else row "node" FAIL "not installed"; fi

# Claude Code 2.1.139+
if command -v claude >/dev/null; then
  CV=$(claude --version 2>/dev/null | head -1); V=$(echo "$CV" | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)
  if [ -n "$V" ] && [ "$(printf '%s\n2.1.139\n' "$V" | sort -V | head -1)" = "2.1.139" ]; then row "claude --version" PASS "$CV"
  else row "claude --version" FAIL "$CV (need 2.1.139+ for /goal)"; fi
else row "claude" FAIL "CLI not on PATH"; fi

# 100x
if command -v 100x >/dev/null; then
  row "100x on PATH" PASS "$(command -v 100x)"
  echo "---- 100x doctor"
  if 100x doctor; then row "100x doctor" PASS "exit 0"; else row "100x doctor" FAIL "exit $? (run: 100x browsers, then 100x doctor)"; fi
  echo "----"
else row "100x" FAIL "missing: npm install -g github:DeadInternetStudios/100x-engineer-skill && 100x install"; fi

# emilkowalski/skills
CFG="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
NEEDED="emil-design-eng animate choreograph review-animations animation-performance break-ui mobile-native apple-design ask-emil learn-taste remove-animations improve-animations find-animation-opportunities fix-layout-shift interrupt-ui"
MISSING=""
for s in $NEEDED; do
  found=""
  for d in ./.claude/skills "$CFG/skills" ./.agents/skills "$HOME/.agents/skills" ./skills; do
    [ -f "$d/$s/SKILL.md" ] && found="$d/$s" && break
  done
  [ -n "$found" ] && row "skill $s" PASS "$found" || { row "skill $s" FAIL "not found"; MISSING="$MISSING $s"; }
done
[ -n "$MISSING" ] && echo "   install: npx skills@latest add emilkowalski/skills (all skills, current agent), then restart the session"

# Impeccable (AI-slop detector + design skills) and the agent-browser skill
IMP=""
for d in ./.claude/skills "$CFG/skills" ./.agents/skills "$HOME/.agents/skills"; do
  [ -f "$d/impeccable/SKILL.md" ] && IMP="$d/impeccable" && break
done
[ -n "$IMP" ] && row "skill impeccable" PASS "$IMP" || row "skill impeccable" FAIL "not found: npx impeccable install (or npx skills add pbakaus/impeccable), then /impeccable init"
if npx -y impeccable --help >/dev/null 2>&1; then row "impeccable CLI" PASS "npx impeccable detect available"; else row "impeccable CLI" FAIL "npx impeccable failed"; fi
AB=""
for d in ./.claude/skills "$CFG/skills" ./.agents/skills "$HOME/.agents/skills"; do
  [ -f "$d/agent-browser/SKILL.md" ] && AB="$d/agent-browser" && break
done
[ -n "$AB" ] && row "skill agent-browser" PASS "$AB" || row "skill agent-browser" FAIL "not found: npx skills add vercel-labs/agent-browser"

# agent-browser + its browser
if command -v agent-browser >/dev/null; then
  row "agent-browser --version" PASS "$(agent-browser --version 2>/dev/null | head -1)"
  # Judge on the browser launch test; doctor also probes optional cloud
  # providers and a CDN, which do not matter for local recording.
  DOC=$(agent-browser doctor 2>&1)
  echo "$DOC" | grep -E '^Summary|^\s+fail' | sed 's/^/   doctor: /'
  if echo "$DOC" | grep -qE 'pass +Headless launch'; then row "agent-browser browser" PASS "headless launch ok"
  else row "agent-browser browser" FAIL "launch test failed: run agent-browser install"; fi
else row "agent-browser" FAIL "missing: npm install -g agent-browser && agent-browser install"; fi

# ffmpeg / ffprobe with libx264
if command -v ffmpeg >/dev/null; then
  row "ffmpeg -version" PASS "$(ffmpeg -version | head -1)"
  ffmpeg -hide_banner -encoders 2>/dev/null | grep -q libx264 && row "ffmpeg libx264" PASS "present" || row "ffmpeg libx264" FAIL "rebuild/install ffmpeg with libx264"
else row "ffmpeg" FAIL "missing (brew install ffmpeg / apt install ffmpeg)"; fi
command -v ffprobe >/dev/null && row "ffprobe" PASS "$(ffprobe -version | head -1)" || row "ffprobe" FAIL "missing"
command -v python3 >/dev/null && row "python3" PASS "$(python3 --version)" || row "python3" FAIL "missing (helper scripts need it)"

# TTS keys (presence only, never the value)
if [ "$SOUND" = "on" ]; then
  [ -n "${ELEVENLABS_API_KEY:-}" ] && row "ELEVENLABS_API_KEY" PASS "set" || row "ELEVENLABS_API_KEY" INFO "not set (needed only for elevenlabs)"
  [ -n "${GEMINI_API_KEY:-}" ] && row "GEMINI_API_KEY" PASS "set" || row "GEMINI_API_KEY" INFO "not set (needed only for gemini)"
fi

echo "== preflight $([ $FAIL = 0 ] && echo PASS || echo FAIL)"
exit $FAIL
