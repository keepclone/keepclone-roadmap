# Make the decisions index match the decision records

# Abstract

The table of decisions in `doc/adr/README.md` is pasted by hand from
what `cairn adr list --table` prints, and nine of its rows have drifted
from it, ADR-0038's most, so a reader of the index sees what the records
no longer say. Before re-pasting, check whether a record's status that
tells the transition's progress should be cut first, so that the
narration is not copied into the index.

# Context

D022's plan found the ADR-0038 row disagreeing with `cairn adr list
--table`; D022 left the README alone by its boundaries. A diff of the
README's table rows against the command's output at 63f37ef:

```yaml
generated_or_hand_kept: >-
  hand-kept. README, "The decisions": "cairn adr list --table renders
  it from the records. It prints to stdout: the file stays hand-kept,
  so adding a decision is a paste rather than a build step, and the
  frontmatter is what the two are reconciled against"
rows_that_differ: [0016, 0018, 0027, 0031, 0038, 0039, 0040, 0041, 0042]
  # the command also prints a header the README writes itself
the_0038_row:
  README:  "Accepted, partly built; the workspace, the crypto suite and
           SQLite on both targets are; the document, sync, the ports and
           both shells are not"
  records: a paragraph-long status naming what F096, F103, F107-F109
           and T026 built and what is not built yet (search, the parked
           pass, the read-inside-the-write, the DOM shell, ...)
```

So the frontmatter is the reference, and the fix is a re-paste. The
catch is the frontmatter itself: ADR-0038's `status` narrates the
transition (which tasks built what, what is not built yet), and the
maintainer's rule is that an ADR records the target, not the transition
(status sentences are removed from an ADR, never reworded). A re-paste
would copy that narration into the index.

## Open questions

- Is ADR-0038's long `status` itself a transition narration to remove
  (by `doc/adr/00-RULES.md`, which governs what an agent may change on
  its own) before the table is re-pasted? The same question for any
  other differing row whose frontmatter carries build progress.

# Goal

The README's decisions table is exactly what `cairn adr list --table`
renders, and what it renders is true to the records.

# Acceptance Criteria

- A diff of the README's table rows against `cairn adr list --table`
  shows no row differing (the command's header aside).
- Any frontmatter `status` changed on the way is changed by
  `doc/adr/00-RULES.md`'s rules, and the change is named in the
  result.
- `cairn adr check` reports nothing new.

# Evidence

- D022's `50-result.md`, Follow-up: "the `doc/adr/README.md` row for
  0038 disagrees with `cairn adr list --table`"
- `doc/adr/README.md`, "The decisions" (hand-kept, reconciled against
  the frontmatter)
- The diff of the README's rows against the command's output, at
  63f37ef: rows 0016, 0018, 0027, 0031 and 0038-0042 differ
