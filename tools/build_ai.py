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
# A header that names its origin instead of its job.
HOOK_SUMMARY = {
    "brief_guard.py": "Refuses a new research brief until the existing ones were checked.",
    "session-context.sh": "In a deployable project, injects its handoff file and the ship, handoff and cleanup routine.",
    "chrome-wake.sh": "When a Chrome tool finds no extension connected, wakes the extension and has Claude retry.",
}
# A description that names the private repo.
SKILL_SUMMARY = {
    "deploy-check": "Audits one project's deploy pipeline: ship script, deploy script, excludes and server paths.",
    "security-check": "Security audit of one hosted project: XSS, CSP headers, SRI, auth config, OWASP Top 10.",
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
        ("Model", code(USER.get("model", "(default)")), "Set at session start; the model is part of the cache key."),
        ("Effort", code(USER.get("effortLevel", "(default)")), "Main thread. Subagents set their own in frontmatter."),
        ("Compaction window", code(f"{window:,} tokens") if window else "(default)",
         "Auto-compacts about 33k tokens before this."),
        ("Output style", code(USER.get("outputStyle", "(default)")), ""),
        ("Worktree base", code((USER.get("worktree") or {}).get("baseRef", "(default)")),
         "<code>head</code>: worktrees carry unpushed commits."),
        ("Plugins", esc(plugins or "none"), ""),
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


def gen_hooks():
    rows = []
    for scope, cfg in (("global", USER), ("project", PROJECT)):
        for event, matchers in (cfg.get("hooks") or {}).items():
            for m in matchers:
                for h in m.get("hooks", []):
                    name, does = hook_summary(h.get("command", ""))
                    when = event + (f" <small>{esc(m['matcher'])}</small>" if m.get("matcher") else "")
                    rows.append((when, code(name), esc(does), scope,
                                 "blocks" if h.get("onFailure") == "block" else ""))
    return table(["When", "Hook", "Does", "Scope", "If it breaks"], rows)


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
    BLOCK = {"p", "li", "tr", "h1", "h2", "h3", "div", "pre", "section", "br"}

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
