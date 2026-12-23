#!/usr/bin/env python3
"""Rebuild the AI Hub's generated tables from the live config, then write ai/llms.txt.

  python3 apps/Hub/tools/build_ai.py          # rewrite ai/index.html blocks + ai/llms.txt
  python3 apps/Hub/tools/build_ai.py --check  # exit 1 if either is stale or the page leaks

Prose in ai/index.html is hand-written; only <!-- gen:NAME --> ... <!-- /gen:NAME --> blocks are
replaced. The hub repo is public, so the output is refused if it names a server, repo or path.
"""
import glob
import html
import json
import os
import re
import sys
from html.parser import HTMLParser

HUB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(HUB))
HOME = os.path.expanduser("~")
PAGE = os.path.join(HUB, "ai", "index.html")
LLMS = os.path.join(HUB, "ai", "llms.txt")

LEAKS = [r"\b(?:\d{1,3}\.){3}\d{1,3}\b", r"/Users/", r"server\.conf", r"deploy\.sh", r"\brsync\b",
         r"SSH_KEY", r"REMOTE_ROOT", r"Bearer ", r"@gmail\.com", r"DevmondHume815", r"ConorHowell",
         r"Co-?Work[_ ]?Main",
         r"\b(?:gm-tools|champions-helper|portfolio-theme|health-helper|finance-helper|"
         r"kingdom-hearts-helper|controls-helper|wow-forever-helper|morrowind-quest-helper|"
         r"melee-helper|cyberpunk-helper|valheim-helper)\b"]
# What each guard does, in words a reader who has never seen the script can use. A guard missing here
# falls back to the first comment lines of its script.
HOOK_SUMMARY = {
    "app-scope.sh": "Keeps a session for one app from writing outside it.",
    "brief_guard.py": "Refuses a new research brief until the existing ones were checked.",
    "chrome-wake.sh": "Wakes the Chrome extension when it is not connected, and has Claude try again.",
    "compact-restore.sh": "Puts back the working state that compaction drops.",
    "dangerous-bash.sh": "Refuses destructive shell commands.",
    "handoff-reminder.sh": "Reminds Claude to write the handover before finishing.",
    "how-i-read-it.py": "After a longer message, asks Claude to list how it read it.",
    "instructions-loaded.sh": "Records which instruction files Claude received.",
    "no-cd-into-app.sh": "Refuses to move the whole session into one app's folder.",
    "no-manual-ship.sh": "Refuses a commit or push made by hand.",
    "no-shared-browser-for-agents.sh": "Keeps subagents out of the shared browser.",
    "pgrep-self.py": "Catches a process search that would match itself.",
    "piped-gate.py": "Refuses a commit, merge or push that trusts a piped command's result.",
    "pocketbase-serve.py": "Stops a test database from opening its setup page on the owner's screen.",
    "progress-cap.sh": "Speaks up when a handover file grows past its limit.",
    "research_first.py": "Asks for a look-up before building starts.",
    "session-cleanup.sh": "Clears up when the session ends.",
    "session-context.sh": "Hands Claude the project's handover file and the shipping routine.",
    "skill-drift.sh": "Warns when a skill no longer matches its source.",
    "spend.py": "Keeps unattended runs from eating the weekly limit.",
    "stop-work.py": "When the owner says stop, has Claude stop everything and prove it.",
    "subagent-guard.sh": "Refuses a subagent started without a type.",
    "task-claim.py": "Keeps two sessions off the same task.",
    "use-the-tool.py": "Refuses a new script where one of our tools already does the job.",
    "zsh-split.py": "Catches a shell variable that would be passed as one word.",
}
# When a guard runs, in the order a session meets them.
MOMENTS = [("A session opens", ("SessionStart", "InstructionsLoaded")), ("You send a message", ("UserPromptSubmit",)),
           ("Before a tool runs", ("PreToolUse",)), ("After a tool runs", ("PostToolUse", "PostToolUseFailure")),
           ("Claude stops", ("Stop", "SubagentStop")), ("The session closes", ("SessionEnd",))]
