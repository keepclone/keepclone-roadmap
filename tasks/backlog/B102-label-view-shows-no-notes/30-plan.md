# Plan — B102

## Analysis

Preparation read every candidate path at `6a34cb1` and ran throwaway
core tests through `dispatch` (removed again). None of the named
regressions empties a label view. One behaviour that is the code's by
design does, and it fits the report.

### Ranked hypotheses

| # | Hypothesis | Evidence | Standing |
|---|---|---|---|
| H1 | **The note was archived.** The label filter admits live, unarchived notes only, so an archived note carrying the label is in no label view | `views.rs` `admits`: `Notes \| Label` → `live && !archived`; `application-api.md` "Filters and orders": `Label(id) Notes, and carrying the label`. Step 6 is "In Archive or a label, long-press a card": the report says it passed on Archive first, and the Archive's selection bar offers `Label` (`notes_list_screen.dart` `_labelSelection`, `onLabel`). Labelling the card already selected in Archive is the shortest way to a label for step 6 | leading; reproduce first |
| H2 | Shell race: F142's `_heard`/`_readLabels`/`_kept`, `_covered`, or `OpenNotesView` leaves a freshly opened view undrawn | Read: `open()` draws through `_redraw` directly, not through `_drain`, so no pause (`_covered`, drag, batch) holds back an open; `_kept` either keeps the destination (same filter, no re-open) or goes to `Notes`, which draws Notes, not an empty label view; `showAnother` clears the id before the open, and the in-flight open re-asks when the recorded pair moved | unlikely |
| H3 | B076: a `#` create over an existing name attaches an id the drawer does not list | Probe: `CreateLabel "work"` over "Work" is refused `LabelNameInUse` carrying the holder's id; `AddLabel` with it; the label view holds the note | ruled out in the core |
| H4 | B090: the pull strip takes a live label off the note | `purged_among` strips only ids whose chain ends at a purge. Probe: label created and attached in one session, two passes, the view under all four sorts holds the note; label created on a second device, pulled, attached, both devices synced: both views hold it | ruled out for a live label |
| H5 | Alias/merge (B081): the view filters on an id that is not the survivor | Probe: both devices create "work" offline, the phone attaches its own, both sync: `Labels` lists one "work", and its view holds the note. B081's defect sends the view home; it does not empty it | ruled out |
| H6 | Something only the device's data holds: e.g. two active entries answering to one name, or a note carrying an id that resolves to a different active entry than the one the drawer lists | Not reachable by reading; only the device shows it | open; the reproduction decides |

Probes also covered: the view opened while the note's editor session
is still open, and after it closed; every sort (`Manual`,
`LastEdited`, `DateCreated`, `Title`).

### If H1 is the cause: what Keep does

Keep's label view is believed to show every note carrying the label,
archived ones included. **This was not verified in preparation** (no
Keep at hand); it is a product claim stated from memory. The old
client (`frontend/`, `notes_list_cubit.dart` `_subscribeToNotes`,
`_emitVisibleNotes`) filtered the unarchived stream by label, so it
had the same gap: this is a gap against Keep, not a regression.

What the core and the shell do today, for a label view holding an
archived note if it were admitted:

- `Card` (`messages.rs`) carries `pinned` but not `archived`, so the
  batch bar cannot tell an archived card from a live one;
  `_archiveSelection` sends `archived: !_showing.isArchive`, which in a
  label view is always `true`, a write that changes nothing on an
  archived note.
- `_offersDrag` is `false` outside Notes, so no drag question arises.
- `admits` is the one place the rule lives; `project`'s label test
  (`carries`) is independent of it.

## Implementation strategy

The first step is the reproduction; what follows depends on the
cause it names.

### Step 1: reproduce on the emulator

The emulator holds the `044e912` APK. Test account passphrase
`vorpalquex`; backend on `:8080` through
`adb reverse tcp:8080 tcp:8080`. Try each way of attaching a label,
then open the label from the drawer:

