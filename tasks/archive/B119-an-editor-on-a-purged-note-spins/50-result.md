# Result — B119

## Commit

```text
fix(editor): close an editor whose note was deleted forever elsewhere

An editor open on a note another device purged asked the core for it
without end: the pass dropped the session, the read was refused, the
reopen answered NoSuchNote, and the refusal path wanted another read,
pinning the core and the isolate while the screen said nothing.

NoSuchNote naming the editor's note now marks it gone: nothing more is
asked but its one CloseNote, a new note is not discarded, and the
screen closes with every sheet over it and says the note was deleted
forever, adding that what was typed last was lost when an edit was
refused. The list's banner already leads to the copy the pass kept.

Closes B119
```

Branch `fix/B119-an-editor-on-a-purged-note-spins`, tip `b29e8dd`, on
`main` at `f39b230`.

## Summary

The editor treated every refusal but `NoteNotOpen` as "read the note
again". `NoSuchNote` cannot be answered by a read, so a note purged on
another device looped for as long as the screen was open. It is now a
state of the editor — `gone`, reached only by `NoSuchNote` naming its
own note — which stops every ask, and the screen closes on it. No core
source, message or bindings change: the core already reports a purge
under an open editor as `NoteChanged` followed by refusals (`Note` and
`Edit` answer `NoteNotOpen`, the reopen answers `NoSuchNote`), and one
core test now pins that sequence.

Where to look: `_afterRefusal`'s new arm and `_goneForGood`
(`open_note_editor.dart`), `_closeOnceGone` and the `_closingGone`
guards on the other ways out (`note_editor_screen.dart`).

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  gone: set by NoSuchNote naming this note from any read, open, write or
    button, never cleared; acceptsEdits is false once gone, so no send
    gate passes; _reconcileWhenReady, refresh and readAgain ask nothing
  refusedAnAct: an operation other than CaretMoved refused since the
    note was last drawn (_show clears it) — keystrokes, marks, checklist
    and picture operations that reconcile; the sentence's second clause
  leave(): a gone note sends CloseNote once through _closeSession and
    nothing else (no read, no Trash, no discard), ahead of B120's path
mobile/lib/notes/editor/note_editor_screen.dart:
  _closeOnceGone, a listener beside _followTheTrash: takes the messenger,
    navigator and route first, leaves through leave(), pops every route
    above its own and then its own, says the sentence on the app's
    messenger over what is underneath
  _leave, _trash, _confirmDeleteForever: no pop of their own once the
    gone close has started (the route is still mounted during its exit
    animation, and a second pop would take the list); _trash also asks
    nothing once gone after reading the trash window
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  sayItWasDeletedForever (with the private _deletedForeverSentence):
  "This note was deleted forever." and, with an act lost, "... What you
  typed last could not be kept."
mobile/test/notes/editor/open_note_editor_test.dart:
  _Core gains purge(): OpenNote refused NoSuchNote (bounded to 20
  answers, then the loop ends as trouble), Note/Edit/HoldCaret refused
  NoteNotOpen, as the core answers. Nine tests in "a note gone from the
  account ends the asking": the pass, a keystroke behind it, a caret
  move behind it, the first read, a repaint, a new note, an edit refused
  and drawn over (no clause), refresh/readAgain asking nothing once
  gone, another note's NoSuchNote
mobile/test/notes/editor/note_purged_elsewhere_test.dart (new):
  the list under SyncRunning + SyncBanners with the editor pushed over
  it, one fake whose answers can be held and released oldest first: the
  close onto the list with the sentence and the copy's banner leading to
  CopyReviewScreen; no copy, no banner; the label sheet closing with the
  editor, nothing sent; the clause both ways; a new note not discarded;
  back, a confirmed trash and a confirmed delete forever (of a
  trashed note) while the reopen is out, the list still standing; a first read closing the same way
core/crates/keepclone-core/tests/application_rows.rs:
  an_editor_open_on_a_note_purged_elsewhere_is_told_it_moved_then_refused:
  after the purging pass, NoteChanged(Remote) for the note; Note and Edit
  answer NoteNotOpen, OpenNote answers NoSuchNote, CloseNote answers Done
core/doc/architecture/application-api.md:
  the purged open note's refusals as the core gives them (NoteNotOpen to
  a read or an edit, NoSuchNote to the reopen)
mobile/doc/architecture/editor.md:
  new section "A note gone from the account closes the editor" with its
  trap (binds open_note_editor.dart and note_editor_screen.dart), and
  why the other ways out check the closing flag before popping;
  "Command.start closes every editor session" names NoSuchNote as the
  one refusal that ends the screen; "A session is closed by leaving"
  lists the gone note among the ways out
