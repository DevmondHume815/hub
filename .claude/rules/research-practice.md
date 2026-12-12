# Research practice — verifying claims about anything

Canonical source. Do not edit copies; edit here.
Registered into every project on a machine via a symlink at `~/.claude/rules/research-practice.md`.

Companion to `working-method.md`, which covers how to work, and to `plain-english.md`,
`interface-practice.md` and `owner-study.md`. This covers how to know. Both were
extracted from real failures — every rule below names the case that forced it, because a rule whose
reasoning you cannot reach is one that gets ignored. Built on a psychology knowledge base;
**re-verified on an unrelated subject** (Claude Code tooling) and it transferred unchanged.

Full detail, with worked cases: `Study Helper/method/research/METHOD.md` (what a claim must satisfy)
and `RESEARCH_PROCESS.md` (how to run the process). Read those before doing research work; this file
is the part worth carrying into every session.

**To run research, use `/research`** (the whole process: look up, gather, script checks, peer and adversarial
review, record). Its gate checks one claim; it returns
`VERIFIED` / `UNCHECKED` / `BROKEN` with the fetch, the matched quote, and the retraction status.
Reading this file makes you careful; the skill makes you check.

## The failure order — most frequent first, not most theoretical

- **The source is real, live, open, on-topic — and does not contain the claim.** The single most
  common content failure; at least four separate incidents. A review cited for an experiment that
  appears only in its *reference list*. A paper cited for a definition its own text **rejects**. A
  "second independent record" that was a bibliographic stub with no abstract. No link-checking
  catches any of it. **"Verified 200" is not verification** — fetch the text and search it for the
  specific assertion.

- **HTTP 200 means almost nothing.** Five distinct incidents, several nearly shipped. Publisher
  login wall (200 with `-L`; curl **without** `-L` and watch for 30x → `idp.*`/`authorize`/`login`).
  Bot-challenge shell (200, tiny body — a 200-byte "PDF" is a challenge page). Landing page vs full
  text. Wrong identifier — 200, a perfectly real paper, the wrong one. A `/pdf/` path segment proves
  nothing. **Verify the identity of what you fetched from its own body, never from the URL string.**

- **Retracted and corrected papers pass every other check.** A retraction returns 200, reads
  normally, matches its own abstract. A *correction* is worse: superseded numbers stay printed in
  the original PDF forever, so quoting them looks perfectly verified. Both bit us — Szucs &
  Ioannidis's headline power figures had been revised by a 2021 correction we had been quoting
  around. Check Crossref `updated-by` / PubMed `CommentsCorrectionsList`. **If a correction exists,
  quote the corrected figures and say so.**

- **Search snippets fabricate specifics, and model memory is never a citation.** Snippets carried a
  garbled effect size and a widely-circulated statistic that three full-text searches confirmed does
  not appear in the paper at all — it exists only in press coverage. Snippets find candidates; they
  never source them. A published *abstract* is part of the paper (narrow exception, conditions in
  METHOD.md); a press write-up about it is not.

- **Your own errors are in the same taxonomy.** In one session I fabricated author names by
  inferring them from context instead of reading the byline, and guessed an identifier that resolved
  to an unrelated paper. Both caught by the rule that catches subagents: *fetch the thing and read
  it.* Apply the process to yourself; do not trust yourself differently.

## The rest

Independence of reviews, three verdicts, restraint, codifying from real cases, keeping and using research briefs, and
teaching a correction: `.agents/skills/research/practice.md` (Co-Work_Main), which `/research` reads before it gathers.
