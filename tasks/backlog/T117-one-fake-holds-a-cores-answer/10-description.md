# Let every mobile test hold a core's answer through one shared fake

# Abstract

About twenty mobile test files each write their own fake that holds a
core's answer back until the test lets it go; five of them are the same
class, copied. A developer who needs a held answer copies one more, and
a fix to how holding works reaches one file only. One shared fake
beside `fake_core_client.dart` would serve them all.

# Context

Split out of `T063` on 2026-10-09 (its Part B). `T063` keeps the app's
copies — the question, the panel, the sentences — and edits no test
fake. The two meet only in two test files, at different lines.

The inventory, re-read at `68bc4230` (2026-10-09), and still true at
`3d04d23a`:

```yaml
fakes that hold a core's answer until the test lets it go (test/):
  _Withholding, the same class five times: notes/list/notes_list_drag_test,
    trash_view_test, notes_list_label_test, notes_list_selection_test,
    notes/labels/labels_screen_test
  the same idea with another name or more control: _Withholding
    (note_purged_elsewhere_test), _Holding (open_notes_view_test,
    notes_list_new_note_test, open_note_editor_test,
    checklist_editor_test, sync/sync_running_test), _Gate
    (note_editor_screen_test, note_checklist_body_test), _SettingsHeld,
    _HeldSettings, _CreateHeld, _MatchingHeld (2), _HeldReply,
    _HoldingPass, _MintAfter (2)
```

**Where it lives.** `mobile/CLAUDE.md` keeps fakes in the test file,
with `test/support/fake_core_client.dart` and its harness the one
exception; a decorator that changes only *when* that fake answers is
the same case as the exception (one seam, one fake), and the rule is
widened to say so. The shared one goes in `mobile/test/support/`
(`F110`), which the `core` slice owns and every test may use.

Decided (lead, 2026-10-09, open to veto, no RFC): widening that rule
is inside this task, since the work is the test fakes written once.

**Order.** `T079` first: it corrects assertions in three of these
files, and this task's claim is that no assertion changes, which is
easy to show against a suite `T079` has settled.

# Goal

One fake that holds a core's answer, used wherever the copies were.

# Acceptance Criteria

- One fake in `mobile/test/support/` holds the answers to the commands
  a test picks until the test lets them go; the decorators in the
  inventory that it expresses use it, and any left in its file is
  named in the result with why. No test changes what it asserts.
- `mobile/CLAUDE.md`'s testing rule names it beside the shared fake.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `T063`'s preparation (2026-10-09): the inventory above, and its
  veto row V10, which recommended this split
- `mobile/CLAUDE.md`, Testing: the exception for
  `test/support/fake_core_client.dart`
- `mobile/test/support/` — `F110`'s shared test support
- `open_notes_view_test.dart` and `sync_clock_test.dart`: the comments
  arguing for a decorator per file
