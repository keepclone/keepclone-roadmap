# Execution Log

## 2026-08-13 — agent — execution started

**Action.** Read `00-meta.yml`, `10-description.md`, `20-prompt.md`,
`30-plan.md`, `roadmap/schema.yml`, `roadmap/instructions.md` and
`frontend/CLAUDE.md`, then the code the task names: `NoteEditorScreen`,
`EditorSession`, `LabelsScreen`, `LabelChipInput`, `sort_order_sheet.dart`
(the repository's one existing bottom sheet), `relative_time.dart`,
`NoteSortOrder` (the enum-with-label pattern), `test/support/test_harness.dart`
and `test/notes/note_editor_screen_test.dart`. Re-read the editor sections of
`frontend/doc/architecture.md` and the milestone's ordering rationale.

**Findings.**

1. `depends_on` is empty and nothing this task needs is unbuilt. `F007`
   (trash), `F014` (colour), `F008` (checkboxes), `F015` (attachments),
   `F022` (search in note) are all still `ready`/`backlog`, which is what
   makes the placeholders the deliverable rather than a shortcut.
2. The working tree had no `lib/_gen`, so `fvm flutter analyze` reported 881
   issues before a single edit. `fvm dart run build_runner build
   --delete-conflicting-outputs` fixes it; the baseline is then clean.
   Not a defect — `_gen` is generated and not committed.
3. The screen already resolves read-only once, at the top, and passes it
   down (`attentionFor(status, noteId)`), so the bar has an existing seam to
   join rather than a new question to answer.

**Reasoning.** The bar is presentation only: every entry behind it is either
a placeholder or an existing screen, so no domain, data or sync code is
touched. Sheets follow `sort_order_sheet.dart` — a top-level `show…` function
that returns the *choice*, with the caller acting on it — which keeps the
"which of these is built" decision in one place instead of scattering
`Navigator` calls through five sheet rows.

**Next.** Write the bar and its three sheets, then the tests.

## 2026-08-13 — agent — undo, redo and labels leave the app bar

**Action.** Removed the `Undo`, `Redo` and `Labels` `IconButton`s from
`AppBar.actions`. Pin and archive stay there.

**Reasoning.** The goal puts undo and redo *in the bar* and labels *in the
more sheet*. Leaving the app-bar copies would give one screen two controls
for each of three actions, which is a defect the task would be introducing,
not a scope it is keeping. What remains at the top — pin and archive — is
also what Google Keep keeps there. `F005` moves labels again, under the note
body; this is the shape until then.

Not stated in the acceptance criteria either way, so it is recorded here as a
decision rather than as an instruction being followed.

## 2026-08-13 — agent — what "shown when history exists" resolves to

**Action.** Undo and redo appear as a pair when either stack is non-empty,
each enabled only when its own stack is.

**Reasoning.** Per-control visibility makes the bar's other buttons jump
sideways the first time anything is typed and again on every undo, since
`canRedo` is only ever true directly after an undo. The pair appearing once
and then staying is the reading that matches both the criterion's phrasing
("undo and redo … when history exists", one clause covering both) and Keep,
which greys them rather than hiding them individually.

## 2026-08-13 — agent — delete opens the placeholder rather than nothing

**Action.** `Delete` in the more sheet opens the not-yet-implemented dialog,
like every other unbuilt entry.

**Reasoning.** "Delete stays inert until the trash is wired" is satisfied —
nothing is deleted, no row is written, `F007` still owns wiring it. The
alternative reading, a disabled row, contradicts the criterion above it
("each unbuilt one opens a plain not-yet-implemented dialog") and says less:
a greyed row tells the user nothing about whether the feature is missing or
merely unavailable for this note.

## 2026-08-13 — agent — the bar takes facts, not the session

**Action.** `EditorBottomBar` takes `noteId`, `lastEditedAt`, `canUndo`,
`canRedo`, `onUndo`, `onRedo` and `enabled` rather than the `EditorSession`.

**Reasoning.** `LabelChipInput` beside it already works this way, and it is
what lets the bar's widget test drive it with plain values instead of
standing up a session, a database and a sync module.

## 2026-08-13 — agent — the more sheet's title reuses `relativeTime`

**Action.** The title is `Edited ${relativeTime(lastEditedAt, DateTime.now())}`,
and `relative_time.dart`'s doc comment no longer claims sync is its only
caller.

**Reasoning.** One phrasing for "how long ago" across the app, and no second
opinion about when a note was last edited. `intl` is not a dependency and
`F024` owns localisation, so an absolute clock time would prejudge how that
task formats one. The clock is read at the point of use rather than injected:
the fact under test is which timestamp the title is built from, and a note
created in the test's own body is "just now" without a fake clock.

**Next.** The widget tests, then the architecture doc, then validation.

## 2026-08-13 — agent — validation

`fvm dart format .` reports 202 files, 0 changed. `fvm flutter analyze` finds
no issues. `fvm flutter test` is **608 passed, 9 skipped**; the skips are
`test/integration/`, which skips itself when no backend is listening. The
baseline taken before the first edit — after generating `lib/_gen` — was 592
passed, 9 skipped, so the 16 new tests are the whole difference and nothing
that passed before fails now.

`30-plan.md` was rewritten against the code: it now carries the two
decisions above, the strategy, the file list and the risks, and its
checklist is ticked. Its "position 26 of 34" was stale and is now 37 of 45,
matching the milestone.

Documentation updated in the same pass: a new **"The editor's bottom bar, and
its deliberate placeholders"** section in `frontend/doc/architecture.md`, and
`relative_time.dart`'s doc comment, which claimed sync was its only caller.
No ADR was edited, and nothing here decides anything an ADR covers.
`doc/prototype.md` was deliberately left alone: colour, search, attachments
and the trash are still unbuilt, and a placeholder that says so does not make
its checklist wrong.

**Next.** `50-result.md`, and `status: review`.
