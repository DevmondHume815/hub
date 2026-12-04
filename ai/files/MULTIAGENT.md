# Multiagent Workflow — Decision Guide

Reference for Claude Code sessions. Use the simplest level that works. Higher = more cost.

---

## The Complexity Ladder

| Level | Use when | Tools |
|-------|----------|-------|
| 1. Main thread | Single known-path read, quick answer, coordinating subagents | inline |
| 2. Skills | Repeatable workflows, slash commands | `/ship-review`, `/prompt-engineer` |
| 3. Subagents | Locate code, 1-2 file edits, diff review | native `investigator`, `reviewer`, `security-reviewer`; `general-purpose` for scoped edits |
| 4. Worktree agents | Bulk mechanical edits across many files; work beside another session in the same repo | `general-purpose` (worktree isolation) |
| 5. Dynamic workflows | 5+ independent parallel tasks, each discrete | `/workflows` |

**Rule:** Default to ONE session plus subagents for verbose reads. Design and edits stay in that session, multi-file ones included; delegate reading, searching, bulk mechanical edits and bulky output. To raise quality, first tell the one agent how to check its work: in the one controlled coding test, subagents added 1-5 points at up to 3.8x the cost, and that one sentence recovered most of the gain. Multi-agent work costs about 15× the tokens of chat, and Anthropic's widely cited multi-agent win was a research eval, so parallel agents are for research, review and competing-hypothesis debugging, not coding throughput. Two agents whose scopes touch the same file is a lost-update bug.

---

## Native Subagent Definitions (`.claude/agents/`)

Claude Code supports reusable subagent blueprints stored as `.claude/agents/<name>.md` files. These differ from skills (slash commands) in three key ways:

| | Skills (`.agents/skills/`) | Native agents (`.claude/agents/`) |
|---|---|---|
| Invoked by | Slash command | Claude delegates automatically OR by name |
| Runs in | Main context | Isolated context window |
| Tool restriction | No | Yes — per-agent allowlist |
| Model control | No | Yes — route cheap tasks to Haiku |
| Context impact | Floods main thread | Output stays isolated |

Native agent definitions are the recommended primary delegation system. They combine model routing (cheap models for searches) with compressed output instructions in the agent body — you get both cost routing and small tool-result payloads. Built-in `Explore` and `general-purpose` are the fallback when no native agent fits.

### How to define an agent

```markdown
---
name: investigator
description: When to use this agent — Claude reads this to decide when to route tasks here.
tools:
  - Read
  - Grep
  - Bash
model: haiku
---

Agent system prompt goes here.
```

### Model + effort routing guide

Route both the model AND the effort level. Effort affects all tokens incl tool-call count — set it per agent in frontmatter (`effort: low|medium|high`), which overrides the session level while that agent runs. Keep the main thread at `high`; spend less only at the edges.

| Task type | Model | Effort |
|-----------|-------|--------|
| Search, grep, read-only investigation | `haiku` | low |
| Code review, implementation, reasoning | `sonnet` | medium |
| Security review, architecture, complex synthesis | `sonnet` | high |

Use the short alias (`opus`, `sonnet`, `haiku`) rather than a pinned full ID — an alias tracks the newest model in its tier and can't silently go stale.

Rule of thumb: pure locate/search = low; scoped build or diff review = medium; vuln-finding, architecture, anything where a miss is expensive = high. Never set a security reviewer to low.

### Recommended agent types

| Agent | Scope | Tools | Model | Effort |
|-------|-------|-------|-------|--------|
| `investigator` | Read-only code location | Read, Grep, Bash | Haiku | low |
| `reviewer` | Adversarial diff review | Read, Grep, Bash | Sonnet | medium |
| `security-reviewer` | OWASP / auth / access control | Read, Grep, Bash | Sonnet | high |
| `<project>-specialist` | Project-specific context + build | Read, Edit, Write, Bash, Grep | Sonnet | medium |

Place agents for every project in `~/.claude/agents/`; project-specific agents in `<ProjectDir>/.claude/agents/`.

### Main-thread defaults
`effortLevel: high` + `model: opus`. Lowering main-thread effort to "save tokens" backfires: at low/medium the model scopes to the literal ask → shallow first pass → rework → higher total spend. Use `ultrathink` in a prompt for a one-off deep turn without raising the session level.

---

## Level Decision Triggers

**→ investigator** (never inline grep):
- "where is X defined / what calls Y / list uses of Z"
- any search touching more than one file
- context is already mid-session or heavy

**→ `general-purpose`, no worktree** (path already known):
- ≤2 files, exact path already known
- mechanical change: rename, config tweak, single function rewrite