TOOL_WORDS = [("mcp__playwright", "the shared browser"), ("mcp__claude-in-chrome", "Chrome"), ("compact", "after compaction")]
# Descriptions written for Claude, or that name the private repo, said for a reader.
SKILL_SUMMARY = {
    "champ-build": "Builds, checks or improves a Pokémon Champions doubles team.",
    "champ-learn": "Turns a Pokémon Champions guide into sourced notes for its app.",
    "deploy-check": "Audits how one project goes live: its scripts, what they leave out, where they send it.",
    "game-start": "Sets up a new game or a major game system: research, references and a self-check first.",
    "new-game": "Adds a new game guide, from research and mockup to the finished page.",
    "new-project": "Starts a project from the template, with its checks and guards in place.",
    "persona-builder": "Picks the experts a job needs and how they should work together.",
    "prompt-engineer": "Writes a prompt, or tunes our standing setup, by asking questions first.",
    "reference-check": "Sets our version beside the original, runs the same jobs in both, lists the differences.",
    "research": "Runs the whole research process, from what we know to a checked report.",
    "security-check": "Audits one hosted project for the common web security faults.",
    "ship-review": "Reviews a change before it goes live and answers approve or flag.",
    "stop-work": "Stops everything the session started and proves it.",
    "ui-check": "Opens anything a person will look at and walks its empty, loading, error and overfull states.",
}


def esc(s):
    return html.escape(str(s), quote=False)


def code(s):
    return f"<code>{esc(s)}</code>"


def table(head, rows):
    th = "".join(f"<th>{h}</th>" for h in head)
    body = "\n".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="tbl"><table>\n<thead><tr>{th}</tr></thead>\n<tbody>\n{body}\n</tbody></table></div>'


def summary(text, limit=150):
    text = " ".join(text.split())
    m = re.search(r"(?<=[a-z\)`'\"])\.\s", text)
    if m:
        text = text[:m.start() + 1]
    if len(text) > limit and " — " in text:
        text = text.split(" — ")[0] + "."
    return text


def frontmatter(path):
    """Top-level `key: value` pairs, folding indented continuation lines (Claude Code is not strict YAML)."""
    with open(path, encoding="utf-8") as fh:
        parts = fh.read().split("---", 2)
    out, key = {}, None
    for line in (parts[1] if len(parts) == 3 else "").splitlines():
        m = re.match(r"([\w-]+):\s*(.*)$", line)
        if m and not line[0].isspace():
            key, val = m.group(1), m.group(2).strip()
            out[key] = "" if val in (">", "|", ">-", "|-") else val.strip("'\"")
        elif key and line.strip() and not line.strip().startswith("- "):
            out[key] = (out[key] + " " + line.strip()).strip()
    return out


def load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return {}


USER = load_json(os.path.join(HOME, ".claude", "settings.json"))
PROJECT = load_json(os.path.join(REPO, ".claude", "settings.json"))


def gen_settings():
    plugins = ", ".join(k.split("@")[0] for k, v in (USER.get("enabledPlugins") or {}).items() if v)
    window = USER.get("autoCompactWindow")
    rows = [
        ("Model", code(USER.get("model", "(default)")), "Picked at the start of a session."),
        ("Effort", code(USER.get("effortLevel", "(default)")), "For the main session. Each subagent sets its own."),
        ("Compaction", code(f"{window:,} tokens") if window else "(default)",
         "The conversation is summed up a little before it reaches this size."),
        ("Output style", code(USER.get("outputStyle", "(default)")), "Claude explains its choices as it works."),
        ("Worktree base", code((USER.get("worktree") or {}).get("baseRef", "(default)")),
         "A worktree starts from the last local commit."),
        ("Plugins", esc(plugins or "none"), "Switched on for every session."),
    ]
    return table(["Setting", "Value", "Why"], rows)


def gen_skills():
    rows = []
    for path in sorted(glob.glob(os.path.join(REPO, ".agents", "skills", "*", "SKILL.md"))):
        fm = frontmatter(path)
        name = fm.get("name", os.path.basename(os.path.dirname(path)))
        rows.append((code("/" + name), esc(SKILL_SUMMARY.get(name) or summary(fm.get("description", "")))))
    return table(["Skill", "Does"], rows)


