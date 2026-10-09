# T117 plan: one holding fake

Split out of `T063`'s plan on 2026-10-09 (its Part B), unchanged but
for the numbering of the veto rows. The work is in `mobile/test` and
`mobile/CLAUDE.md`; it edits no file in `mobile/lib`.

## Open to veto

| # | Default taken | Why | The other way |
|---|---|---|---|
| V1 | **A task of its own**, ordered after `T079` (and `F133`, see Shared with tasks in flight). `T063`'s V10, taken by the lead | It edits editor test files that tasks in flight edit; `T063`'s app half edits none of them. Together the change was about 35 files, near one executor's context and heavy to review | One task with `T063`: the app half waits for this one |
| V2 | **`mobile/CLAUDE.md`'s rule on where fakes live is widened** to name the holding fake beside `fake_core_client.dart`. The lead's decision, no RFC | A decorator that changes only *when* the shared fake answers is the same case as the exception: one seam, one fake | Keep the rule and the decorators per file |

## Analysis

```yaml
the fakes: 22 decorators in 21 files,
  inventory in 10-description.md.
  notes_list_drag_test nests one inside another, so the shared one wraps
  any CoreClient. open_notes_view_test.dart and sync_clock_test.dart say
  in a comment why theirs is a decorator in the file; that reasoning
  (what is held differs per test) is what a settable predicate answers
```

## Implementation Strategy

```yaml
test/support/withholding_core.dart:  WithholdingCore implements CoreClient
  wraps:        any CoreClient, so two can nest
  withholds:    a settable predicate over Command; holds nothing by default
  send:         asks the wrapped core at once; a picked command's answer
                is that answer, handed over only when let through
  holding:      how many answers are held
  letThrough([which]):  hands over the held answers `which` picks (all
                by default), in the order asked, and keeps holding
  releaseOldest():      hands over the oldest held answer
  release():    hands over every held answer and holds nothing more
```

Each decorator in the inventory that this expresses is replaced by it;
one it cannot express without a new mode stays in its file, and the
result names it and why. `mobile/CLAUDE.md`'s exception sentence names
the holding fake beside `fake_core_client.dart`; the two file comments
arguing for a decorator per file are removed with their decorators.

## Files to Modify

```yaml
mobile/test/support/withholding_core.dart (new)
mobile/test/notes/list/notes_list_drag_test.dart, trash_view_test.dart,
  notes_list_label_test.dart, notes_list_selection_test.dart,
  notes_list_new_note_test.dart, notes_list_screen_test.dart,
  open_notes_view_test.dart
mobile/test/notes/labels/labels_screen_test.dart, label_sheet_test.dart
mobile/test/notes/editor/note_purged_elsewhere_test.dart,
  open_note_editor_test.dart, checklist_editor_test.dart,
  note_checklist_body_test.dart, note_editor_screen_test.dart,
  note_editor_hashtag_test.dart
mobile/test/sync/sync_running_test.dart, sync_clock_test.dart,
  copy_notice_test.dart
mobile/test/auth/account_screen_test.dart, devices_screen_test.dart,
  offer_recovery_kit_test.dart
mobile/CLAUDE.md:  Testing, the exception sentence
```

## Task Checklist

1. Check the assumptions below; a broken one is a line in `40-log.md`.
2. `withholding_core.dart`.
3. File by file, replace the decorator; run that file before the next.
   Claim: no test's title, assertions or expected values change; only
   its arrangement (which class, which call releases).
4. `mobile/CLAUDE.md`'s exception sentence.
5. Product checks, below.

## Boundaries

- **No file in `mobile/lib` changes.** The app's copies are `T063`'s.
- `FakeCoreClient` and `core_harness.dart` do not change; the
  answering fakes (`_Core`, `_Checklist`, their `caretFor`) are
  `T079`'s and stay; `golden_path.dart` replays recordings and is not
  a fake.
- **No test changes what it asserts**: its title, assertions and
  expected values stay.

## Definition of done

Product checks (`doc/toolbox.md`):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree at `68bc4230`, for the executor to check:

- Every decorator in the inventory asks its wrapped core at once and
  delays only the answer.

## Shared with tasks in flight

```yaml
T079 (review, editor fakes answer the caret):
  open_note_editor_test.dart, checklist_editor_test.dart,
  note_checklist_body_test.dart - T079 changes the answering fakes,
  this task the holding decorators beside them
F133 (backlog, prepared, checklist drag):
  mobile/test/notes/editor/note_checklist_body_test.dart (_Gate)
T063 (backlog, the app's copies):
  mobile/test/notes/editor/note_editor_screen_test.dart - T063 the
    delete-forever taps; this task the _Gate decorator
  mobile/test/sync/copy_notice_test.dart - T063 coreIsGone's import;
    this task the _HeldReply decorator
  different lines; a textual merge, either may land first
landed since 68bc4230: F134 (note_editor_hashtag_test.dart's
  _CreateHeld and _MatchingHeld are still there at 3d04d23a) and T062
  (notes_list_selection_test.dart)
```

**Order against T079: T079 first** (`depends_on`). T079 is small and
test-only and corrects assertions in the three editor test files; this
task's claim is that no assertion changes, which is easy to show
against a suite T079 has settled and muddled if T079's corrections
land in the middle of it. This task also waits for F133, or leaves
`note_checklist_body_test.dart` to a last commit after it.

## Risks

- **A decorator with a rule of its own** (`_HeldReply` holds one
  command once; `_HoldingPass` takes a fresh gate per pass;
  `_MintAfter` an outside future). Forcing it into the shared fake
  would change its test's arrangement beyond a rename; the rule in the
  strategy lets it stay, named.
- **Timing.** The list copies hold every answer on one completer, so a
  command sent after `release()` still answers a microtask later; the
  shared fake answers it at once. A test that depended on that hop
  shows as a red test after a `release()`.
