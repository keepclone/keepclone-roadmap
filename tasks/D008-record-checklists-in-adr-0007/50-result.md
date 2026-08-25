# Result

## Commit

```
doc(adr): say what the checklist model turned out to cost

ADR-0007 settled that checkboxes are a view over one note and stopped
there, so the shape that model took when F008, F009 and F010 built it
was recorded nowhere in doc/adr/ - and the record still read
`built: none` after all three had shipped.

Three of those calls were forced rather than chosen, and a reader who
does not know that reads them as taste and tries to simplify them: the
view order has to be the document order, because the caret's hit-test
binary-searches the root's children; nesting is a flat attribute
rather than node depth, because a ticked child leaves its parent and a
heading renders no children at all; and hiding cannot keep a tick the
note itself is no longer carrying. The first two hold only while
AppFlowy stays, which is the depends_on edge ADR-0007 did not have.

ADR-0006 named the checklist as the thing most likely to force an
editor swap. It did not, so that trigger is spent; the live one is
F062, which decides what the "room to grow" AppFlowy was kept for is
actually used for.

Closes D008
```

## Summary

ADR-0007 was two paragraphs, two rationale claims and one alternative, with
no edges and `built: none`, three tasks after the feature shipped. It is now
the record of what was decided: ten claims, four alternatives, and a body
that argues them.

The substance a reviewer should check is **which three calls are marked as
forced**, because that is the claim the record makes that nothing else in
the repository makes:

```yaml
forced -- the sink:      the caret's hit-test binary-searches the root's
                         children and the selection service has no seam
                         to replace it through, so a ticked line has to
                         really move
forced -- the rank:      once the sink is a move, the document no longer
                         records where an unticked line belongs
forced -- the flat indent: a ticked child leaves its parent, so a tree
                         cannot express it -- and, separately, a heading
                         and a quote render no children at all
chosen -- what hiding leaves: the ticks and the indentation go, which is
                         Keep; every line stays where the sinking put it,
                         which is the maintainer's call
```

The first and third are why `depends_on: [ADR-0006]` exists, and the body argues
it in a sentence rather than asserting it in frontmatter: reverse ADR-0006
and the constraint disappears with the editor that imposes it.

**No mechanism was copied into the ADR.** `editor-screen.md` carries the
slots, the wrapper and the eleven traps; `detail:` points at it. The record
argues the decision and its cost, which was the plan's named risk.

## Changes

| File | What it now does |
|---|---|
| `doc/adr/0007-checklists-are-a-view.md` | the record. `built: none` -> `full`, `revised: [2026-08-25]`, `depends_on: [ADR-0006]`; `r1` and `r2` verbatim plus eight claims; four alternatives; `binds:` gains the two domain files that hold the model and `detail:` the architecture page; body rewritten around the claims, with `## Relations` for ADR-0015 and `## Revisions` for this pass |
| `doc/adr/0006-appflowy-editor-stays.md` | gains `r3` — its own predicted breaking point fired and did not break. `## Revisit when` retires the spent checklist trigger and names `F062` as the live one; both alternatives keep their substance and lose the timing clause that tied a spike to the checklist. `r1` and `r2` untouched |
| `doc/adr/README.md` | ADR-0007's row reads *Accepted, built* |
| `doc/prototype.md` | the checklist bullet says what hiding costs. Nothing else in it changed — the rest was already true |
| `frontend/lib/notes/domain/checklist_view.dart` | cites the ADR file that exists |
| `.../note_editor/note_editor_style.dart` | same |
| `frontend/test/notes/note_typing_test.dart` | same |

**The two claims about hiding are deliberately two.** Dropping the ticks and
the indentation is Keep, tested 2026-08-21, and is `empirical` with the test
group that pins it as `evidence`. Leaving every line where the sinking put
it is the maintainer's call of 2026-08-24, and is `preference` with
`owner: user`. `00-RULES.md` derives what a later agent may do from exactly
that field: collapsing them into one claim would have invited an agent to
re-derive a product call, or to argue against an observation nobody retook.