def gen_agents():
    rows = []
    for path in sorted(glob.glob(os.path.join(REPO, ".claude", "agents", "*.md"))):
        fm = frontmatter(path)
        rows.append((code(fm.get("name")), code(fm.get("model", "inherit")), esc(fm.get("effort", "inherit")),
                     esc(summary(fm.get("description", "")))))
    return table(["Agent", "Model", "Effort", "Does"], rows)


def hook_summary(command):
    m = re.search(r'"systemMessage":\s*"([^"]+)"', command)
    if m:
        return "inline", "Warns: " + summary(m.group(1))
    script = next((w for w in command.split() if w.endswith((".sh", ".py"))), "")
    name = os.path.basename(script)
    if name in HOOK_SUMMARY:
        return name, HOOK_SUMMARY[name]
    try:
        with open(script.replace("~", HOME), encoding="utf-8") as fh:
            lines = fh.read().splitlines()[1:6]
    except OSError:
        return "inline", "Runs " + " ".join(command.split()[:3])
    header = []
    for l in lines:
        if not (l.startswith("#") or l.startswith('"""') or header and header[0].startswith('"""')) or not l.strip("#").strip():
            break
        header.append(l)
    text = " ".join(l.strip().lstrip("#").strip().strip('"') for l in header).strip()
    text = re.sub(r"^[\w ]*?(?:hook)?(?:\s*\([^)]*\))?\s*(?:hook)?\s*[—:-]\s+", "", text, count=1)
    return name, summary(text[0].upper() + text[1:] if text else "")


def tools(matcher):
    """`Edit|Write|NotebookEdit` as words. A long list or `*` is every tool."""
    if not matcher:
        return ""
    for key, words in TOOL_WORDS:
        if matcher.startswith(key):
            return words
    names = [n for n in matcher.split("|") if n not in ("Task", "NotebookEdit")]
    if matcher == "*" or len(names) > 5:
        return "every tool"
    return ", ".join({"Bash": "shell commands", "Edit": "edits", "Write": "new files", "Agent": "subagents"}.get(n, n) for n in names)


def gen_hooks():
    known = {e for _, events in MOMENTS for e in events}
    found = {}
    for cfg in (USER, PROJECT):
        for event, matchers in (cfg.get("hooks") or {}).items():
            for m in matchers:
                for h in m.get("hooks", []):
                    name, does = hook_summary(h.get("command", ""))
                    row = (name, does, tools(m.get("matcher")), h.get("onFailure") == "block")
                    rows = found.setdefault(event if event in known else "other", [])
                    if row not in rows and not any(r[0] == name and name != "inline" and r[1] == does and r[2] == row[2] for r in rows):
                        rows.append(row)
    out = []
    for label, events in MOMENTS + [("At other moments", ("other",))]:
        rows = list(dict.fromkeys(r for e in events for r in found.get(e, [])))
        if not rows:
            continue
        rows.sort(key=lambda r: not r[3])
        dots = "".join('<i class="hard"></i>' if r[3] else "<i></i>" for r in rows)
        items = "\n".join(f'<li{" class=" + chr(34) + "hard" + chr(34) if hard else ""}><b hidden>{esc(label)}: </b>{esc(does)}'
                          f' <small>{esc(name)}{" · " + esc(on) if on else ""}</small></li>' for name, does, on, hard in rows)
        out.append(f'<details class="moment" name="moment"><summary><b>{label}</b> <span class="dots" aria-hidden="true">{dots}</span> '
                   f'<span class="n">{len(rows)}</span></summary>\n<ul>\n{items}\n</ul></details>')
    return "\n".join(out)


