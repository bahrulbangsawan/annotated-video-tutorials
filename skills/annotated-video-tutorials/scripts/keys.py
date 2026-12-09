#!/usr/bin/env python3
"""Find the TTS API key without ever printing it, and run a command with it.

Where the key may live, first match wins:
  1. the environment of the agent's shell (ELEVENLABS_API_KEY, GEMINI_API_KEY or GOOGLE_API_KEY)
  2. the project's env files, in this order:
     .env.local  .env.development.local  .env.development  .env  .dev.vars
  3. a per-user file shared by every project and every agent:
     ${XDG_CONFIG_HOME:-~/.config}/annotated-video-tutorials/.env

Never inside the skill folder: `npx skills add` and `skills update` overwrite it,
each agent gets its own copy, and project installs (.claude/skills, .agents/skills,
.cursor/skills...) are often committed to git, which would publish the key.

  keys.py check --provider elevenlabs [--project .]
      prints where the key was found ("set, from .env.local (gitignored)") or how to
      add it; exit 0 = found. Warns when the file holding it is not gitignored.
  keys.py run --provider elevenlabs [--project .] -- sh -c 'curl ... -H "xi-api-key: $ELEVENLABS_API_KEY" -o out.mp3'
      runs the command with the key in its environment; the key is replaced by ****
      in anything the command prints. Single quotes matter: the agent's own shell must
      not expand $ELEVENLABS_API_KEY.
  keys.py where
      prints the search order with which files exist (no values).
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

NAMES = {"elevenlabs": ["ELEVENLABS_API_KEY"], "gemini": ["GEMINI_API_KEY", "GOOGLE_API_KEY"]}
PROJECT_FILES = [".env.local", ".env.development.local", ".env.development", ".env", ".dev.vars"]
LINE = re.compile(r"""^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$""")


def user_file():
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "annotated-video-tutorials" / ".env"


def parse(path):
    out = {}
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return out
    for raw in text.splitlines():
        if raw.lstrip().startswith("#"):
            continue
        m = LINE.match(raw)
        if not m:
            continue
        k, v = m.group(1), m.group(2)
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
            v = v[1:-1]
        else:
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        out[k] = v
    return out


def gitignored(project, path):
    r = subprocess.run(["git", "-C", str(project), "check-ignore", "-q", str(path)], capture_output=True)
    if r.returncode == 128:
        return None  # not a git repo
    return r.returncode == 0


def find(provider, project):
    project = Path(project).resolve()
    for name in NAMES[provider]:
        if os.environ.get(name):
            return name, os.environ[name], "the environment", None
    for f in PROJECT_FILES:
        p = project / f
        if p.is_file():
            vals = parse(p)
            for name in NAMES[provider]:
                if vals.get(name):
                    return name, vals[name], f, gitignored(project, p)
    uf = user_file()
    if uf.is_file():
        vals = parse(uf)
        for name in NAMES[provider]:
            if vals.get(name):
                return name, vals[name], str(uf).replace(str(Path.home()), "~"), None
    return None, None, None, None


def cmd_check(a):
    name, val, src, ign = find(a.provider, a.project)
    if not val:
        main = NAMES[a.provider][0]
        print(f"{main}: missing. Add it yourself (never paste it in the chat), one of:")
        print(f"  - your shell profile:  export {main}=...   (then restart the agent)")
        print(f"  - the project, gitignored:  {main}=...  in .env.local (or .env / .dev.vars)")
        print(f"  - for every project:  {main}=...  in {str(user_file()).replace(str(Path.home()), '~')}")
        return 1
    note = ""
    if ign is False:
        note = "  WARNING: this file is NOT gitignored; add it to .gitignore before any commit"
    elif ign is True:
        note = " (gitignored)"
    print(f"{name}: set, from {src}{note} (length {len(val)}; value not shown)")
    return 0


def cmd_run(a):
    name, val, src, _ = find(a.provider, a.project)
    if not val:
        print(f"{NAMES[a.provider][0]} missing: run `keys.py check --provider {a.provider}`", file=sys.stderr)
        return 1
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
    if not cmd:
        print("nothing to run: keys.py run --provider X -- <command>", file=sys.stderr)
        return 2
    env = dict(os.environ)
    for n in NAMES[a.provider]:
        env[n] = val
    p = subprocess.run(cmd, env=env, capture_output=True)
    secret = val.encode()
    sys.stdout.buffer.write(p.stdout.replace(secret, b"****"))
    sys.stderr.buffer.write(p.stderr.replace(secret, b"****"))
    return p.returncode


def cmd_where(a):
    project = Path(a.project).resolve()
    print("1. environment: " + ", ".join(f"{n}={'set' if os.environ.get(n) else 'unset'}"
                                       for ns in NAMES.values() for n in ns))
    print("2. project files (first match wins):")
    for f in PROJECT_FILES:
        p = project / f
        if p.is_file():
            keys = [n for ns in NAMES.values() for n in ns if parse(p).get(n)]
            ign = gitignored(project, p)
            print(f"   {f}: exists, {'has ' + ', '.join(keys) if keys else 'no TTS key'}"
                  f"{'' if ign is None else (', gitignored' if ign else ', NOT gitignored')}")
        else:
            print(f"   {f}: -")
    uf = user_file()
    print(f"3. user file {str(uf).replace(str(Path.home()), '~')}: {'exists' if uf.is_file() else '-'}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd_name", required=True)
    s = sub.add_parser("check")
    s.add_argument("--provider", choices=list(NAMES), required=True)
    s.add_argument("--project", default=".")
    s = sub.add_parser("run")
    s.add_argument("--provider", choices=list(NAMES), required=True)
    s.add_argument("--project", default=".")
    s.add_argument("cmd", nargs=argparse.REMAINDER)
    s = sub.add_parser("where")
    s.add_argument("--project", default=".")
    a = ap.parse_args()
    return {"check": cmd_check, "run": cmd_run, "where": cmd_where}[a.cmd_name](a)


if __name__ == "__main__":
    sys.exit(main())
