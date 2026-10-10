# Log — T083

- 2026-10-10 prepared from main 052267e9 against the tree T061 leaves; depends_on T061; three phases. The preparer reported row 7 as a signal: "lane order makes the editor's waits (attach before read) unprovable by fakes, which editor.md ~585 relies on. Options: strict order (my pick), a named opt-out, or keep free order." Lead decision, not an RFC: strict send order stands, since ADR-0038 writes it; no user is affected and no rule is broken. Phase C rewords the editor.md sentence to rest on the transport's order instead of the editor's own wait, and names the wait as unproven by tests. Open to veto.

## Phase A

Executed under a lead, from main 86f316a7 (holds T061), branch
`test/T083-test-fakes-refuse-what-the-core-refuses`. The lead took over
`roady task start` / `review` and the store commits.

Assumptions, checked against 86f316a7:

- T061 landed: held. `FakeCoreClient` answers through `plainly`;
  `label_sheet_actions.dart` and `notes_list_screen.dart` send
  `actOnNotes`; `core_notes.dart` still has `trash`, `restore`,
  `deleteForever`, and `open_note_editor.dart` sends all three (529,
  2073, 2107-2112).
- Every fake answering `Note` is built on `FakeCoreClient` or wraps
  one: held. The other `CoreClient` implementations are `_HeldReply`
  and `_InOrder` (wrap one), `_HeldStart`, `_Failing`, `_Silent`
  (answer no `Note`), and `WithholdingCore` (wraps one).
- The app sends `Note` only through `CoreEditor.note`, after
  `openNote`: held. Reads at `open_note_editor.dart` 432, 578, 1030,
  2138, 2157 and `copy_review_screen.dart` 186; 432/1030 and 186 follow
  an `openNote`, the others run on a session the screen opened.
- `_answeredByItsCall` names exactly `Devices`, `RevokeDevice`,
  `AttachmentBytes`: held (`bridge_core_client.dart` 141-146). These
  are still sent after `_lastAnswered`; phase C's concern.
- The document crate gives an empty line no spans: held
  (`application/editor.rs` 998 maps `line.text.spans()`).
- Only `sync_screen_test.dart` 218 sets `notesWaitingForRoom` outside
  `status_fixture.dart`: held; `core_times_test.dart` 125 sets it empty.

What happened:

- The plan's risk "red count unknown" came out at zero. The shared
  session rule alone left the whole suite green (+2244). So it was
  checked the other way: with a hand-made editor mutant that closes
  before its leave-time read, `notes_list_new_note_test.dart` turns
  two tests red under the rule and stays green without it. Neither the
  mutant nor the switched-off rule is in the change.
- A `Start` empties the held set whatever it answers. Read in
  `application.rs` `start`: `close_every_editor` runs before the reply,
  and a refused start leaves "every editor closed"
  (`application/session.rs` 249-252).
- The copy world's `_read` still refuses a note missing from `notes`
  (a note gone since its open) with `NoteNotOpen`, as before. Only the
  open set went.
- `notes_list_new_note_test.dart`'s fake holds one note, and only once
  `CreateNote` made it. A `Trash`, `Restore` or `DeleteForever` of any
  other note, or of that one before it was made, is refused
  `NoSuchNote`. The plan named only `Trash` for this file, but the
  criterion names all three, so all three are refused.
- The plus test in `notes_list_screen_test.dart` now also checks the
  editor's `Title` field. Without that check, no test there showed
  whether the editor opened.

## Phase B

Same executor and branch, after phase A's commit b0fe73e8.

Assumptions phase B needs, checked against b0fe73e8:

- `BridgeCoreClient.send` never throws, and its reply fails: held
  (`bridge_core_client.dart` 121-140; the reply is a future chained on
  `_lastAnswered`).
- `FakeCoreClient.send` calls the answer synchronously, so a throwing
  answer throws out of `send`: held.
