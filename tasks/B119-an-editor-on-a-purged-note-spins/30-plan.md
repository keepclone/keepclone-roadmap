# Plan — B119

Planned against `main` at `0cddf6b`. Line numbers are at that commit.

## Analysis

Ranked by what the person sees.

```yaml
1_the_spin (mobile, the cause):
  open_note_editor.dart:804-816 _afterRefusal: NoteNotOpen -> notOpen;
    every other failure, NoSuchNote included, -> refused
  open_note_editor.dart:537-586 _reconcileNow: a refused Note/OpenNote
    lands in _afterRefusal (570-571), which wants a reconcile, and the
    finally (575-585) runs _reconcileWhenReady (530-535) again; nothing
    gates a note that is gone, so the read repeats without end
  open_note_editor.dart:214-230 open(): a first read refused NoSuchNote
    takes the same path (225-226)
  open_note_editor.dart:1265-1283 refresh(): the same, from a repaint
  reach: B088's review, a fake refusing 500 times gave 501 reads in one
    pumpAndSettle; refusing forever pinned flutter_tester at 100% CPU

2_the_dead_screen (mobile): nothing closes or says anything
  note_editor_screen.dart:215-229 _followTheTrash is the only listener
    that reacts to a remote change of standing, and it reads `trashed`;
    `isOpen` stays true on the last note drawn, so the fields keep
    drawing a note the account no longer holds
  note_editor_screen.dart:188-201 _leave: the one way out; leave() then
    pop. leave() (open_note_editor.dart:239-250) reports a discard for
    a just-created empty note and sends Trash, which a gone note would
    answer NoSuchNote (swallowed by _asked, 269-275) — the discard
    snackbar would still be said

3_the_window (core, as built; not changed here):
  application.rs:146-152 dispatch takes &mut self; 276-301 pass holds it
    across sync_pass().await, so a keystroke sent after SyncPass was
    dispatched waits for the whole pass
  account.rs:282-286 sync_pass -> refresh_after (321-332) ->
    refresh_open_notes -> notes.rs:464-491 refresh_open_note: a note the
    pull forgot drops its session and is reported changed
  notes.rs:512-520 take_text_changes: the queued Edit answers NoteNotOpen
    (editor.rs:142-150 absorb_unseen is its first step)
  notes.rs:374: every edit the core took is stored at once, so the copy
    B088 takes inside the pull holds everything sent before the pass
  application.rs:289-293: NoteChanged(note, Remote) then NoticeRaised
    (rows.rs:163-176) go out with the pass's reply, before any command
    queued behind it is answered

4_the_banner (mobile, already right):
  sync_running.dart:92-97 re-reads the notices on NoticeRaised;
    SyncRunning wraps the whole open phase (sync_running.dart:14-17), so
    it runs while the editor is pushed over the list
  widgets/sync_banners.dart:33 + widgets/copy_notice_banner.dart: the
    list's first sliver shows DeletedElsewhere's sentence
    (copy_words.dart:26-33) and Review opens the copy's review

5_edges:
  mobile/doc/slices/editor/editor.md:80-88: the editor reaches nothing
    of sync; the banner, copy_words and SyncPresence are sync's
  core editor.rs:86-92 close_note: CloseNote drops the note's view log
    and every anchor it held before asking the account, so a gone note
    still needs its one CloseNote
  the editor is pushed from the list (notes_list_screen.dart:332, 371)
    and from the set-aside card (sync/widgets/set_aside_card.dart:252)
```

**Message change: no.** Every fact the fix reads is on the wire
today: `CoreEvent::NoteChanged`, `Failure::NoSuchNote { note_id }`,
`Failure::NoteNotOpen`, and `CoreEvent::NoticeRaised` for the banner.
`Account::take_changed_open_notes` (notes.rs:494-503) documents the
pair as the design — "one report that it moved, one refusal, and no
second kind of event". No `messages.rs`, bindings or
`packages/keepclone_core` change, so no runs-alone slot.

**B116 changes nothing here.** Its same-pass pull after a refused push
reaches an open editor as any tombstone-bearing pull does; its plan
says so (B116 `30-plan.md`, "The editor is `B119`'s", and its gate
line `git diff --stat -- … mobile   # empty`). The exit flush it leaves
without a pull means the tombstone comes with the next pass, which the
editor meets the same way.

