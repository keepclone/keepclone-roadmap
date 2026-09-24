# Plan — B102

## Analysis

The cause is known. The lead reproduced it on the emulator with the
`044e912` debug APK (`40-log.md`): a label's view is empty exactly
when the note carrying the label is archived. The label filter admits
live, unarchived notes only (`views.rs` `admits`), by design and as
the old client did. The maintainer decided on 2026-09-24 that a
label's view shows archived notes too, Keep's way, in a titled
`Archive` section under `Pinned` and `Others`. This plan is the
former Branch A under that decision; Branches B and C (another cause,
or none reproducing) are dropped.

### Ranked hypotheses

| # | Hypothesis | Evidence | Standing |
|---|---|---|---|
| H1 | **The note was archived.** The label filter admits live, unarchived notes only, so an archived note carrying the label is in no label view | `views.rs` `admits`: `Notes \| Label` → `live && !archived`; `application-api.md` "Filters and orders": `Label(id) Notes, and carrying the label`. Step 6 is "In Archive or a label, long-press a card": the report says it passed on Archive first, and the Archive's selection bar offers `Label` (`notes_list_screen.dart` `_labelSelection`, `onLabel`). Labelling the card already selected in Archive is the shortest way to a label for step 6 | **the cause**: reproduced (`40-log.md`) |
| H2 | Shell race: F142's `_heard`/`_readLabels`/`_kept`, `_covered`, or `OpenNotesView` leaves a freshly opened view undrawn | Read: `open()` draws through `_redraw` directly, not through `_drain`, so no pause (`_covered`, drag, batch) holds back an open; `_kept` either keeps the destination (same filter, no re-open) or goes to `Notes`, which draws Notes, not an empty label view; `showAnother` clears the id before the open, and the in-flight open re-asks when the recorded pair moved | ruled out by the reproduction |
| H3 | B076: a `#` create over an existing name attaches an id the drawer does not list | Probe: `CreateLabel "work"` over "Work" is refused `LabelNameInUse` carrying the holder's id; `AddLabel` with it; the label view holds the note | ruled out in the core |
| H4 | B090: the pull strip takes a live label off the note | `purged_among` strips only ids whose chain ends at a purge. Probe: label created and attached in one session, two passes, the view under all four sorts holds the note; label created on a second device, pulled, attached, both devices synced: both views hold it | ruled out for a live label |
| H5 | Alias/merge (B081): the view filters on an id that is not the survivor | Probe: both devices create "work" offline, the phone attaches its own, both sync: `Labels` lists one "work", and its view holds the note. B081's defect sends the view home; it does not empty it | ruled out |
| H6 | Something only the device's data holds: e.g. two active entries answering to one name, or a note carrying an id that resolves to a different active entry than the one the drawer lists | Not reachable by reading; only the device shows it | ruled out by the reproduction |

The probes ran through `dispatch` at `6a34cb1` with throwaway tests
(removed again) and also covered: the view opened while the note's editor session
is still open, and after it closed; every sort (`Manual`,
`LastEdited`, `DateCreated`, `Title`).

### How the list draws its sections today

```yaml
core:
  views.rs order_key:  behind_the_pinned (= !leads) is the first term
                       of every order; leads = pinned, except in Trash
  views.rs pinned_count: take_while(card.pinned) over the ordered cards;
                       0 in Trash
  Reply::Counted:      { count, pinned_count }, answered by ViewCount
shell (mobile/lib/notes/list):
  open_notes_view.dart pinnedCount: "Never derived from a card's own
                       `pinned`, which a windowed shell has no business
                       reading" - taken from Counted on every draw
  notes_list_screen.dart _NotesScrollView: two MasonrySections over one
                       CustomScrollView, sliced by pinnedCount; the
                       `Pinned` header when that slice is non-empty,
                       `Others` only then ("a header over the only
                       section claims there is another")
  selection.dart:      the one place a card's own `pinned` is read -
                       what the bar offers over a selection, never
                       where a section ends
  selection_app_bar.dart: one bool, inArchive, picks the overflow's
                       `Archive`/`Unarchive`; _archiveSelection sends
                       !_showing.isArchive, i.e. `archived: true` in a
                       label view
  _offersDrag:         Notes only, so no drag crosses a section here
docs:
  core/doc/architecture/application-api.md:372 "`pinned_count` exists
    because a windowed shell cannot find where the Pinned section ends
    by scanning"
```

So a section boundary is a count the core answers, never a scan of
card flags. The brief suggested drawing `Archive` where the first card
with `archived` appears, "as the pinned section is drawn today"; the
pinned section is not drawn that way, and the documented rule forbids
it. D1 below follows the rule; the scan is its alternative.

## Decisions

Settled by the maintainer on 2026-09-24:

