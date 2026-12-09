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
  keys.py save --provider elevenlabs --to project|shared [--project .] [--file .env.local]
               (--from-file <path> | --prompt)
      stores the key where the human chose, without it ever passing through the agent:
        --from-file  a file holding only the value, e.g. the owner-only file T3 Code's
                     request_secret (delivery "file") returns; read here, never printed
        --prompt     hidden terminal input (getpass); the human runs this themselves
      --to project  writes NAME=value into the project env file (default .env.local;
                    the line is replaced if it exists), and adds that file to .gitignore
      --to shared   writes into ~/.config/annotated-video-tutorials/.env with mode 600

The agent never opens, cats, greps, sources or diffs these files, and never echoes the
variable: every read goes through this script, which prints no value and no length.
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
    print(f"{name}: set, from {src}{note} (value not shown)")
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


def write_var(path, name, value):
    """Set NAME=value in an env file, keeping every other line as it is."""
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    out, done = [], False
    for ln in lines:
        m = LINE.match(ln)
        if m and m.group(1) == name and not ln.lstrip().startswith("#"):
            if not done:
                out.append(f"{name}={value}")
                done = True
            continue
        out.append(ln)
    if not done:
        out.append(f"{name}={value}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def ensure_ignored(project, path):
    ign = gitignored(project, path)
    if ign is False:
        gi = project / ".gitignore"
        rel = path.relative_to(project).as_posix()
        text = gi.read_text(encoding="utf-8") if gi.exists() else ""
        gi.write_text(text + ("" if text.endswith("\n") or not text else "\n") + rel + "\n", encoding="utf-8")
        return f"added {rel} to .gitignore"
    return "gitignored" if ign else "not a git repository"


def cmd_save(a):
    name = NAMES[a.provider][0]
    if a.from_file:
        src = Path(a.from_file).expanduser()
        try:
            value = src.read_text(encoding="utf-8").strip()
        except OSError as e:
            print(f"cannot read the secret file: {e.strerror}", file=sys.stderr)
            return 1
    elif a.prompt:
        import getpass
        value = getpass.getpass(f"{name} (input hidden): ").strip()
    else:
        print("give --from-file <path> or --prompt", file=sys.stderr)
        return 2
    if not value or "\n" in value:
        print("no value saved: empty, or more than one line", file=sys.stderr)
        return 1
    project = Path(a.project).resolve()
    if a.to == "shared":
        dest = user_file()
        write_var(dest, name, value)
        os.chmod(dest.parent, 0o700)
        where = f"{str(dest).replace(str(Path.home()), '~')} (mode 600)"
    else:
        dest = project / a.file
        write_var(dest, name, value)
        where = f"{a.file} ({ensure_ignored(project, dest)})"
    del value
    print(f"{name}: saved to {where} (value not shown)")
    return 0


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
    s = sub.add_parser("save")
    s.add_argument("--provider", choices=list(NAMES), required=True)
    s.add_argument("--to", choices=["project", "shared"], required=True)
    s.add_argument("--project", default=".")
    s.add_argument("--file", default=".env.local", choices=PROJECT_FILES,
                   help="project env file to write (default .env.local)")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--from-file")
    g.add_argument("--prompt", action="store_true")
    s = sub.add_parser("where")
    s.add_argument("--project", default=".")
    a = ap.parse_args()
    return {"check": cmd_check, "run": cmd_run, "save": cmd_save, "where": cmd_where}[a.cmd_name](a)


if __name__ == "__main__":
    sys.exit(main())