- The `StateError` sites in core fakes: held as listed, with three
  differences. `notes_list_label_test.dart`'s site is at 87, not ~122;
  its other `StateError` at 103 ("the sheet sends label actions only")
  guards the test itself, like `note_editor_screen_test.dart` 2614, so
  both stay. `label_sheet_actions_test.dart` still has its site after
  T061 (195), plus a `readRefused(StateError)` at 268 that stands for
  what a core call failed with. `copy_notice_test.dart`'s is at 1565.
- `aStatus` defaults `queued` to 0 and ignores `notesWaitingForRoom`:
  held. `sync_screen_test.dart` 210-226 is the one test that sets
  waiting notes.
- `lineSaying('')` and `aNote(body: '')` build one empty span: held.
  The only other empty span is `note_text_test.dart` 59, which tests
  a mapping over an empty span on purpose. It is not a fixture, so it
  stays.

What happened:

- B1 alone (the failed reply instead of a throw) turned nothing red:
  +2261, all passed (`T083-b1-test.txt`). So no screen sends a command
  without handling its failure, at least in the tests that make an
  answer throw.
- B1 to B3 together: +2262, all passed (`T083-b2-test.txt`); the one
  extra is the new test of B1.
- A replayed walk's order check still throws out of `send`. It is the
  test failing. As a failed reply it would be caught by a screen's
  catch-all and logged, so the test could pass. The boundary also
  keeps that check as it is.
- `note_pictures_test.dart`'s `attachThrows` is typed `CoreUnavailable?`
  as well as `removeThrows`, so neither can be set to anything else.

## Phase C, first executor: blocked before the first test run

- Worktree `.claude/worktrees/agent-ad4210a4a8d63bd7b` under the
  `keepclone` checkout, branch at 0c4283b8. Its `mobile/` has no
  `.fvm` and no `.dart_tool`, so the first `fvm` call links the SDK and
  fetches packages. The permission classifier refused
  `fvm flutter test` twice and `fvm flutter pub get` once, each as
  "Modify Shared Resources". No test ran; the branch is unchanged.
- C1 was written but not run, and is not in the branch: send order for
  lane commands; `Devices`, `RevokeDevice` and `AttachmentBytes` wait
  for the answers sent before them, and nothing waits for theirs.
- A reading the plan needs corrected: its claim "a reply beside the
  lane does not wait" does not match the bridge. `BridgeCoreClient`
  dispatches those three after `_lastAnswered`, so each waits for every
  lane answer sent before it; only the commands after it do not wait
  for it. The criterion says "as they do over the bridge", so the fake
  should follow the bridge.
- The lead confirmed that reading: the plan's sentence did not hold,
  and the fake copies the bridge.
- The lead then sent this executor to the worktree that phases A and B
  used (`agent-aa64fb5211ae33ad7`). Switching it to the task branch was
  refused twice. `git -C` was refused by the worktree isolation, which
  allows git only in the agent's own worktree. `cd` and then
  `git switch` was refused by the classifier, again as "Modify Shared
  Resources". Still blocked; nothing changed in either tree.

## Phase C

Run by the phase A and B executor in its own worktree, on the task
branch from 0c4283b8. The blocked executor's C1 draft was taken as it
stood. It hands each command to the inner fake at once, as the plan's
C1 says, and holds only the hand-over of the answer.

The plan's sentence "a reply beside the lane does not wait" did not
hold. `BridgeCoreClient` sends `Devices`, `RevokeDevice` and
`AttachmentBytes` after `_lastAnswered`, so each waits for every answer
sent before it. Only the answers sent after it do not wait for it.
`WithholdingCore` copies the bridge, and `withholding_core_test.dart`
has one test for each half.

The new order alone turned 14 tests red, out of 2272
(`T083-c1-test.txt`). Every red is a test that pinned an order the
bridge never produces. None is an app bug.

Restated (12):