**→ reviewer / security-reviewer** (never inline review):
- reviewing any diff before ship
- auditing a file for bugs or issues
- security-reviewer specifically before shipping auth or input-handling changes

**→ general-purpose worktree**:
- bulk mechanical edits across many files
- work that must run beside another session editing the same repo

**→ dynamic workflow** (not worktree):
- task splits into 5+ independent, non-overlapping pieces
- all pieces can run truly in parallel with no shared state
- explicit user ask: "set up a dynamic workflow to..."

**→ never dynamic workflow**:
- sequential work (use `/goal` instead)
- anything you're not sure decomposes cleanly
- cost matters more than speed on this task

---

## Dynamic Workflow Invocation

**Trigger phrase** (say this to Claude to initiate):
```
Set me up a dynamic workflow to [task description]
```

**Check active or historical workflows:**
```
/workflows
```

**Save location:** Claude defaults to a system directory. Always specify your project folder explicitly:
```
Save the workflow file to /path/to/project/workflows/
```

**vs `/goal`:** `/goal` sets a goal for Claude to work toward; the condition is re-checked every turn by a separate evaluator. Reach for it instead of a dynamic workflow when the work is sequential rather than a set of independent parallel pieces.

**Cost reality:** Dynamic workflows are the most expensive pattern. One poorly-scoped workflow session can consume half a monthly API budget. Confirm with user before initiating.

**Opting in:** including the keyword `ultracode` in a prompt is an explicit opt-in that authorises multi-agent orchestration for that turn — a workflow can then spawn many agents without asking again. Treat it as a spending decision, not a style preference.

---

## Token-Saving Rules

Apply these at every level.

### CLAUDE.md files
- Aim to keep under ~200 lines. Pointers to skill files, not content.
- No code examples inline — reference file paths instead.
- `.claudeignore`: exclude `node_modules/`, `.next/`, `dist/`, `build/`, `*.lock`

### Prompts
- Always include: file path, line number, function name, exact symptom
- Never include: conversational framing, background the agent already has, vague task descriptions
- Group related questions into one message — each round-trip costs a full context read

### Context management
- `/clear` when switching to an unrelated task — it costs nothing
- `/rewind` to abandon a path that went wrong — that prefix is still cached
- `/compact` only when one long task actually overflows the window. Not on a schedule, not at a fixed percentage — generating the summary costs money. Our compaction knob is one setting, `autoCompactWindow`; see the AI Hub's "Context & cost" section
- Set effort at session START, not mid-task — effort is part of the cache key, so `/effort` mid-session recomputes the whole conversation. For mechanical work, delegate to a subagent with `effort: low` in its frontmatter instead.
- `/context` to audit what's eating your window if sessions feel heavy

### Subagents
- Any task producing more than one screenful of output → subagent (keeps verbose output out of main context)
- Delegate for volume, not trivia: a subagent gets no cache hit on its first call and uses a 5-minute cache
- Parallel investigator calls in one message: 2-3 on different angles simultaneously

### Cache
- Prompt cache TTL is **1 hour on a Claude subscription** (requested automatically); 5 minutes on an API key or cloud provider, or once you're past plan limits on usage credits. Normal breaks are fine
- Don't restart a session mid-task unless you compact first

### Session memory
- End of session: write checkpoint to `docs/progress.md`
- Start of session: load `@CLAUDE.md` + `@docs/progress.md` only — nothing else until needed

---

## Token Budget Awareness

An agent picking up a workflow should check context pressure and adapt:

**Light (early session):**
- Single known-path file reads OK inline
- Everything else → subagent

**Heavy (mid/late session):**
- All reads → subagent
- Prefer a `general-purpose` agent over inline edits (smaller tool results)
- Finish current atomic task cleanly; don't start the next one

**Near limit:**
- `/compact` now — this is the case it exists for
- Complete only the current atomic task
- Write checkpoint to `docs/progress.md`
- Surface to user — don't attempt another task

---

## Worktree Agents

**Where a worktree branches from.** By default a worktree agent branches from `origin/main`, the last
**pushed** commit: with unpushed commits on `main` its diff reads as deletions of your own work, and
merging it reverts them. Set `"worktree": {"baseRef": "head"}` in `~/.claude/settings.json` and it
branches from local `HEAD` instead (proved 2026-11-04 with two runs on a repo with an unpushed commit:
both carried it; a control without the setting did not). Unpushed commits then come along;
**uncommitted edits still do not**, so commit what the agent needs first.

**Merging back:** `git diff main..worktree-<name> --stat` first; unexpected `-` lines on source files
mean a stale base, so do not merge. Then `git merge --squash worktree-<name>` and ship through your
ship script: a plain merge leaves nothing staged, and the ship script would push it without the
pre-ship review. Syntax-check every modified file (`node --check`, `python -m py_compile`, `bash -n`):
a stale base plus a symbol already on `main` produces a duplicate declaration no merge conflict warns about.