1. In Archive, long-press a card, `Label`, tick a label (H1).
2. A note labelled in Notes, then archived (H1, the other order).
3. In Notes, long-press a live card, `Label`, tick a label.
4. In the editor: the label sheet, and a chip.
5. In the editor: `#name` creating a new label.
6. In the editor: `#name` on an existing label, including a
   case-different spelling (B076's path).
7. A label created on another device, pulled, then attached here, and
   the same with a second device syncing between attach and open, if a
   second device is at hand.

Write the steps that reproduce, and those that do not, in the log.

### Branch A: H1 reproduces, and nothing else does

The label view admits archived notes carrying the label, and a
selection in it can take them back out of the archive.

- Core: `admits` gives `Label` its own arm: `live` (not trashed), any
  archive state. The `Label` doc on `ViewFilter` and on `admits` say
  so.
- Core: `Card` gains `archived: bool`, filled from `Standing` in
  `card_of`. Bindings regenerate, both halves; every card in the
  golden-path fixture gains `archived`, which `golden_path.rs` checks
  against what the core answers.
- Shell: in a label view the batch bar's overflow says `Unarchive`
  when every selected card is archived, `Archive` otherwise, and
  `_archiveSelection` sends the matching value; Archive and Notes are
  unchanged. The undo reverses what was sent.
- A trap block (below) where the filters are documented.

Shapes rejected on the way:

- Admitting archived notes without `Card.archived`: the bar would
  offer `Archive` on an archived card and write nothing. That is a
  known limit the shipped app would have, so it is a bug, not a
  follow-up.
- Leaving the filter as it is and only documenting it: it answers the
  report with "as designed" against Keep's behaviour as believed. This
  is V1's alternative.
- A per-view `archived_count` and an `Archived` section: the heading is
  only worth drawing if Keep draws one, and that is unverified (V2).

### Branch B: another path reproduces

Name the cause and say which side it is on. Fix it on that side,
pin it where it broke (a core test in `keepclone-core/tests/`
through `dispatch`, or a widget test over `FakeCoreClient`, or
both), and put the trap block on the page of the task it came from
(`core/doc/architecture/application-api.md` for a core cause,
`mobile/doc/architecture/notes-list.md` or `labels.md` for the
shell's). If H1 also reproduces, do both; V1 still applies to H1.

### Branch C: nothing reproduces

Stop. Log every path tried with its result and the build it ran on,
set the task `blocked`, and hand back to the lead. Nothing is changed
on a guess.

## Open to veto

The maintainer is away; each row is the default the executor follows.

| # | Default | Alternative |
|---|---|---|
| V1 | Branch A: the label view shows archived notes carrying the label, as Keep's is believed to | Keep the filter; document that a label view shows only unarchived notes, and file a `U` task to decide against Keep |
| V2 | Archived notes are mixed into the view's order, with no heading; pinned first as in every view | Archived notes after the unarchived ones under an `Archived` heading, bounded by the core like `pinned_count` |
| V3 | `Card.archived` (message change) so the bar can offer `Unarchive` in a label view | No message change; the bar in a label view offers neither archive action |
| V4 | Mixed selection (some archived, some not) offers `Archive`, and archives the live ones | Offers `Unarchive` |
| V5 | Keep's behaviour is checked by whoever can (executor if Keep is on the emulator, else the maintainer at review) and the result goes in the log; the executor proceeds on V1 either way | The executor stops until the maintainer has checked Keep |

## Files to modify

Branch A. Branch B's files follow from its cause.

- `core/crates/keepclone-core/src/application/views.rs`: `admits`, its
  doc.
- `core/crates/keepclone-core/src/application/messages.rs`:
  `ViewFilter::Label` doc; `Card.archived` and its doc.
- `core/crates/keepclone-core/src/application/cards.rs` `card_of`:
  fill `archived`.
- `core/crates/keepclone-core/tests/application.rs`: the pinning test,
  beside `each_filter_admits_exactly_what_it_should` (that test's
  label assertion stays as it is; it has no archived labelled note).
- `core/crates/keepclone-core/fixtures/golden-path.json`: each card
  gains `archived` and nothing else; `golden_path.rs` is the check.
- Bindings: `core/bindings/flutter/src/frb_generated.rs` and
  `mobile/packages/keepclone_core/`, regenerated only.
- `mobile/lib/notes/list/notes_list_screen.dart`: `_archiveSelection`
  and the `inArchive` it hands the bar, for a label view.
- `mobile/lib/notes/list/widgets/selection_app_bar.dart`: only if the
  bar's input has to change shape to say `Unarchive` in a label view.
- `mobile/test/**`: every `Card(` gains `archived:` where the analyzer
  asks; a widget test for the label view's bar.
- Docs: `core/doc/architecture/application-api.md` ("Filters and
  orders": the `Label` row, and the trap);
  `mobile/doc/architecture/notes-list.md` (the batch bar's archive
  action in a label view).

## Task checklist

- [ ] Baseline: the core and mobile gates below, green, before any edit.
- [ ] Step 1: reproduce; the log names the path and the build.
- [ ] Pick the branch the reproduction names. Branch C stops here.
- [ ] Pinning test written and seen red against `6a34cb1`'s code.
- [ ] Core change; core gate green.
- [ ] Bindings regenerated (Branch A); the toolbox's collision check
      prints nothing; `golden_path.rs` green over the edited fixture.
- [ ] Shell change and its widget test, seen red first; mobile gate
      green.
- [ ] Docs made true, trap block written.
- [ ] Release APK from the branch (toolbox rows: `cargo ndk`, then
      `fvm flutter build apk --release`), installed on the emulator;
      the reproducing path now shows the note in the label view.
- [ ] B095 step 6 walked on a label view: long-press a card, back
      clears the selection, back again shows Notes.

## What has to be proven

Each is a claim; the test that proves it is the executor's to design.

- Branch A, core: a note that carries a label and is archived is in
  that label's view; a trashed one is not; the Notes view still holds
  no archived note; the Archive view is unchanged.
- Branch A, core: a card says whether its note is archived, in every
  view.
- Branch A, shell: in a label view, a selection of archived cards is
  offered `Unarchive`, and taking it leaves them in the label view and
  out of the archive; in Notes and Archive the offer is what it was.
- Branch B: the path the reproduction named, pinned at the layer it
  broke in.
- Every pinning test is seen red against the code before the fix.

## Trap block

Branch A: in `core/doc/architecture/application-api.md`, under
"Filters and orders", a heading stating the claim (a label view is
not the notes filter narrowed by a label: it holds archived notes
too), a `trap:` block naming `views.rs` `admits` and
`messages.rs` `Card`, then the prose: why (Keep), and that the batch
bar reads `Card.archived` in that view. Format:
`doc/architecture/traps/schema.yml`.

## Boundaries

- `resolve`, `resolve_carried`, `carries`, `resolve_all`, and the
  document crate's `Labels`: unchanged. The probes show they are right;
  nothing in this task gives a reason to touch the alias chain.
- `_readLabels`, `_kept`, `_heard`, `_covered` and `OpenNotesView`:
  unchanged unless the reproduction names one of them (Branch B).
  F142's deferral under a route is load-bearing (the labels screen's
  trash-and-restore).
- B090's pull strip and the add guard: unchanged.
- B081 is ready and also changes a message: this task runs alone
  against the bindings, not beside B081; no `Label` field is added
  here.
- Archive and Notes views: what they admit and how their batch bar
  behaves does not change.
- Drag stays Notes-only (`_offersDrag`).
- No archived-note section or heading (V2) and no change to where
  pinned notes stand (U014 owns pin versus archive).
- `frontend/` is read, never edited.

## Definition of done

The task's acceptance criteria, and:

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings   # clean
cd core && cargo test                                  # all green
cd mobile && fvm dart format .                         # 0 changed
cd mobile && fvm flutter analyze                       # no issues
cd mobile && fvm flutter test                          # all green
```

Branch A adds:

```sh
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
# run twice: the second run moves nothing
# the toolbox's collision check line: prints nothing
grep -n "Notes, and carrying the label" core/doc/architecture/application-api.md
# prints nothing
```

Run cargo with `CARGO_TARGET_DIR` on a warm target if one is shared,
and touch the sources the tests rely on before each build: a shared
target reuses other worktrees' test binaries.

On the emulator: the reproducing path from Step 1 shows the note in
its label view on the branch's APK; B095 step 6 passes on a label
view. Both are written in the log with the build's commit.

## Risks

- The report came from a path preparation did not think of (H6): the
  reproduction is what shows it, and Branch C stops rather than
  guesses.
- Keep does not show archived notes in a label view: then V1 is wrong,
  and the maintainer vetoes it at review; the core change is one arm
  of `admits` and one field.
- A pinned archived note (possible today, U014) leads a label view:
  shown by a note both pinned and archived appearing in the Pinned
  section of its label's view. Accepted until U014 decides.
- Fixture churn hiding a change: each edited `Card(` gains `archived:`
  and nothing else, in the tests and the golden-path fixture alike.
- The APK carries the previous `.so` if `cargo ndk` was not run first:
  a core fix that does not show on the device is checked against that
  first.
