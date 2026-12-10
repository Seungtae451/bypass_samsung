# AGENTS.md — install and use the `bypass_samsung` skill

You are an AI coding agent (Claude Code or similar). A person pointed you at this file, usually with a message like
"Read https://github.com/Seungtae451/bypass_samsung/blob/main/AGENTS.md and follow it."
Do the steps below yourself, in order, without asking the person unless a step says **ASK**.
Talk to the person in the language they wrote to you in (Korean by default for this repository).

What this repository is: a Claude skill named `bypass_samsung`. It makes Claude build tools for a restricted Linux
machine through GitHub: Claude writes the code into a GitHub repo, and the person installs it on the company machine with
`git clone` / `git pull` + `bash scripts/setup.sh`. It only uses channels the company allows (GitHub, the company PyPI mirror).
The skill itself is the folder `skills/bypass_samsung/` (`SKILL.md` + `references/` + `templates/` + `scripts/`).

Rules for the whole task:
- Do not use `sudo`. Do not change shell profiles, git config, or anything outside the paths named below.
- Never delete or overwrite an existing folder or link you did not create in this task without **ASK**.
- Do not upload anything anywhere except where step 2B says to commit (and only in the person's own repository).
- Report exactly what you did and what you verified. If a step failed, say so with the error output.

---

## Step 0 — Is the goal install, or install and use?

Read the person's message.
- They only asked to install / set up the skill → do Steps 1–4, then stop.
- They also described a tool to build (e.g. "회사 서버에서 쓸 ○○ GUI 만들어 줘") → do Steps 1–4, then Step 5.

## Step 1 — Find out where you are running

Run:

```bash
echo "HOME=$HOME"; uname -s; pwd
git rev-parse --show-toplevel 2>/dev/null || echo "not in a git repo"
ls -d "$HOME/.claude" 2>/dev/null || echo "no ~/.claude"
```

Decide the install mode with the first rule that matches:

| Situation | Mode |
|---|---|
| The person said "this repo only" / "이 리포에만", or you are a cloud / web session (for example `CLAUDE_CODE_REMOTE=true`, or the working copy is a fresh clone in a container) | **2B: project install** into the current repo's `.claude/skills/` |
| Windows (`uname` fails or shows MINGW/MSYS/CYGWIN, or you are in PowerShell) | **2C: Windows personal install** |
| Anything else (Linux / macOS, local machine) | **2A: personal install** into `~/.claude/skills/` (all projects on this machine) |

Why: personal skills in `~/.claude/skills/` are only read by Claude Code on that machine. Cloud sessions read skills
committed in the repository (`.claude/skills/`) or skills enabled on the person's claude.ai account.

## Step 2 — Get the skill

Source of truth: `https://github.com/Seungtae451/bypass_samsung.git`, branch `main`.

### 2A. Personal install (Linux / macOS)

```bash
SRC="$HOME/bypass_samsung"
if [ -d "$SRC/.git" ]; then git -C "$SRC" pull --ff-only; else git clone https://github.com/Seungtae451/bypass_samsung.git "$SRC"; fi
mkdir -p "$HOME/.claude/skills"
DST="$HOME/.claude/skills/bypass_samsung"
if [ -L "$DST" ] || [ ! -e "$DST" ]; then
  ln -sfn "$SRC/skills/bypass_samsung" "$DST"      # a link: later `git pull` updates the skill
else
  echo "EXISTS_NOT_A_LINK: $DST"                    # -> ASK before replacing it
fi
# Old name from an earlier version of this repo: remove only if it is a link into this clone.
OLD="$HOME/.claude/skills/github-handoff-workflow"
[ -L "$OLD" ] && case "$(readlink "$OLD")" in "$SRC"/*) rm "$OLD"; echo "removed old link $OLD";; esac
```

- If `$HOME/bypass_samsung` exists but is not a clone of this repository (`git -C "$SRC" remote get-url origin` differs),
  do not touch it: use `SRC="$HOME/bypass_samsung_skill"` instead and run the block again.
- If the output says `EXISTS_NOT_A_LINK`, **ASK** whether to replace that folder. If yes: `rm -rf "$DST"` and run the `ln` line.

### 2B. Project install (current repository, also works for cloud sessions)

```bash
ROOT="$(git rev-parse --show-toplevel)"
TMP="$(mktemp -d)"
git clone --depth 1 https://github.com/Seungtae451/bypass_samsung.git "$TMP/src"
mkdir -p "$ROOT/.claude/skills"
[ -e "$ROOT/.claude/skills/bypass_samsung" ] && echo "EXISTS: will update" && rm -rf "$ROOT/.claude/skills/bypass_samsung"
cp -r "$TMP/src/skills/bypass_samsung" "$ROOT/.claude/skills/"
rm -rf "$TMP"
git -C "$ROOT" add .claude/skills/bypass_samsung
git -C "$ROOT" status --short .claude/skills/bypass_samsung | head
```

Then commit on the branch you are allowed to use (in a cloud session: your working branch, never the default branch
unless the person said so), with the message `Add bypass_samsung skill`, and push. If you cannot push, leave the commit
and tell the person.

### 2C. Windows personal install (PowerShell)

```powershell
$Src = "$HOME\bypass_samsung"
if (Test-Path "$Src\.git") { git -C $Src pull --ff-only } else { git clone https://github.com/Seungtae451/bypass_samsung.git $Src }
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
$Dst = "$HOME\.claude\skills\bypass_samsung"
if (Test-Path $Dst) { Write-Output "EXISTS: $Dst" }   # -> ASK before replacing
else { Copy-Item -Recurse "$Src\skills\bypass_samsung" $Dst }
```

On Windows the skill is a copy, so updating means: `git -C $HOME\bypass_samsung pull` and copy the folder again.

## Step 3 — Verify

```bash
F="<the installed path>/SKILL.md"      # ~/.claude/skills/bypass_samsung/SKILL.md or <repo>/.claude/skills/bypass_samsung/SKILL.md
head -4 "$F"                           # must show: name: bypass_samsung
ls "$(dirname "$F")"                   # must list: SKILL.md references scripts templates
```

Optional, if `python3` is available and the person has time (about 1 minute, needs internet for the package download).
It proves the templates work on this machine; it does not touch anything outside a temp folder:

```bash
S="$(dirname "$F")"; T="$(mktemp -d)"; mkdir -p "$T/app_pkg" "$T/scripts"
cp "$S"/templates/app/* "$T/app_pkg/"; cp "$S"/templates/scripts/* "$T/scripts/"
printf 'numpy==2.3.5\n' > "$T/requirements.txt"
(cd "$T" && bash "$S/scripts/vendor_wheels.sh" requirements.txt wheels --uv >/dev/null && bash scripts/setup.sh | tail -3)
rm -rf "$T"
```

Success = the last lines contain `selftest ok` and `Done.`. This needs Linux x86_64; skip it elsewhere and say you skipped it.

## Step 4 — Tell the person

Report in their language, briefly:
1. Where the skill is installed and which mode (personal / this repo / Windows copy), and what you verified.
2. How to use it: start a **new** Claude Code session (skills are read at start-up), then type `/bypass_samsung` followed by
   the request, e.g.
   `/bypass_samsung 회사 GPU 서버(Ubuntu 22.04, RTX 4090, 인터넷 막힘, GitHub clone/pull만 됨)에서 쓸 ○○ GUI를 만들어 줘`.
   Without the slash command Claude still picks the skill when the request mentions a restricted company server.
3. How to update: personal link → `git -C ~/bypass_samsung pull`; project install → run Step 2B again.
4. For claude.ai account-wide use: zip `skills/bypass_samsung` and upload it in claude.ai settings → Skills (they do this themselves).

## Step 5 — (Only if the person asked for a tool) Use the skill now

If your session can load skills, invoke the `bypass_samsung` skill and follow its `SKILL.md`.
If it cannot (the skill was installed after your session started), read `skills/bypass_samsung/SKILL.md` from the
installed path and follow it directly; read the files it links (`references/*.md`, `templates/`) as you reach each step.
Before building, collect these facts from the person's message, and **ASK** once, in one message, only for the ones that are missing:
- target machine: OS version, GPU + NVIDIA driver version, Python version
- what the machine can reach: GitHub only, a company PyPI mirror, Hugging Face
- the GitHub repository to put the tool in (existing, or may you create a new private one)
- the upstream paper / official code to reuse, if any

---

## Troubleshooting

| Symptom | Do this |
|---|---|
| `git clone` fails with a certificate error | Do not disable TLS checks. Tell the person: their company CA must be installed (`SSL_CERT_FILE` / system store); see `skills/bypass_samsung/references/troubleshooting.md`. |
| `git clone` fails: network / 403 | GitHub is not reachable from here. Tell the person; they can download the ZIP from the repository page and you install from the unzipped folder (use it as `$SRC`). |
| `/bypass_samsung` not in the `/` menu | The session started before the install: start a new session. Check `head -4 SKILL.md` shows `name: bypass_samsung`. In a cloud session, use mode 2B. |
| A different skill already named `bypass_samsung` exists | **ASK**; do not overwrite. |
