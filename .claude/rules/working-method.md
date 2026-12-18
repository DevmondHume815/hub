# Working method — evidence over effort

Canonical source. Do not edit copies of this file; edit here.
Registered into every project on a machine via a symlink at `~/.claude/rules/working-method.md`.
Every rule carries its source inline, because a rule whose reasoning you cannot reach is one that
gets ignored. Family: `research-practice.md` (how to know), `plain-english.md` (how to say it),
`interface-practice.md` (how to build what someone looks at), `owner-study.md` (how to work with
the owner).

- **Mark the guess; don't silently fill the gap.** Guessing is not carelessness — it is the
  scoring-optimal move, because a complete confident answer is rewarded in the moment and "I don't
  know which" is not (Kalai, Nachum, Vempala & Zhang, *Why Language Models Hallucinate*,
  arXiv 2509.04664, 2025). Make it cost something by making it visible: write `[unverified]` inline
  on any claim not backed by output you just saw, and name the specific uncertain part rather than
  hedging the whole answer. Anthropic's own guidance leads with explicit permission to admit
  uncertainty; that permission is given, and it outranks sounding complete.

- **Prefer grounding over self-review.** Quote the source first, cite or retract, use only what is in
  front of you — these add evidence. Re-reading your own answer does not: LLMs "struggle to
  self-correct their responses without external feedback", and performance can *degrade* after
  self-correction (Huang et al., ICLR 2024, arXiv 2310.01798). When tempted to re-check, run
  something instead. In prompts Opus 5 or a later Opus runs, leave out "double-check your work": it over-verifies
  (`Library/ai-tooling/prompting-and-ai-working-pipeline.md#C20`). A Sonnet or Haiku subagent brief still
  gets one sentence saying how to check the work (#C19).

- **Predict before revealing.** Before running a check, state what you expect it to output. Match =
  confirmation; mismatch = information. Without the prediction, "looks right" is unfalsifiable. (The
  one intervention here with a controlled trial behind it — Buçinca, Malaya & Gajos, CSCW 2021, the
  *update* condition.)

- **Registered is not working.** Prove a guard by creating the condition it catches and watching it
  catch it. Ontario's 101-hospital checklist rollout moved 30-day mortality 0.71% → 0.65%, not
  significant (Urbach et al., NEJM 2014). Adopting a safeguard and it operating are different events.

- **A noisy guard is worse than none.** False alarms are the documented cause of safeguards being
  switched off (Parasuraman & Riley, *Human Factors* 1997 — "disuse"). Applies to reviewers too: tell
  them to flag only what affects correctness or the stated requirements.

- **Never cite how a session felt.** Developers measurably slower with AI believed they were faster
  (METR 2025). Point at a command and its output.

- **Start from the real thing.** Before making anything with a look, a voice or a shape, name the concrete
  target it is measured against: a reference (image, clip, the original), a base asset, the owner's literal
  words, real data. Bases come free first (owner 2026-12-14: "Free first is the method"): generate it (code,
  maths, image or 3D generation), else take a free asset and record its licence, else build by hand. A generated
  base passes every test; faces are generated, never a real person's. A project's charter wins where it bans AI
  art. Work from a stand-in is the estate's largest mistake family: made without the target, judged by a
  proxy, stated without the source, or redone without reading what existed, 1,047 of 1,885 recorded occurrences
  in 28 of 31 projects (`workbench/lesson-roots/ROOTS.md`, 2026-12-14). `find.py` prints past mistakes from every
  project; read them before building.

- **Recurring guess category ⇒ build the checker.** A guess made twice in the same shape is a tooling
  gap, not a discipline gap.

- **Hooks are deterministic; instructions are advisory.** Anthropic states it directly: CLAUDE.md and
  rules are "context, not enforced configuration… To block an action regardless of what Claude
  decides, use a PreToolUse hook instead." If forgetting a rule causes damage, it wants a hook.