def gen_mcp():
    rows = []
    servers = [("user", load_json(os.path.join(HOME, ".claude.json")).get("mcpServers") or {}),
               ("project", load_json(os.path.join(REPO, ".mcp.json")).get("mcpServers") or {})]
    for scope, cfg in servers:
        for name, s in cfg.items():
            if s.get("type") in ("http", "sse"):
                pin = "remote"
            else:
                pkg = next((a for a in s.get("args", []) if "@" in a.lstrip("@")), "")
                ver = pkg.rsplit("@", 1)[-1] if pkg else ""
                pin = "⚠ @latest (unpinned)" if ver == "latest" else (code(ver) if ver else "")
            rows.append((code(name), scope, pin))
    return table(["Server", "Scope", "Version"], rows)


def gen_rules():
    rows = []
    for path in sorted(glob.glob(os.path.join(HOME, ".claude", "rules", "*.md"))):
        with open(path, encoding="utf-8") as fh:
            title = next((l.lstrip("# ").strip() for l in fh if l.startswith("# ")), "")
        rows.append((code(os.path.basename(path)), esc(title)))
    return table(["Rule file", "Covers"], rows)


GENERATORS = {"settings": gen_settings, "skills": gen_skills, "agents": gen_agents,
              "hooks": gen_hooks, "mcp": gen_mcp, "rules": gen_rules}


class Text(HTMLParser):
    BLOCK = {"p", "li", "tr", "h1", "h2", "h3", "h4", "div", "pre", "section", "br", "summary", "figcaption", "small"}

    def __init__(self):
        super().__init__()
        self.out, self.skip, self.on, self.gen_open = [], 0, False, False

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            self.on = True
        if tag in ("script", "style", "nav") or ("class", "gen") in attrs:
            self.skip += 1
            self.gen_open = tag == "span"
        if not self.on:
            return
        if tag in self.BLOCK:
            self.out.append("\n")
        if tag in ("h2", "h3"):
            self.out.append("#" * int(tag[1]) + " ")
        elif tag == "li":
            self.out.append("- ")
        elif tag in ("td", "th"):
            self.out.append(" | ")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "nav") or tag == "span" and self.gen_open:
            self.skip -= 1
            self.gen_open = False
        if tag == "main":
            self.on = False

    def handle_data(self, data):
        if self.on and not self.skip:
            self.out.append(re.sub(r"\s+", " ", data))


def to_text(page):
    p = Text()
    p.feed(page)
    lines = [re.sub(r"\s+", " ", l).strip().lstrip("| ").strip() for l in "".join(p.out).splitlines()]
    body = "\n".join(l for l in lines if l)
    body = re.sub(r"\n(#+ )", r"\n\n\1", body)
    return ("# AI Hub — llms.txt\n# Plain-text copy of index.html, written by build_ai.py. Edit the page, not this.\n\n"
            + body + "\n")


def build(page):
    for name, fn in GENERATORS.items():
        pat = re.compile(rf"(<!-- gen:{name} -->\n).*?(<!-- /gen:{name} -->)", re.S)
        if not pat.search(page):
            sys.exit(f"build_ai: marker gen:{name} missing from {PAGE}")
        page = pat.sub(lambda m: m.group(1) + fn() + "\n" + m.group(2), page)
    return page


def main():
    with open(PAGE, encoding="utf-8") as fh:
        old = fh.read()
    page = build(old)
    text = to_text(page)
    public = [("index.html", page), ("llms.txt", text)] + [
        (os.path.relpath(f, HUB), open(f, encoding="utf-8").read())
        for f in sorted(glob.glob(os.path.join(HUB, "ai", "files", "*")))]
    leaks = [(f, p) for f, body in public for p in LEAKS if re.search(p, body)]
    for f, p in leaks:
        print(f"LEAK {f}: matches {p}")
    old_text = open(LLMS, encoding="utf-8").read() if os.path.exists(LLMS) else ""
    stale = page != old or text != old_text
    if "--check" in sys.argv:
        if stale:
            print("STALE: run python3 apps/Hub/tools/build_ai.py")
        sys.exit(1 if stale or leaks else 0)
    if leaks:
        sys.exit("build_ai: refusing to write a page that leaks (see above)")
    with open(PAGE, "w", encoding="utf-8") as fh:
        fh.write(page)
    with open(LLMS, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"build_ai: {'updated' if stale else 'unchanged'} ai/index.html + ai/llms.txt")


if __name__ == "__main__":
    main()