```yaml
S1_label_view_admits_archived: >-
  a label's view holds every note not in the trash that carries the
  label, archived ones included (the former V1; V5, checking Keep,
  is answered by the same decision)
S2_titled_sections: >-
  archived notes stand after the live ones under an `Archive` heading,
  below `Pinned` and `Others` - not mixed into the order (the former
  V2's default is vetoed)
S3_card_archived: >-
  `Card` gains `archived`, so the bar can offer `Unarchive` in a label
  view (the former V3 stands)
S4_mixed_selection: >-
  the former V4 ("a mixed selection offers `Archive`") is vetoed; D3
  below replaces it
```

Defaults the executor follows, open to veto:

| # | Default | Alternative |
|---|---|---|
| D1 | **The core counts the section.** `Counted` gains `archived_count`: how many trailing cards stand in the Archive section, 0 outside a label view. `OpenNotesView.archivedCount` takes it as `pinnedCount` is taken. It rides the same regeneration as `Card.archived`, so it costs no second slot | The shell scans: `Archive` starts at the first card whose `archived` is set. No `Counted` change, but it is the scan `application-api.md` rules out for Pinned, and a windowed shell holding a gap would draw the heading in the wrong place |
| D2 | Headings: `Pinned` over a non-empty pinned slice, `Archive` over a non-empty archived slice, `Others` over the live unpinned slice when either other section is drawn. A label view with only live unpinned notes draws no heading, as today | `Others` only when Pinned is drawn, as today; the live notes then stand headless above `Archive` |
| D3 | **A mixed selection offers both.** In a label view the overflow shows `Archive` when a live card is selected and `Unarchive` when an archived one is; each acts on the selected cards it applies to, and says and undoes that count. Notes and Archive offer the one action they offer today | Offer only the action every selected card takes, and neither on a mixed selection |
| D4 | A pinned archived note: `leads` is `pinned && !archived` in a label view, so it stands in `Archive` and `pinned_count` does not count it. Nothing is written to the note; U014 owns pin versus archive | It leads the view in `Pinned`, as the old plan's risk accepted |

## Implementation strategy

### Core

- `views.rs` `admits`: `Label` gets its own arm, `live` (not trashed)
  whatever the archive flag. Its doc and `ViewFilter::Label`'s say so.
- `views.rs` `order_key`: a first term, `in_the_archive_section`, true
  only for an archived note in a label view, ahead of
  `behind_the_pinned`; `leads` false for such a note (D4). Every
  other view's key is unchanged, because the term is false throughout
  them.
- `views.rs` `archived_count` beside `pinned_count`: the trailing
  archived cards in a label view, 0 elsewhere. `pinned_count` takes
  while a card *leads* rather than while `card.pinned`: a label view
  holding only a pinned archived note would otherwise count it as
  Pinned and Archive at once (D4).
- `messages.rs`: `Card.archived: bool` with its doc; `Reply::Counted`
  gains `archived_count: u32` (D1). `cards.rs` `card_of` fills
  `archived` from `Standing`; `application.rs` answers the count.
- The message change: the bindings regenerate, both halves, run twice
  (the second run moves nothing); every card in the golden-path
  fixture gains `archived`, its `Counted` gains `archivedCount`, and
  nothing else changes; `golden_path.rs` is the check.

### Shell

- `open_notes_view.dart`: `archivedCount` from `Counted`, clamped and
  reset where `pinnedCount` is; its doc says it is never a scan.
- `notes_list_screen.dart` `_NotesScrollView`: three slices (pinned,
  others, archived) over `pinnedCount` and `archivedCount`, each its
  own `MasonrySection` with its own `ValueKey`, headings per D2. The
  existing warning (each itemBuilder indexes its own slice) now covers
  three.
- `selection.dart`: beside `everySelectedIsPinned`, what the selection
  holds of each archive state (any live, any archived), read from
  `Card.archived`: the bar's offer, never a section.
- `selection_app_bar.dart`: `inArchive`/`onArchive` become two offers,
  `Archive` and `Unarchive`, each shown or not; Notes shows `Archive`,
  Archive shows `Unarchive`, a label view what D3 says.
- `_archiveSelection` takes the target value and the ids it applies to
  (the selected cards whose `archived` differs from it); the snackbar
  and the undo name those. In Notes and Archive the ids are the whole
  selection, as today.

### Docs

- `core/doc/architecture/application-api.md`, "Filters and orders":
  the `Label` row (not trashed, carrying the label, archived or not),
  the order line (in a label view the archived notes stand last, and
  pinning does not lead them), `Counted` in the command table, and a
  paragraph beside `pinned_count` for `archived_count`. The trap below.
- `mobile/doc/architecture/notes-list.md`: the sections (three in a
  label view) and the batch bar's archive actions in a label view
  (lines 309, 343, 484-511 read against the change).

## Files to modify

- `core/crates/keepclone-core/src/application/views.rs`: `admits`,
  `order_key`, `leads`, `archived_count`, their docs.
- `core/crates/keepclone-core/src/application/messages.rs`:
  `ViewFilter::Label` doc; `Card.archived`; `Reply::Counted`.
- `core/crates/keepclone-core/src/application/cards.rs` `card_of`.
- `core/crates/keepclone-core/src/application.rs`: the `Counted`
  answer.