- `trash_view_test.dart`, 4 tests: "a window that lands after the
  screen went…", "a window refused after the screen went…", "a refusal
  that lands after the trash was left…", "a destination chosen during
  the run…". The held answer holds the reads the next screen sends, so
  that screen's spinner never settles. The step taken while the answer
  is held now draws a frame instead of settling (`_choose` and `_pump`
  take `settle: false`). The first test's name adds "nor do the reads
  sent after it".
- `phase_route_test.dart`, 2 tests:
  - "a settings read that answers once Settings is open…" waits out
    frames instead of settling while the read is held.
  - "a reply for an opening that ended…" is now "…, answered while the
    account opens again, asks nothing over the new opening". In send
    order the new opening's question cannot show before the old reply
    is handed over. So the test checks there is no question while the
    reply is held, and exactly one after.
- `note_purged_elsewhere_test.dart`, 2 tests ("a trash / a delete
  forever confirmed while the reopen is out…"). The more sheet reads
  the note before it opens, and that read now waits behind the held
  reopen. So the sheet and its question are opened before the pass
  lands, and the confirm still comes while the reopen is out.
- `note_editor_hashtag_test.dart`, "a create answered after another
  device trashed the note puts no label on it…". The create now
  answers before the read the trash asked for, so the editor sends
  `AddLabel`. The fake took it, where the core refuses `NoteInTrash`
  for every write into a trashed note (`application.rs`
  `writes_into_the_note`). The fake now refuses it the same way, and
  the test checks that no label was taken, instead of checking that no
  `AddLabel` was sent. The token stays, the field is read-only, and the
  trash sentence shows, as before.
- `open_note_editor_test.dart`, "a repaint that reads the trash does
  not lock ahead of the keystrokes in flight". The pin's answer waits
  behind the held keystroke, so the test no longer awaits it before
  the release.
- `copy_notice_test.dart`, 2 tests ("a read still under way / a note
  still opening when the review is closed…"). Keep both leaves the
  review only once its acknowledgement answers, and in send order that
  is after the held read. The review is now closed with Back, which
  waits on no answer, so the read is still out when the screen goes.

Removed (4), each because it relied on an order the bridge never
produces:

- "a remote edit arriving before the anchor does carries the caret
  through the change". The read the remote edit asks for is sent after
  the `HoldCaret`, so it cannot answer before it.
- "a burst whose read lands on a locked editor is not sent past the
  lock, and the field keeps it". The lock came from a `HoldCaret` sent
  after the read. In send order its failure lands after the read.
- "an edit refused after the lock landed asks no read". The edit was
  sent before the read whose refusal is the lock, so its refusal lands
  first.
- "a read in flight when a button act locks the editor neither takes
  the lock away nor draws its answer". The read was sent before the
  act, so it answers before the act's refusal locks the editor.

Also changed:

- `copy_notice_test.dart`: `_HeldReply` is built on `WithholdingCore`,
  so its held reply holds every later one. Its comment no longer says
  a later read can finish first. "…whichever read answers last" is now
  "…while the first read is still out", because in send order the
  later read always answers last.
- `phase_route_test.dart`: `_HeldStart` answers each command only once
  the ones before it have, as the bridge does.
- `sync_clock_test.dart`'s held `SyncPass` and `SyncNow` stay. They
  stand for the clock's own command still being out, which can happen
  over the bridge while the core is busy. None turned red.
- `mobile/doc/architecture/editor.md` ~585: the attach-before-read
  decision now rests on the send order (ADR-0038). It says the
  editor's own wait is not shown by any test.
- No transition flag was needed (step C6): the order is the only
  behaviour.

## Rebase onto main

The three commits were rebased onto 52a4a96a (main, with B226) with
`git rebase 52a4a96a`, and stay as three commits, A, B, C.

- Conflicts: none. B226's new `plainly` arm and `plainHttpConfirmed`
  arguments merged without one.
- New tip: 23f4f7f5 (A 5b194afa, B 40a07017, C 23f4f7f5).
- `fvm dart format .`: 0 files changed.
- `fvm flutter analyze`: No issues found.
- `fvm flutter test`: +2270, all passed (`T083-rb-test.txt`). That is
  2268 plus B226's own tests.
- 2026-10-10 review round 1 at 23f4f7f5: exit back, 3 findings (two removed editor tests carried claims the bridge can still produce; core.md says the fake opens a session as the core does, but the core also opens one on CreateNote; the comment at open_note_editor.dart 563-566 is now false). No RFC. The reviewer could not run its own probes: the classifier refused fvm twice in its fresh worktree; it checked on paper, plus cargo fmt and clippy. Lead decision on the comment: fix it, comment only, one line past the Boundaries; open to veto.

## Review round 1

Folded into the phase C commit with `git commit --amend`, so the task
stays three commits and `Closes T083` stays on the last.

- **F1, two removed tests rewritten for send order.** Both are back
  under their old names.
  - "a burst whose read lands on a locked editor is not sent past the
    lock, and the field keeps it". The keystroke's own `HoldCaret` goes
    out before the read its refused edit asks for, and meets a stopped
    core. So the editor is locked while the read is held.
  - "a read in flight when a button act locks the editor neither takes
    the lock away nor draws its answer". The `SetPinned` is held and
    refused, and a remote change is raised while it is out, so the read
    goes out behind it.
  - Each pins its guard. Removing `unreadable ||` from
    `_burstSentAgain` turns the first red (2 operations sent, not 1).
    Removing `|| _writeRefusal != null` from `_reconcileNow` turns the
    second red (`unreadable` false). Both edits were reverted. The other
    two removals stand.
- **F2, the comment.** `open_note_editor.dart` 562-566 now says the
  decision rests on the send order (ADR-0038), and that the editor's
  own wait is kept but no test can show it. Comment only, no code: the
  lead allowed this one change under `mobile/lib/` past the Boundaries.
- **F3, a session on `CreateNote`.** `FakeCoreClient` now holds a
  session over the id a `CreateNote` answers, as the core does
  (`account/notes.rs` `create_note` → `hold_session`). The fake's
  comment and the heading in `mobile/doc/slices/core/core.md` say so.
  A new test in `fake_core_client_test.dart` shows a read after a
  create answered.
- **The two small points.** `_HeldStart` (`phase_route_test.dart`) and
  `_InOrder` (`note_pictures_test.dart`) both put an error handler on
  each reply, which hid a failed reply nobody awaits. Both now chain
  through a completer of their own, as `BridgeCoreClient` does.
  `_InOrder` also sends `AttachmentBytes` beside its order now, as the
  bridge does. No test turned red from either change.
- New tip: be50edda (A 5b194afa, B 40a07017, C be50edda).
- `fvm dart format .`: 0 files changed. `fvm flutter analyze`: No
  issues found. `fvm flutter test`: +2273, all passed
  (`T083-r1-test.txt`). That is 2270, plus the two rewritten tests,
  plus the `CreateNote` test.
- 2026-10-11 review round 2 at be50edda: exit accept, 0 findings, 1 note (the hashtag test's labelsPut == 0 check cannot fail from the app's side), no RFC. The reviewer ran its own probes from slot agent3.

## Second rebase onto main

The three commits were rebased onto 061fb618 (main, with B049, B127
and B177) with `git rebase 061fb618`. They stay as A, B and C, with
`Closes T083` on C.

- Conflicts: none. The lead expected one in `phase_route_test.dart`.
  Git merged it without one: B049's and B177's changes there touch
  other lines than phase C's two restated tests, `_openFromTheDrawer`
  and `_HeldStart`.
- New tip: 2dbd33b5 (A fb23bc61, B 571d976d, C 2dbd33b5).
- `fvm dart format .`: 0 files changed.
- `fvm flutter analyze`: No issues found.
- `fvm flutter test`: +2281, all passed (`T083-rb2-test.txt`). That is
  2273 plus the tests main gained.
