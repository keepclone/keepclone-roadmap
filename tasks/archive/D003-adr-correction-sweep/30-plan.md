# Analysis

Position 2 of 34 in the v1 execution order.

ADR bodies govern the code the next thirty items touch. Correct them before,
not after, so nobody implements against a sentence that was superseded.

# Task Checklist

- [x] Apply the ADR corrections in this row, following the ADR rules in
      CLAUDE.md: never edit one in isolation, name every ADR whose reasoning
      the change affects, update doc/architecture.md in the same pass.
- [x] Specifically: remove the BCrypt sentence from ADR-0003 (ADR-0019
      removed passwords), correct ADR-0018's body to HKDF(id_key, ...),
      un-strike ADR-0017's status in doc/adr/README.md, reconcile ADR-0013's
      7-day trash window with doc/prototype.md's 30-day bin, and stop
      doc/architecture.md calling the trash window a client setting until
      F025 makes it one.

---

This plan was derived from the legacy roadmap's execution prompt and
ordering rationale. Refine it against the code before moving the task to
in-progress.

# Refinement during execution

**Which way the trash-window contradiction resolves was not stated, and it
matters.** ADR-0013 says 7 days, `prototype.md` says a 30-day bin. Keep
deletes trashed notes after 7 days — 30 is Drive's number — and
`sync_engine.dart:20` already defaults to `Duration(days: 7)` with no caller
overriding it (`app.dart:151`). So `prototype.md` is the one that moves.

**"Stops calling it a client setting" applies to ADR-0013 too, not only to
`architecture.md`.** ADR-0013:19 is where "so it is a setting" originates;
correcting only the architecture doc would have left the two contradicting
each other in the opposite direction.

**No ADR names F025.** The prompt phrases the deferral as "until F025 makes
it one", but no file under `doc/` references a roadmap id, and roadmap ids
are execution knowledge. Both documents say "until there is a settings
screen"; the F025 linkage stays in this task.

**ADR-0018's 2026-08-01 revision needed one word after all.** It says the
master-key derivation is "implemented as specified", which stops being true
the moment the body specifies `id_key`. It now says "as this decision then
specified" — still a dated record, no longer a false pointer.

No new ADR and no new revision entry: every one of these corrects a
statement toward a decision that ADR-0019, ADR-0020 and ADR-0018's own
2026-08-02 revision already record. Nothing was decided here.
