# Result

## Commit

```text
fix(sync): keep an editor's undo when the copy review goes mid-read

The copy review recorded a note as one to close only once its OpenNote
answered. An open still out when the screen went was closed later, when
it answered, and that late CloseNote ended the session an editor had
opened on the same note in between: Undo emptied on a note being typed
in. The review now records the note as it sends OpenNote and closes it
as it goes; send order puts that close after its own open and before
anything sent later. It never sends a CloseNote afterwards.

Closes B160
```

Committed on the task branch by the executor as 8c699e80, under the
lead's permission (the lead's brief took over the commit, the status changes
and `roady task review`).

## Summary

One screen, `copy_review_screen.dart`. `_readNote` adds the note to
`_opened` before it sends `OpenNote`, sends nothing once the screen has
gone, and no longer closes anything itself. `dispose` closes every note
in `_opened`, as before. The core's contract is untouched.

## Acceptance Criteria

```yaml
1. the order is driven, and the second screen keeps its session:
   evidence: >
     new test "a note the review was still opening as it went stays
     open for the screen that opened it next" (copy_notice_test.dart).
     The review's OpenNote of the copy is held, the review is left by
     back, a second OpenNote of the copy is sent through the same
     client, then the held answers are released. It checks that the
     core answers a read of the copy (the session is held) and that no
     CloseNote of the copy follows the second open.
   red at the base (2dbd33b5 screen, new test):
     "Expected: a Reply that: is a Reply_NoteRead
      Actual: <Reply.refused(failure: Failure.noteNotOpen(noteId:
      copy-1))>
      Reason: the editor's session, its undo and carets, is still held"
     copy_notice_test.dart:770
   green after the fix: passes in the full run.
2. no session left open when no one else holds the note, an open still
   out included:
   evidence: >
     the test at ~716 restated as "a note still opening when the review
     is closed is closed as the review goes, and nothing is sent once
     it opens". The review's first OpenNote of the copy is held, so the
     copy is only recorded by the send; back; release. It checks a
     CloseNote of the copy comes after its OpenNote, that no command is
     sent once the held answer comes in, and that a read of the copy is
     refused NoteNotOpen (no session held).
   red at the base:
     "Expected: <3>  Actual: <4>
      Reason: a close sent later would end another screen's session"
     copy_notice_test.dart:743
   also: "both sessions are closed when the screen is popped" (~807)
     and "a read still under way when the review is closed opens
     nothing after it" (~692) pass unchanged.
3. the doc:
   evidence: >
     mobile/doc/architecture/sync.md, a new paragraph after "The answer
     does not stay as first drawn": the review closes, as it goes,
     every note it sent OpenNote for, never later, and why send order
     makes that safe; the late-close clause removed from the paragraph
     before it. editor.md no longer names the late close as a cause.
     Under core/ only one test comment changed (allowed by the lead);
     the core's code and application-api.md are unchanged.
4. mobile gates clean: see Tests.
```

## Changes

```yaml
mobile/lib/sync/copy_review_screen.dart: >
  _opened takes a note when OpenNote is sent, refused or not; _readNote
  sends no OpenNote once unmounted and no CloseNote at all; doc
  comments on _opened, dispose and _readNote say the rule and why send
  order holds it.
mobile/test/sync/copy_notice_test.dart: >
  one new test (criterion 1); the ~716 test restated (criterion 2);
  _World gains pumpReviewStillReading (the review pushed with its first
  read held, pumped for a set time since a spinner never settles) and
  readsCopy (a read of the copy asked of the fake core directly);
  pumpReview shares _pushReview with it; imports core_editor.dart.
mobile/doc/architecture/sync.md: >
  the closing rule and its reason, replacing the sentence about the
  late close.
mobile/doc/architecture/editor.md: >
  the retired-view list says a CloseNote from any screen ends the
  session, and that the copy review never sends a close later.
mobile/test/notes/editor/open_note_editor_test.dart: >
  the comment on closesTheSession, reworded the same way.
core/crates/keepclone-core/tests/application_view.rs: >
  the comment on closed(), reworded the same way; one comment past the
  Boundaries, allowed by the lead; `cargo fmt --check` clean.
```

## Tests

```yaml
cd mobile && fvm dart format .:      0 changed of 263 files
cd mobile && fvm flutter analyze:    No issues found
cd mobile && fvm flutter test:       +2282, all passed (at 8c699e80)
cd core && cargo fmt --check:        clean (the one comment)
red run, base screen + new tests:    +2280 -2, the two new tests only
by hand / device:                    none; the plan names none
```

## Documentation

`mobile/doc/architecture/sync.md` and `editor.md` updated. "closes both
on the way out" (sync.md ~518) was left as it is: it still reads true.
Under `core/` one test comment changed; no code, no application-api.md,
no ADR.

## Follow-up

None.

Noticed: the guard `if (!mounted) return null;` at the top of
`_readNote` is not reachable today (every caller checks `mounted` or is
cancelled at `dispose`); it is there because an open sent after
`dispose` would now never be closed, the invariant the fix rests on.

## Noticed by the review

- `mobile/doc/architecture/editor.md:329` is 106 characters long and was not re-wrapped.

Accepted tip after the lead's rebase onto `171052df`: `8a53cd6b` (the reviewed change, unchanged in content).