- `core/crates/keepclone-core/tests/application.rs`: the pinning
  tests, beside `each_filter_admits_exactly_what_it_should` (whose
  label assertion stays; it has no archived labelled note).
- `core/crates/keepclone-core/fixtures/golden-path.json`.
- Bindings: `core/bindings/flutter/src/frb_generated.rs` and
  `mobile/packages/keepclone_core/`, regenerated only.
- `mobile/lib/notes/list/open_notes_view.dart`,
  `notes_list_screen.dart`, `selection.dart`,
  `widgets/selection_app_bar.dart`.
- `mobile/test/**`: every `Card(` gains `archived:` and every
  `Counted` `archivedCount:` where the analyzer asks, nothing else; the
  fake core answers `archivedCount`; widget tests for the sections and
  the bar.
- Docs as above.

## Task checklist

- [ ] Baseline: the core and mobile gates below, green, before any edit.
- [ ] Core tests written and seen red against main's code.
- [ ] Core change; core gate green.
- [ ] Bindings regenerated twice; the toolbox's collision check prints
      nothing; `golden_path.rs` green over the edited fixture.
- [ ] Widget tests written and seen red; shell change; mobile gate
      green.
- [ ] Docs made true, trap block written.
- [ ] Release APK from the branch (toolbox rows: `cargo ndk`, then
      `fvm flutter build apk --release`), installed on the emulator;
      the reproducing path of `40-log.md` shows the note under
      `Archive` in its label view.
- [ ] B095 step 6 walked on a label view: long-press a card, back
      clears the selection, back again shows Notes.

## What has to be proven

Each is a claim; the test that proves it is the executor's to design.

- Core: an archived note carrying a label is in that label's view,
  after every live one, under every sort; a trashed one is not; the
  Notes view holds no archived note and the Archive view is unchanged.
- Core: `archived_count` is the number of archived cards in a label
  view, and 0 in Notes, Archive and Trash; a pinned archived note is
  counted there and not in `pinned_count`.
- Core: a card says whether its note is archived, in every view.
- Shell: a label view holding pinned, live and archived notes draws
  `Pinned`, `Others`, `Archive` with each card in its own section; one
  with no archived note draws what it draws today.
- Shell: in a label view a selection of archived cards is offered
  `Unarchive` only, of live cards `Archive` only, a mixed one both;
  `Unarchive` leaves the notes in the view, under `Others`, and its
  undo puts them back; Notes and Archive offer what they did.
- Every pinning test is seen red against the code before the fix.

## Trap block

In `core/doc/architecture/application-api.md`, under "Filters and
orders": a heading stating the claim (a label view is not the notes
filter narrowed by a label: it holds archived notes too, last), a
`trap:` block naming `views.rs` (`admits`, `order_key`,
`archived_count`) and `messages.rs` (`Card`, `Reply::Counted`), then
the prose: why (Keep's label view, the maintainer's decision), that
the Archive section's start is counted like Pinned's end, and that the
batch bar reads `Card.archived` in that view. Format:
`doc/architecture/traps/schema.yml`.

## Boundaries

- `resolve`, `resolve_carried`, `carries`, `resolve_all`, and the
  document crate's `Labels`: unchanged. The probes show they are right.
- `_readLabels`, `_kept`, `_heard`, `_covered` and `OpenNotesView`'s
  open/drain: unchanged. F142's deferral under a route is load-bearing
  (the labels screen's trash-and-restore).
- B090's pull strip and the add guard: unchanged.
- The message change is `Card.archived` and `Counted.archived_count`
  and nothing else; the task runs alone against the bindings.
- Notes, Archive and Trash: what they admit, their order, their
  sections and their batch bar do not change.
- Drag stays Notes-only (`_offersDrag`).
- No note's pinned register is written (D4 is where it stands, not
  what it holds); U014 owns pin versus archive.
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
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
# run twice: the second run moves nothing
# the toolbox's collision check line: prints nothing
grep -n "Notes, and carrying the label" core/doc/architecture/application-api.md
# prints nothing
```

Run cargo with `CARGO_TARGET_DIR` on a warm target if one is shared,
and touch the sources the tests rely on before each build: a shared
target reuses other worktrees' test binaries.

On the emulator: the reproducing path shows the archived note under
`Archive` in its label view on the branch's APK; B095 step 6 passes on
a label view. Both are written in the log with the build's commit.

## Risks

- Fixture churn hiding a change: each edited `Card(` gains `archived:`
  and each `Counted` `archivedCount:`, nothing else, in the tests and
  the golden-path fixture alike.
- A third section over one scroll view: an itemBuilder indexing the
  whole list instead of its slice compiles and repeats cards; the
  widget test asserts each card appears once, in its section.
- The mixed-selection undo: it has to reverse only the ids each action
  applied to, or an undo of `Archive` archives the notes that were
  archived already (harmless) and one of `Unarchive` archives live
  ones (not): the widget test covers the mixed undo.
- The APK carries the previous `.so` if `cargo ndk` was not run first:
  a core fix that does not show on the device is checked against that
  first.