**`built: full` is a claim about the code, not about verification.** `F010`
still owes a by-hand device pass for the gesture; that is orthogonal to
whether the shipped code realises the decision, which it does.

## Tests

Every gate line from `30-plan.md`, against the baseline in `40-log.md`:

```text
                                            before            after
cairn adr check                             no findings       no findings
ADR-0007  built: full                       absent            l. 7
          depends_on: [ADR-0006]            absent            l. 101
          revised:                          absent            l. 9
          owner: user                       absent            l. 78
          ## Revisions / ## Relations       absent            l. 243 / 232
          rationale claims                  2                 10  (>= 8)
          alternatives                      1                 4   (>= 4)
cairn adr graph ADR-0007  depends_on        -                 ADR-0006
cairn adr graph ADR-0006  depended on by    ADR-0031          ADR-0007,
                                                              ADR-0031
cairn adr for checklist_view.dart           0 hits            ADR-0007
cairn adr for checklist_order.dart          0 hits            ADR-0007
grep "fight" ADR-0006                       3                 0
doc/adr/README.md row 58                    not built         built
grep -r the dead ADR-0007 filename          3                 0

cd frontend && fvm dart format .            Formatted 296 files (0 changed)
cd frontend && fvm flutter analyze          No issues found! (ran in 3.3s)
cd frontend && fvm flutter test             +1625: All tests passed!
                                            (baseline was also 1625)
```

`cairn adr graph ADR-0006` was checked in full rather than through the
grep the plan writes: its existing reverse edge from ADR-0031 is still
there, with ADR-0007 beside it. Nothing was displaced.

The Flutter three are a regression gate on a comment-only edit. Nothing was
added to the suite and nothing needed to be: the change is three doc-comment
paths, and no behaviour, signature or test logic moved.

## Documentation

This task *is* the documentation change. What it deliberately left alone:

- **`frontend/doc/architecture/editor-screen.md` and `editor.md`** — the
  plan's first boundary. `F008`, `F009` and `F010` each brought them in line
  as they landed, and re-stating any of it in the ADR is the failure mode
  the plan named. Both were re-read against the finished record and neither
  contradicts it.
- **No edge to ADR-0015, ADR-0001 or ADR-0011.** Each is named in prose;
  none of their reasoning changes. ADR-0015's absence is argued in
  `## Relations` rather than left to be noticed — the two share
  `rankBetween`, and an edge would need reasoning ADR-0007 does not make.
- **No new ADR**, and no new `area` value: settled with the user on
  2026-08-25.
- **ADR-0006's `r1` and `r2`.** `r1` is `empirical`, and nothing here
  re-measures whether AppFlowy covers Keep's formatting. `r3` is a new
  claim beside them.

## Follow-up

- **A ragged comment line in `note_editor_style.dart:435`.** The new path is
  30 characters shorter than the dead one, so that line now sits at ~52 in a
  paragraph wrapped at ~78. Re-flowing the sentence would have touched a
  second line of a file the plan's boundary limits to the citation itself,
  so it was left — it is one `dart format`-invisible wrap, and it belongs to
  whoever next edits that comment for a reason of their own.
- **`doc/prototype.md:78` points at a backlog that does not exist**:
  `[`roadmap/`](../../keepclone-roadmap/ROADMAP.md)`. There is no
  `keepclone-roadmap` directory and no `ROADMAP.md` — `D005` retired that
  file and made the store the single backlog. Outside this task's boundary
  (a different subject in the same file) and worth a line in whichever task
  next touches that page.
- **`F062` inherits a named trigger.** ADR-0006 now says in prose that
  `F062` is the pass that decides what its "room to grow" is used for, which
  is what that task's own last acceptance criterion already asks it to
  record. Nothing was written into ADR-0006 on its behalf.
