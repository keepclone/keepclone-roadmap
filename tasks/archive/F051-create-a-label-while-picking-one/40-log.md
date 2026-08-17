# Execution log

## 2026-08-15 — agent — started execution

Read `00-meta.yml`, `10-description.md`, `20-prompt.md`, `30-plan.md`, then
`labels_screen.dart`, `app_drawer.dart`, `label_index.dart`,
`label_service.dart`, `inline_label_picker.dart`, `note_service.dart` and
`test/notes/labels_screen_test.dart`.

Confirmed against the code:

- `_CreateLabelRow` is built only `if (!selecting)`, and `_creating` is
  driven by the `_createFocus` listener, so asking for focus is what puts
  the row into its typing state. The plan's three shapes are expressible
  with the widget as it stands.
- The `StreamBuilder<LabelIndex>` sits inside the `Scaffold`, so the app bar
  cannot see `index.active`. Lifting it is what the conditional filter
  field needs.
- No `depends_on`, and nothing else in flight touches `labels_screen.dart`.
- No test in `test/` currently drives `AppDrawer`; the two drawer cases will
  be the first, pumping `NotesListScreen` through the harness.

Branch: `feat/F051-create-a-label-while-picking-one`. Status moved to
`in-progress`.

Next: implement the checklist in `30-plan.md`, steps 1-7, then the tests.

## 2026-08-15 — agent — implemented steps 1-7

Followed the plan's checklist without deviating from it. Two details worth
recording:

- The `StreamBuilder` lift needed no `snapshot.hasData` branch of its own.
  `filtering = selecting && snapshot.hasData && active.isNotEmpty` and the
  create field's `snapshot.hasData && !filtering` are already complements
  once loaded, so the first frame renders the plain title and no create row
  by falling out of the same two conditions rather than a third one.
- The generated sources were missing from the checkout (`lib/_gen` absent),
  so `fvm flutter analyze` reported 1090 errors that had nothing to do with
  this change. `fvm flutter pub get` and
  `fvm dart run build_runner build --delete-conflicting-outputs` fixed it;
  analyze is clean.

## 2026-08-15 — agent — tests

The eight tests the prompt names, and one more. The eight leave
`_createFromField` — the create *field*'s submit in select mode, which is
the only way an account with no labels can create anything — with no
coverage: both create tests tap the offer row instead. The ninth,
`creating from that field puts the label on the note, and the app bar
becomes the filter`, covers that path and with it the plan's second risk,
that the app bar changing shape underneath the user leaves a field neither
mounted nor focused. It does not: the offer row unmounts, the filter takes
the focus it released, and one field is on screen throughout.

`fvm flutter analyze` clean, `fvm flutter test` green at 848 tests.

No documentation change: the label rules in
`frontend/doc/architecture/labels.md` are used here, not altered, and the
first-frame focus guard never bit — it was built in from the start — so
there is nothing for `things-that-bit-us.md`.

Next: `50-result.md`, and status to `review`.

## 2026-08-15 — agent — three changes from the user's review

Back to `in-progress`: the user ran the screen and asked for three things,
all recorded in `10-description.md` as decisions and criteria rather than
kept here.

1. **The create row's icons shift as it wakes.** Confirmed and measured:
   the plus sits 16 from the left edge, the cancel button put its icon at
   28. `padding: EdgeInsets.zero` and tight `constraints` were not enough —
   `MaterialTapTargetSize.padded` inflates a button's *layout* box to 48
   square, not only its hit area, so the icon stays centred in 48. It takes
   all three: zero padding, a 24x48 minimum size, and `shrinkWrap`. The
   test measures the two positions rather than asserting a number.
2. **Rules above and below the field while it is being typed in**, one
   pixel, `colorScheme.onSurfaceVariant` (M3's hint colour, and this app
   sets no `inputDecorationTheme` to move it), full width. The row became a
   `Column` with `CrossAxisAlignment.stretch`, so "edge to edge" is where
   the width comes from rather than something the divider is asked for.
3. **The picker's search field no longer autofocuses.** One line. Both
   surfaces that open select mode go through `openLabelSelection`, so this
   is the whole of select mode, not the more menu alone. The create field
   on an empty account still opens focused — that was the original request
   and nothing about it changed.

`fvm flutter analyze` clean, `fvm flutter test` green at 851.

Next: `50-result.md` again, and status back to `review`.
