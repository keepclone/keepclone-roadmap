# Hiding the checkboxes of a very long checklist still takes over a second, and grows faster than the list

# Abstract

A person who hides the checkboxes of a long checklist whose order is
far from its text waits 318 ms at 1,000 lines and 1,190 ms at 2,000,
and pasting many lines into a checklist takes 102 and 290 ms. The cost
grows about four times when the list doubles, so the longest lists are
the ones that freeze the editor noticeably. T107 made the editor's own
part small and bounded (under 3% of the time); what is left sits inside
the CRDT library (Loro), in its text delete and its commit.

# Context

Found in T107's execution, 2026-10-18 (its `50-result.md` and
`40-log.md`). T107 landed the rest: hide, Untick all and the paste now
read the body a fixed number of times and write in one batch, 30 to
191 times faster at 1,000 lines than before.

Measured with the toolbox row T107 added:

```sh
cd core && cargo test --release -p keepclone-document \
    --test long_checklist_cost -- --ignored --nocapture \
    --test-threads=1
```

```text
arm (release, median of 5)   1,000 lines   2,000 lines   2,000/1,000
hide, reversed                  318 ms      1,190 ms         3.7x
paste, checklist                102 ms        290 ms         2.8-3.3x
(the paste's ratio over six runs, 3.3x in T107's review; both arms
are over the bound of 3 T107's plan set)
```

Split with a timing double over the trait (T107, run once, not
committed), at 1,000 then 2,000 lines:

```yaml
hide, reversed (every line but one moves):
  Loro delete_text:     193 ms, then 820 ms (999, then 1,999 calls)
  Loro commit:           97 ms, then 396 ms (one commit)
  insert_text:            9 ms, then  23 ms
  the editor's own work:  8 ms, then  30 ms
paste into a checklist:
  Loro commit:           50 ms, then 231 ms
  write_line_attributes: 22 ms, then  45 ms
```

So each `delete_text`, and the one commit after many text writes, cost
more on a longer note. `LoroDocument::delete_text` itself reads only the
last character and the length (T107); the growth is in Loro's own
delete and commit (undo and event bookkeeping are plausible, unproved).

A 2,000-line checklist is rare, and a hide that moves nearly every line
rarer; nothing is lost, the operation is only slow.

Placement proposed: no milestone, or the first one after v2.1 that
upgrades Loro, since a 2,000-line checklist is rare, it loses nothing,
and the likely fix is in Loro or rides a Loro upgrade.

Open questions:

- Where inside Loro the delete and the commit grow (its undo manager,
  the text event, the style anchors of line attributes), and whether
  that is ours to avoid or Loro's to fix.
- Whether a hide can make fewer, larger text writes (move runs of
  lines rather than single lines) with the same operations another
  device receives, or whether that changes the delta (T107's equivalence
  held operation for operation).

# Goal

Hiding checkboxes and pasting many lines into a checklist cost about
twice as much at 2,000 lines as at 1,000, or the reason they cannot is
recorded with the Loro behaviour behind it.

# Acceptance Criteria

- The measurement's "hide, reversed" and "paste, checklist" arms are at
  most 3 times their 1,000-line figure at 2,000 lines, or the task
  records why not, with Loro's cost split per operation.
- What another device receives is unchanged, or a change is a decision
  the maintainer took.

# Evidence

- T107's `50-result.md` (the after table) and `40-log.md` (the split),
  2026-10-18
- `core/doc/architecture/document.md`, "Hiding, unticking and the paste
  write in one batch too"
- Depends on T107: the batch and the measurement this starts from