mobile/doc/slices/editor/editor.md:
  the trash line gains its purge counterpart, linking the section
```

## Tests

```yaml
cd mobile && fvm dart format .: clean (0 changed)
cd mobile && fvm flutter analyze: "No issues found!"
cd mobile && fvm flutter test: "+1499: All tests passed!" (baseline 1481, +18)
cd core && cargo fmt --check: clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test: 78 suites ok, 1173 passed, 0 failed, 43 ignored
  (baseline 1172, +1)
cairn arch check: exit 0, the baseline's 10 notices, nothing new
git diff --stat f39b230 -- core: tests/application_rows.rs and
  doc/architecture/application-api.md (the doc by the review's ruling)
git diff --stat f39b230 -- core/crates/keepclone-core/src
  core/crates/keepclone-sync core/bindings mobile/packages frontend: empty
grep import sync/ in mobile/lib/notes/editor: nothing
grep Failure_NoSuchNote in open_note_editor.dart: the new arm
grep "deleted forever" in say_why_disabled.dart: the sentence, both forms
red_first: every pinning test seen failing under a mutation, quoted in
  40-log.md (round 2 adds the double-pop pair and the two low tests); a
  regression of the arm fails on the fakes' bound, not a hang
device: not run here — the emulator has no second client to purge
  from; run on the phone on 2026-09-25, see Device check
```

### For the maintainer's phone batch

```yaml
needs: the phone and a second signed-in client on the same account
1_copy: phone offline; open note N, type a word, leave the editor open.
  Second client: trash N, then delete it forever. Phone online.
  Expect: at the next pass the editor closes to the list with "This
  note was deleted forever."; the banner says the note was deleted on
  another device; Review shows the copy holding the word; the app
  stays responsive.
2_no_copy: phone online; open N, type nothing. Second client: delete
  N forever. Expect: the editor closes with the sentence alone, no
  banner.
```

## Documentation

Updated as listed under Changes. Left alone: `copy_words.dart`,
`SyncPresence`, `CopyNoticeBanner`, `SyncRunning`,
`copy_review_screen.dart` and their docs — the banner was already
raised while the editor is pushed; nothing here acknowledges or hides
the notice. The Google Keep behaviour (closing the editor on a note
deleted elsewhere) is still unverified on a device and is not claimed
in the docs.

## Deviations from the plan

```yaml
premise: a read after the purging pass answers NoteNotOpen, not
  NoSuchNote; NoSuchNote comes from the reopen the NoteNotOpen asks for.
  The core test pins what the core does; the Abstract and AC 7 of
  10-description.md were corrected to match (the lead's ruling); the fix
  is unchanged
screen_tests: all in the new note_purged_elsewhere_test.dart, none in
  note_editor_screen_test.dart (one purging fake rather than two)
two_mutations: "send nothing on the gone path" and "let leave() report
  the discard" do not fail as the plan expected, because dispose's own
  leave() still sends the CloseNote and the gone path reads no discard;
  log has the detail
core_doc: application-api.md corrected, so git diff -- core shows a doc
  beside the test
```

## Findings to file

```yaml
unbounded_reread_on_other_refusals: an Internal or SignedOut refusal of
  the reconcile's read still wants another read at once, with no end —
  the same loop as this task's for every refusal a re-read cannot
  answer (raised at preparation; not folded in)
set_aside_card_editor_closes_onto_the_sync_screen: an editor opened
  from the sync screen's set-aside card (B107's "Open note") closes onto
  the sync screen when its note is gone, where there is no copy banner;
  the sentence lands there, the way to the copy is the list's
rescue_of_queued_keystrokes: what was typed while the purging pass ran
  is in neither note; the sentence says so and nothing keeps it
take_changed_open_notes_doc: the doc comment on take_changed_open_notes
  (core account/notes.rs:494-498) says a purged note "answers NoSuchNote
  to a read"; it answers NoteNotOpen (the session was dropped), and
  NoSuchNote only to the reopen. Core src, outside this task's boundary
```

## Follow-up

The four findings above. Nothing else this uncovered.

## Device check

```yaml
date:    2026-09-25
by:      the maintainer
build:   a debug build of main at 26eabe0, APK sha256
         461aac5d51116b3d16fdd98ba1a854e723551fb84fd4b0cfcb24a382c685bcdd
devices: the Galaxy S23, with emulator-5554 as the second client on
         the same account
frames:  none kept
```

- **1_copy: PASS, with a finding.** After Review on the banner, "The
  kept copy" page offered *Keep both* though only the copy exists;
  filed as `B145`.
- **2_no_copy: PASS.**
