# Log

## Execution, 2026-10-11

Under a lead. Branch `fix/B160-keep-undo-after-copy-reviews-late-close`,
cut from 2dbd33b5 (main, with T083).

### The plan's tree assumptions

```yaml
T083 has landed:
  held: true
  shown by: >
    test/support/fake_core_client.dart keeps `_held` as each command is
    sent (`_keepSessions`: OpenNote answered Done adds, CloseNote of any
    answer removes, Start clears) and refuses a read of a note no
    session holds NoteNotOpen. `WithholdingCore.send` hands answers
    over behind `_lastHandedOver`, so `_HeldReply` answers in send
    order.
_readNote the only OpenNote sender, _close the only CloseNote sender:
  held: true
  shown by: >
    grep of openNote( / closeNote( in mobile/lib: copy_review_screen.dart
    has one of each; the others are open_note_editor.dart.
CopyReviewScreen built only in copy_notice_banner.dart, never over an
editor of its notes:
  held: true
  shown by: >
    one constructor call, in copy_notice_banner.dart. The banner is in
    SyncBanners, hosted by notes_list_screen.dart and sync_screen.dart;
    the sync screen is pushed from systemic_hold_banner.dart and
    sync_status_action.dart, both on the list (and trash_view.dart).
    No editor route is under any of them.
OpenNote and CloseNote are lane commands:
  held: true
  shown by: >
    bridge_core_client.dart `_answeredByItsCall` names Devices,
    RevokeDevice and AttachmentBytes only.
The core answers Done to a CloseNote of a note no session holds:
  held: true
  shown by: >
    editor.rs `close_note` -> notes.rs `close_note` -> keepclone-sync
    engine.rs `close`, which removes from a set and refuses only on a
    storage failure. The fake's test "a CloseNote of any note is Done"
    says the same.
```

The `roady task path` warning "plan older than T083's 50-result.md" was
checked through the assumptions above; none was broken by T083's later
result.

### The restated test (plan row 6, checklist 4)

Restated in the scenario where the review's *first* open of the copy is
held, not the re-read one the old test used. In the re-read scenario the
copy is already among the notes to close from the first read, so the
test would pass even if the screen still recorded a note only once its
open answered; only a first open held pins strategy step 1. The re-read
scenario is the one the new test for the first criterion drives. A held
first read keeps the spinner turning, which never settles, so
`_World.pumpReviewStillReading` pumps the route in for a set time.
- 2026-10-11 review round 1 at 8f409a0a: exit back, 1 finding (three comments still name the copy review's late CloseNote as a live cause: editor.md:327, open_note_editor_test.dart:3308, core tests/application_view.rs:109). No RFC. The reviewer ran its own probes. Lead decision: fix all three, the core one a comment only, one line past the Boundaries, with cargo fmt --check as its only core check; open to veto.

## Review round 1

The three places now say a `CloseNote` from any screen ends the
session, and that the copy review closes every note it opened as it
goes and never sends a close later:

```yaml
mobile/doc/architecture/editor.md:327:                    the retired-view list (was false)
mobile/test/notes/editor/open_note_editor_test.dart:3308: a comment
core/crates/keepclone-core/tests/application_view.rs:109: a comment
```

The core line is past the plan's Boundaries ("nothing under core/"); the
lead allowed this one comment. Only `cargo fmt --check` ran on the core:
clean. No build, no clippy. A grep for "late close" and "late
`CloseNote`" over mobile/, core/ and doc/ finds nothing more.

Amended into the task commit: new tip 8c699e80, `Closes B160` kept.
Checks: `fvm dart format .` 0 changed; `fvm flutter analyze` no issues;
`fvm flutter test` +2282, all passed.
- 2026-10-11 review round 2 at 8c699e80: exit accept, 0 findings, 1 nit (editor.md:329 is 106 characters, left as is), no RFC; the diff was comments only, suite not rerun by the reviewer.
- 2026-10-11 lead rebased the branch onto main 171052df with no conflict; new tip 8a53cd6b. Rerun in agent1: dart format 0 changed, analyze no issues, flutter test +2275 all passed, cargo fmt --check clean.