**Deploy ownership:** agents edit and report; the main thread ships, never the agent, because
agent-initiated deploys skip the pre-ship review and can double-deploy. Every agent ends with a
**Shipping Status block** (committed, pushed, deployed, ship script used) that the main thread reads
to decide the next action. Never assume a merge happened.

### Long-running agent tasks — spec-file pattern

Subagents have no checkpoint/resume — if one dies at a session limit mid-task, all in-context work is lost. Pattern:

1. Write the full task spec to a file on disk before launching.
2. Instruct the agent to read the spec and checkpoint progress (files changed, step reached) to disk as it works.
3. On death, relaunch a fresh agent pointing at the same spec — it resumes from the checkpoint, zero loss.

**Background permission gotcha:** background subagents auto-deny any permission prompt — they fail silently on un-allowlisted network/write calls. Run permission-needing agents in the foreground, or pre-grant the needed tools in the project settings allowlist before launching in background.

---

## Chaining Patterns

**Locate → fix → verify** (most common):
1. `investigator` returns site list
2. Main thread picks 1-2 sites → `general-purpose` (no worktree)
3. `reviewer` audits the diff

**Parallel scout** (broad investigation):
Spawn 2-3 `investigator` calls in one message (defs vs callers vs tests). Aggregate in main thread.

**Single-shot edit** (path already known):
Skip investigator. Hand `path:line` directly to `general-purpose`.

**Plan → build → ship**:
1. Main thread plans (or `/prompt-engineer` for complex prompts)
2. `general-purpose` worktree agent builds
3. `reviewer` reviews diff
4. `<your-publish-script> <project> "message"` ships


---

## Agent Teams

Agent Teams allow multiple subagents to work in parallel with shared coordination. Enable with:

```json
{ "env": { "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1" } }
```
in `.claude/settings.json`.

Agent teams use roughly 7x the tokens of a standard session **when teammates run in plan mode** (each teammate has its own context window), and are disabled by default.

### When to use

| Pattern | When |
|---------|------|
| **Parallel review** | 3 reviewers (security, performance, tests) audit the same diff simultaneously |
| **Competing hypotheses** | Multiple agents test different bug theories independently |
| **Cross-layer feature** | Frontend agent + backend agent + test-writer agent work in parallel |
| **Worktree agent** | One domain, sequential work — use this instead |

**Decision rule:** Use agent teams when work has ≥2 independent domains that benefit from cross-agent communication. Use worktree agents when work is sequential or touches only one domain.

### Parallel review pattern (most common)

Spawn 3 reviewer subagents in one message, each with a different lens:

1. **Security reviewer** — OWASP, auth, injection
2. **Logic reviewer** — correctness, edge cases, regression risk
3. **Test reviewer** — test coverage gaps, assertions that could fail silently

Aggregate findings in main thread before shipping.

### Cost reality

Agent teams multiply token usage. A 3-agent parallel review costs ~3x a single review. Use when the risk of a missed bug exceeds the cost. Skip for low-risk mechanical changes.

---

## Managed Agents API (building AI products)

For applications built with the Anthropic SDK — not for Claude Code sessions.

**Architecture:**
- Coordinator (Opus) orchestrates; specialist agents (Sonnet/Haiku) execute
- Shared filesystem + vault credentials; isolated context per thread

**Model routing:**
- Planning, architecture, synthesis → Opus
- Execution, edits, tool calls → Sonnet
- Simple lookups, search, classification → Haiku

**Patterns:**
- **Parallelization:** fan out independent subtasks, coordinator synthesizes
- **Specialization:** domain-scoped agents (security, docs, test-writer) with only needed tools
- **Escalation:** route hard subtasks to a more capable model mid-session

**MCP scoping:** Each agent declares only the servers it needs. Session-level `vault_ids` supply credentials to all threads automatically. Tool permission events bubble up to the primary thread — handle them there.

**Thread management:** Archive idle threads when done to free capacity against the concurrent-thread limit. Interrupt before archiving if thread isn't idle.

---

## Quick Reference

```
Task type                     → Level
─────────────────────────────────────
Single known file              → inline
Find where X is defined        → investigator agent
Find code (multi-file)         → investigator agent
Fix 1-2 files (path known)    → general-purpose (no worktree)
Review a diff (fresh context)  → reviewer agent
Security audit                 → security-reviewer agent
Project-specific build         → <project>-specialist agent
bulk edits / parallel session  → worktree agent
5+ parallel independent tasks  → dynamic workflow
Design a prompt                → /prompt-engineer
Pre-ship review                → /ship-review
Build an AI product            → Managed Agents API
```