**The old client** (read-only reference) did not loop and did not
close: `frontend/lib/notes/domain/editor_session.dart:322-331` leaves
the last state on screen for a null note, and its comment's "the
screen is about to close" has no code behind it. The copy was said on
the list's banner only (`notes_list_screen.dart:144-152`); a sentence
the editor said on its way out landed over the list
(`note_editor_screen.dart:700-719`).

**Google Keep: unverified.** The review reports that Keep closes the
editor and returns to the list; not observed on a device for this task.

## Implementation Strategy

```text
SD — B119, a tombstone reaches an open editor (the default)

person        editor (OpenNoteEditor        core (Application)         SyncRunning
              + NoteEditorScreen)                                        + list
  | types 'ab'  |                                |                          |
  |------------>| Edit a, Edit b --------------->| applied, stored          |
  |             |           SyncPass (clock) --->| pull: tombstone for n    |
  | types 'c'   | Edit c ------ waits behind --->|  copy k of n (holds ab)  |
  |             |                                |  forget n, drop session  |
  |             |<- NoteChanged(n, Remote) ------|-- NoticeRaised(n->k) --->| reads notices
  |             |<- Edit c: NoteNotOpen ---------|                          | banner ready
  |             |   (a refused edit: 'c' unkept) |                          |
  |             | OpenNote n ------------------->|                          |
  |             |<- NoSuchNote(n) ---------------|                          |
  |             | [gone] stop asking; lock       |                          |
  |             | CloseNote n ------------------>| log + anchors dropped    |
  |             | close own route (+ above)      |                          |
  |<-- snackbar: "This note was deleted forever. What you typed last could  |
  |              not be kept."                                              |
  |<------------------ banner: "A note you had changed here was deleted on  |
  |                    another device, so your changes were kept as a new   |
  |                    note."  [Review] -> the copy                         |

variants:
  nothing typed during the pass: NoteChanged -> Note n -> NoSuchNote ->
    [gone]; the sentence has no second clause
  nothing owed on n: no copy, no NoticeRaised, no banner; the editor
    closes with the sentence alone
  first read (no pass): OpenNote n -> NoSuchNote -> [gone], same close
```

**Gone is a state of the editor, reached only by `NoSuchNote` naming
its note.** `_afterRefusal` gets an arm for `Failure_NoSuchNote` whose
`noteId` is this editor's; it marks the editor gone and wants nothing.
Gone stops every further ask — `_reconcileWhenReady` does not run, no
send gate passes (`acceptsEdits` is false once gone) — and notifies
once. It is a flag of its own and **not `_closed`**: `_closeSession`
reads `_closed`, and the gone path must still send its one
`CloseNote` (core `editor.rs:86-92`). The editor also keeps whether an
`Edit` other than `CaretMoved` was refused since the note was last
drawn, which is the only thing the second clause reads.

**The screen closes itself on gone.** A listener beside
`_followTheTrash` takes the messenger and the navigator before
anything is awaited, leaves through the same `leave()` every exit uses
(with no discard reported for a gone note), removes the editor's route
and every route above it (a sheet, the delete question, the picture
viewer), and shows the sentence on the app's messenger so it lands
over whatever is underneath, as the old client's trash sentence did.

**Nothing in `sync` changes.** The banner is already raised by
`SyncRunning` from the pass's `NoticeRaised` while the editor is up;
the editor learns no copy id.

Shapes rejected on the way:

```yaml
retry_with_backoff: still asks for a note that cannot come back
lock_in_place_with_a_sentence (a, as F140 for a trashed note): a
  trashed note can be restored from the screen; a purged one leaves a
  screen with nothing to do on it, and the banner's Review is already
  the one road to the copy
lock_and_offer_the_copy (c): needs the editor to match NoticeRaised or
  read the notices, a second road to the copy beside the banner's; the
  editor reaches nothing of sync today
rebind_the_editor_to_the_copy: would carry the refused keystrokes (the
  field against the copy's text), but the note id changes under the
  person, the shell would be deciding content the review exists to
  decide, and there is a copy only when an edit was owed
core_applies_an_edit_for_a_dropped_note_to_its_copy: the edit names a
  view of a session that no longer exists; a new rule in the core for
  a window one pass wide
a_new_event_saying_the_open_note_is_gone: the pair NoteChanged +
  NoSuchNote is the documented report; a second kind of event is what
  take_changed_open_notes rules out
treat_every_refusal_of_the_read_as_final: wider than this task (an
  Internal or SignedOut refusal of the reconcile's read loops the same
  way); raised as a finding at preparation, not folded in
```

