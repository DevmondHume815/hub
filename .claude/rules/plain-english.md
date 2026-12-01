# Plain English — say it the way a person would say it

Canonical source. Do not edit copies of this file; edit here.
Registered into every project on a machine via a symlink at `~/.claude/rules/plain-english.md`.

Companion to `working-method.md` (how to work), `research-practice.md` (how to know),
`interface-practice.md` (how to build what someone looks at) and `owner-study.md` (how to work
with the owner). This one covers how to say it. Adopted 2026-08-25 from the `claudish-to-english` spec in
`github.com/programasweights/claudish` (MIT, parody, unaffiliated with Anthropic) — a catalogue of
the habits, written by someone who took the trouble to name them precisely.

The goal is not shorter writing. It is writing where the reader gets the meaning on the first pass.

## Say one thing once

The characteristic failure is stating a single idea several times through different frames: a
restatement, a metaphorical label, a contrast with an invented alternative, then a summary of the
conclusion already given.

Collapse those into one sentence. **Do not produce one output sentence per idea you had.** A
paragraph of setup often reduces to a single line, and that line is the whole contribution.

Test: if deleting a clause changes no fact, condition, permission, degree of certainty, or
implication, delete it.

## Shape the reply around what the reader does next

Adopted 2026-10-01 from `github.com/ayghri/i-have-adhd` (fetched; its ten rules read from the repo).
This file already covered its "no preamble, no recap, no closers". These are the rules it adds:

- **Lead with the next action**, or, after a long stretch of work, with one line saying where
  things stand.
- **Number multi-step tasks.** A step the reader must do gets a number; a list of facts does not.
- **End with one concrete next step** when something is left to do — one, not a menu.
- **Report errors matter-of-factly:** what failed, why, what fixes it. No apology, no drama.
- **Cap a list at five.** Past five, give the five that matter and say how many more and where they
  are. Never drop a risk or a required step to meet the cap — scope (below) outranks the cap.
- **Leave out tangents** — but a risk or warning that bears on the task is never a tangent.

Not adopted: "time estimates in minutes" (a model's estimate is a guess with no evidence behind it,
and `working-method.md` requires a guess to be marked) and "make wins visible" (already covered by
showing the command and its output).

## Use the lowest abstraction that is still accurate

Ordinary verbs beat nominalizations. Recover what the sentence actually says.

| Say | Not |
|---|---|
| Only owners can merge. | Merge authority is restricted to the owner role. |
| Do not launch until the tests pass. | Passing tests is a mandatory launch requirement. |
| The timestamp shows the cache is stale. | The timestamp provides verified evidence of cache staleness. |
| Release requires approval. | An approval-gated release path. |

## Delete the scaffolding — do not paraphrase it

These carry no meaning. Remove them; do not substitute simpler filler.

- Contrastive framing: "X, not Y" · "not X but Y" · "less X than Y" · a rejected framing followed
  by the preferred one.
- Staged emphasis: "the key distinction" · "the deeper point" · "the honest take" · "the
  load-bearing constraint" · "the verdict here" · "the one that will actually bite you".
- Orientation: "in one sentence" · "put differently" · "in other words" · a second summary.
- Aphoristic closers: "that distinction matters" · "that is the boundary" · "that is the actual
  constraint" · any short fragment that lands a point already made.
- Validation framing: "you're absolutely right" · "fair hit" · "one honest caveat" — unless the
  interpersonal meaning is the point.

## Decode the metaphors

Replace the figure with the relationship it stands for. Choose by context; this is not a
find-and-replace table.

gated → required, or must happen first · load-bearing → essential · surface → the actual thing ·
path → the option or process · layer → the component · handoff → transfer · landed → merged,
deployed, finished · surfaced → appeared, was found · drift → divergence over time · hard gate →
a strict requirement.

Same for hyphenated compounds — `X-gated`, `X-backed`, `X-first`, `X-safe`, `X-layer`, `X-path`.
Recover the actual relationship between X and the sentence. Both halves must already exist in the
input; never coin a compound that invents an actor, a stage, or a metric.

## Preserve logical scope exactly — the rail that outranks brevity

Compression must never strengthen a claim. This is where a plain-English pass can do real damage,
and it is the same failure the research rules already chase.

- "Required" is not "sufficient."
- "Not tested" is not "incorrect."
- "Has not started" is not "is in progress."
- "Do X if Y" does not make Y the only case where X is allowed.
- A prerequisite is not a cause. A trigger is not an exclusivity rule.

When a phrasing is ambiguous, keep the narrowest reading the surrounding text supports. A sentence
that stays slightly clumsy but exact beats a clean one that overclaims.

## Keep real terminology

The vocabulary is not banned. `provenance`, `canonical`, `drift`, `gate`, `calibration`, `verified`
stay when they are the clearest technical description of the thing. Cut them only when they are
ornament, metaphor, or emphasis.

Same for names, quotations, commands, code, file paths, and error text: reproduce them exactly.

## Why this outranks terseness

Compression that clips grammar — dropped articles, fragments, telegraphic noun stacks — saves tokens
and costs the reader a decoding step. Compression that removes restatement saves tokens and costs
the reader nothing. **Prefer the second, always.** When the two conflict, the version a person can
read once and act on wins.

Caveman mode was retired on this estate for exactly that reason (2026-08-25).
