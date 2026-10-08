# D030 log

Lead, 2026-10-07: the preparer reported a signal: ADR-0013 holds preference claims so the clause change is the maintainer's, and wider: "ADR-0023 rejects a switch on the kind inside the sync layer; the core's sync crate switches on kind in fork.rs, apply.rs, checked.rs, blobs.rs and store.rs; records.md still says Both are built." Filed as RFC002, which blocks D030. D030 stays at backlog until it is answered.

- 2026-10-09 lead: RFC002 accepted, option A with a fold: this task drops ADR-0013's clause as drafted; the ADR-0023 revision is T115's, not this task's.

## Execution, 2026-10-09 (executor under the lead)

Branch `doc/D030-where-notes-only-is-enforced` from main f9a6ec26; tip
c26b89cd.

- Checklist 1: the maintainer's choice is RFC002's answer (option A,
  2026-10-09; "D030 drops ADR-0013's clause as its plan drafts").
  `B182` is on main (32f04583), so no rebase was needed.
- Assumption "the sentence is in the 2026-08-12 entry, word for word":
  held. The entry starts at :248; the clause was at :276-280.
- Assumption "'asking the domain' appears in no other file under `doc/`
  or `core/doc/`": held; a grep at the base found only
  `0013-deletion-via-tombstone-and-purge.md:279`.
- The re-wrap kept the existing line breaks: the shortened sentence
  ends on the line that holds the ADR-0027 link, which cannot join the
  line above within 80 characters.
- `store.rs:281` and `tests/rejoin.rs:418` cite "ADR-0013's 2026-08-12
  entry" for notes only; both stay true after the edit.

## Review, 2026-10-09 (reviewer under the lead)

Own worktree, detached at c26b89cd; base `git merge-base main` =
f9a6ec26.

- Diff `f9a6ec26..c26b89cd`: one file, one hunk at ADR-0013:275-280;
  removed exactly ", which the client expresses by asking the domain
  rather than by naming notes in the sync layer", the plan's text. No
  frontmatter line, no Revisions entry, no `revised:` date (V1), no
  pointer (V2). `B182`'s 2026-10-07 entry and `B183`'s paragraph
  (:105-112) and 2026-08-13 entries untouched. No history words.
- Maintainer's choice: RFC002 `answer.chosen: A`, rationale ends "D030
  drops ADR-0013's clause as its plan drafts".
- `git grep "asking the domain" f9a6ec26`: ADR-0013:279 and the frozen
  `frontend/`; at c26b89cd none under doc/ or core/. The check can fail.
- Citations of the entry still true: `store.rs:281`, `rejoin.rs:418`,
  `notes.rs:944`, `fork.rs:105`, `core/doc/architecture/sync.md:1061`
  (which carries where the rule lives).
- Definition of done, run here: `cairn adr check` no findings; `cairn
  arch check` no findings; `cairn context` on ADR-0013: outside every
  registry, no binds, no traps; `cairn adr graph ADR-0013`: no edges
  changed (depended on by ADR-0027, ADR-0028).
- Findings: none. Exit: accept.

- 2026-10-09 lead: review round 1, exit accept, 0 findings, no signal; the reviewer ran every probe. Tip c26b89cd.