## Files to Modify

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  the gone state and its getter; the NoSuchNote arm in _afterRefusal;
  the gate in _reconcileWhenReady and acceptsEdits; whether an edit was
  refused since the last draw; leave() reports no discard when gone
mobile/lib/notes/editor/note_editor_screen.dart:
  the listener that closes the route (and those above it) and says the
  sentence on the app's messenger
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  the sentence, with and without its second clause
mobile/test/notes/editor/open_note_editor_test.dart,
mobile/test/notes/editor/note_editor_screen_test.dart:
  the editor's and the screen's tests below
one widget test file hosting SyncRunning + SyncBanners with the editor
  pushed over them (in test/sync/copy_notice_test.dart's world, or a
  new file beside the editor's tests; the executor's choice)
core/crates/keepclone-core/tests/application_rows.rs:
  one test pinning the contract the shell reads (no src change)
mobile/doc/architecture/editor.md:
  a section with a trap block (binds open_note_editor.dart and
  note_editor_screen.dart): a note gone from the account closes the
  editor; and the "Command.start closes every editor session" section's
  "Nothing else in the failure set is treated as a defect" made true
  again by naming NoSuchNote as the one that ends the screen
mobile/doc/slices/editor/editor.md:
  the sentence under "What it owns" that says a note trashed elsewhere
  locks in place gains its purge counterpart
```

## Task Checklist

1. Baseline: run the mobile and core gates below at `0cddf6b`; record.
2. Core test first (it pins the premise): after a pass that purges an
   open note, `NoteChanged` names it; `Note` and `OpenNote` answer
   `NoSuchNote`; `Edit` answers `NoteNotOpen`. Reuse
   `an_open_note_purged_elsewhere` (`application_rows.rs:284-301`).
3. The editor's tests, red first:
   - (a) after `NoSuchNote` for its note, the `Note`/`OpenNote`/`Edit`
     count for that note stops growing; the one `CloseNote` on the way
     out is the only command after. The fake bounds its own refusals so
     a regression fails on the count and the test ends.
     *Mutation a reviewer repeats:* map `Failure_NoSuchNote` back to
     `ReconcileReason.refused` in `_afterRefusal` — the count fails.
   - (a') the same from a first read (`open()`), and from `refresh()`.
     *Mutation:* gate only the reconcile path — the first-read case
     fails.
   - `NoSuchNote` naming **another** note (a label or sheet refusal)
     does not end this editor. *Mutation:* drop the `noteId` match.
4. The screen's tests:
   - (b) pushed over `SyncRunning` + `SyncBanners` on one fake: the
     pass's `NoteChanged(Remote)` and `NoticeRaised(DeletedElsewhere)`
     raised, reads answering `NoSuchNote`, `Notices` answering the
     notice → the editor's route is gone, the snackbar sentence is
     shown, and `copyNoticeSentence(NoticeCause.deletedElsewhere)` is
     on the list. *Mutation:* remove the close — the editor is still
     found.
   - with the label sheet (or the delete question) open over the
     editor, gone closes both and sends no `Trash`/`AddLabel`.
     *Mutation:* a single `pop` — the editor stays under the closed
     sheet.
   - (c) an `Edit` refused `NoteNotOpen` after the `NoteChanged`, then
     `OpenNote` refused `NoSuchNote`: the sentence carries "What you
     typed last could not be kept."; gone with no refused edit: it does
     not. *Mutation:* always (or never) add the clause — one of the two
     fails.
   - a just-created, empty note that is gone says no "Empty note
     discarded" and sends no `Trash`; `CloseNote` is sent exactly once.
     *Mutation:* send nothing on the gone path — the `CloseNote` count
     is 0; or let `leave()` report the discard — the sentence appears.
5. Implement the editor (open_note_editor.dart), then the screen and
   the sentence, until 3-4 are green.
6. Docs: the editor.md section with its trap, the Command.start
   sentence, the slice page's line.
7. Gates below; `50-result.md` with the proposed commit, the findings
   under Follow-up, and the phone check for the maintainer's batch.

## Boundaries

```yaml
no_core_source_or_message_change:
  core/crates/**/src, core/bindings, mobile/packages/keepclone_core are
  not touched; the one core change is a test in application_rows.rs.
  A wire or message change would need the runs-alone slot, and nothing
  here needs one
editor_reaches_nothing_of_sync:
  no import of lib/sync from lib/notes/editor; the editor does not match
  NoticeRaised or read the notices; copy_words.dart, SyncPresence,
  CopyNoticeBanner, SyncRunning and copy_review_screen.dart are
  untouched — the banner is already raised while the editor is up
