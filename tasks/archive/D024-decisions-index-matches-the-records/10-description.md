# Make the decisions index match the decision records

# Abstract

The table of decisions in `doc/adr/README.md` is pasted by hand from
what `cairn adr list --table` prints, and eleven of its rows have
drifted from it, so a reader of the index sees what the records no
longer say. One record, ADR-0018, also says no shell syncs through the
core, which the Android shell has done since `F100`.

# Context

D022's plan found the ADR-0038 row disagreeing with `cairn adr list
--table`; D022 left the README alone by its boundaries. A diff of the
README's table rows against the command's output, re-taken at 484bc7cb:

```yaml
generated_or_hand_kept: >-
  hand-kept. README, "The decisions": "cairn adr list --table renders
  it from the records. It prints to stdout: the file stays hand-kept,
  so adding a decision is a paste rather than a build step, and the
  frontmatter is what the two are reconciled against"
the_status_column: "status" and "built", then the record's built_note
rows_that_differ: [0015, 0016, 0018, 0027, 0031, 0032, 0038, 0039,
                   0040, 0041, 0043]
  # in each, the README carries an older built_note
false_about_the_tree:
  ADR-0018 built_note: "no shell syncs through the core yet (F099,
    F100)" -- F100 is done; ADR-0038's own built_note says the Flutter
    shell on Android runs over the core's API
the_long_one:
  ADR-0038 built_note: a paragraph naming what F096, F103, F107-F109,
    T026, F150, F151 and F106-F121 built, then "Not built: search, the
    DOM shell (F099), and the Flutter shell on iOS (F037)"
```

So the frontmatter is the reference, and the fix is a re-paste.

## Decided, open to veto

The original question was whether ADR-0038's long `built_note` is a
transition narration to cut before the re-paste. Default: no.

- `doc/adr/schema.yml` asks for "one line naming the part that is not
  built", but on 2026-10-07 (`D033`) the maintainer set ADR-0027's
  `built_note` to name what is built, with task ids, beside what is
  not. Cutting ADR-0038's would go against that ruling.
- Only a clause false about the tree is changed: ADR-0018's.
- `30-plan.md` lists the alternatives.

# Goal

The README's decisions table is exactly what `cairn adr list --table`
renders, and what it renders is true about the tree.

# Acceptance Criteria

- A diff of the README's table rows against `cairn adr list --table`
  shows no row differing.
- ADR-0018's `built_note` no longer says that no shell syncs through
  the core; it names the browser's shell (F099) as the part not built.
- No other record's frontmatter or prose changes.
- `cairn adr check` reports nothing new.

# Evidence

- D022's `50-result.md`, Follow-up: "the `doc/adr/README.md` row for
  0038 disagrees with `cairn adr list --table`"
- `doc/adr/README.md`, "The decisions" (hand-kept, reconciled against
  the frontmatter)
- The diff at 484bc7cb: the eleven rows above
- `F100` (done): the Android shell over the core
- `D033`'s `10-description.md`, "Decided (the maintainer, 2026-10-07)"