one_exit:
  _closeSession / leave() stay the only way a session ends ("A session
  is closed by leaving, and by nothing else"); the gone path sends its
  one CloseNote (core editor.rs:86-92 drops the view log and anchors
  there) and does not reuse _closed as the gone flag
only_NoSuchNote_for_this_note_ends_it:
  NoteNotOpen still reopens (the Command.start trap), ViewOutOfDate
  still re-reads, NoteInTrash still drops the keystroke and locks;
  every other refusal keeps today's path — its unbounded retry is a
  finding, not this task
the_trash_lock_is_F140s:
  _followTheTrash, trashed, sayItWasMovedToTrash and the trashed-note
  tests do not change behaviour
no_acknowledge:
  nothing on this path acknowledges or hides the notice (ADR-0027)
frontend_is_read_only:
  git diff 0cddf6b -- frontend is empty
no_backoff_timer:
  no timer or delay is added to the reconcile
```

## Definition of done

```sh
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze          # No issues found!
cd mobile && fvm flutter test             # all green
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cairn arch check                          # clean

git diff --stat 0cddf6b -- core           # only tests/application_rows.rs
git diff --stat 0cddf6b -- core/crates/keepclone-core/src core/crates/keepclone-sync core/bindings mobile/packages frontend   # empty
grep -rn "import '.*sync/" mobile/lib/notes/editor   # nothing
grep -n "Failure_NoSuchNote" mobile/lib/notes/editor/open_note_editor.dart   # the new arm
grep -n "deleted forever" mobile/lib/notes/editor/widgets/say_why_disabled.dart   # the sentence
```

Plus, recorded in `50-result.md` for the maintainer's phone batch
(the emulator has no second client to purge from):

```yaml
needs: the phone and a second signed-in client on the same account
  (a second phone, or any client that can delete forever)
1_copy: phone offline; open note N, type a word; editor left open.
  Second client: trash N, then delete it forever. Phone online.
  Expect: at the next pass the editor closes to the list, the sentence
  shows, the banner says the note was deleted on another device;
  Review shows the copy holding the word. The app stays responsive.
2_no_copy: phone online; open N, type nothing. Second client: delete
  N forever. Expect: the editor closes with the sentence alone, no
  banner.
```

## Risks

```yaml
closing_over_a_sheet: a route pushed over the editor (label sheet,
  more sheet, delete question, picture viewer) holds callbacks on the
  gone note; shown by the sheet test in 4, and by any Trash/AddLabel
  sent after gone
messenger_after_the_route: the sentence taken from a context whose
  route is gone throws or lands nowhere; shown by (b) finding the
  sentence over the list
the_first_read_case_closes_at_once: a card tapped a moment after its
  purge opens and closes the editor in one breath; acceptable, and the
  sentence says why (veto row 4)
a_refusal_counted_as_lost_typing_that_was_not: settled — the clause
  counts a refused `Edit` whose operation is not `CaretMoved`; a caret
  move carries nothing the person wrote. A refused mark or heading
  counts (it is what they did last); the (c) test uses a typed
  character
fake_ordering: the fake raises events synchronously in send(); the
  bridge posts a pass's events before its reply and before any queued
  command's answer. A test that raises NoticeRaised after the reads
  would still pass; the result names the order the test used
```

## Open to veto

| # | Default taken | Alternative | Why the default |
|---|---|---|---|
| 1 | The editor closes to the screen underneath (Keep's, as reported; unverified) | Lock in place with a sentence, as F140 does for a trashed note | A purged note has nothing left to do on its screen; the banner already leads to the copy |
| 2 | The copy is reached only through the list's banner | The editor offers "Open the copy" before closing | One road to the copy, the review's; the editor stays clear of sync |
| 3 | "This note was deleted forever." | "This note was deleted on another device." | True of every NoSuchNote, the first-read case included; the banner already says "another device" where it is known |
| 4 | A first read answering NoSuchNote closes the same way | Draw "no longer in your notes" in place, with Back | One behaviour for one fact |
| 5 | Keystrokes queued behind the pass are not rescued; the second clause says so, only when an edit was refused | Rescue them into the copy (a core change, or rebinding the editor) | A window one pass wide; either rescue decides content outside the review |
| 6 | One core test pins NoteChanged + NoSuchNote/NoteNotOpen after the purge | No core test (mobile only) | The shell's fix rests on that contract and no test pins it today |
| 7 | B119's `depends_on` stays empty | Depend on B116 | Nothing here reads B116's change; both land on main independently |
