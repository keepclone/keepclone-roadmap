# Log

- 2026-10-10 lead: the preparer reported a signal: "the task says this screen already shows the trouble over the notes. It does not ... fixing only the part that throws the notes away changes nothing the person sees." Lead decision, no RFC: option 2 (a banner with the sentence and Try again where the sync banners sit) is the default, open to veto, because the title the maintainer placed in v2.1 says the notes stay on screen, the banner borrows the sync banners' place and look, and Keep never hides notes on a failed refresh. Frames land for the maintainer's veto.

## Execution

Base: `4e846639` (main with B052). Branch `fix/B053-a-refused-refresh-blanks-the-list`.

Assumptions, checked against `4e846639`:

- B052 landed and `_recoverFrom` is as on `17dc452d`: held. `git diff 17dc452d 4e846639` on `open_notes_view.dart` touches `open`, `_openThenDraw`, `_drain` and the gate fields; `_recoverFrom` and its reset are unchanged.
- The reset is the only place outside `showAnother` that empties `_cards`: held. `grep "_cards = "` finds the field, `showAnother`, `_redraw`'s splice and the reset.
- The notifier test's `_Account` can refuse the re-opened view's count: half held. `refusingEverythingBut` makes every other id answer `NoSuchView`, but `refusingCountWith` refuses every id, so it would refuse the dropped view's count with that failure before any `NoSuchView`. Extended the test's own `_Account` with `refusingCountOf` (one id) and `goneOn` (a count that throws, a core that is gone). `test/support/` is untouched.
- Nothing in `mobile/test/` asserts a refused list read with notes held shows `TroublePanel`: held. The only list-read sentence asserted outside the list is `auth/no_secret_is_rendered_test.dart`, whose view is refused at open, with nothing held; it passes unchanged.
- U015 and F154 do not touch these files: held; no open plan on the board names them.

Judgement calls inside the plan:

- The banner's icon carries no `semanticLabel`. The plan's look names the systemic hold banner, whose icon is named; here the sentence already says what went wrong, and a name on the icon would be read before it as a second statement of the same thing. Try again is a `TextButton` named by its text.
- The trouble panel is now chosen by "trouble and no cards held". The `isOpen` spinner check stays after it: cards are only ever held while a view id is held, so a trouble over held cards always reaches the banner.
- `NotesViewTrouble`'s doc said "Three cases and no fourth" over an enum of two; corrected while updating that comment (a finding in code the task touches).

Evidence before the change: the four notifier tests that claim the cards are kept failed on the base notifier (`Actual: ()` / `Actual: <0>`); the two that claim a recovery that succeeds or a Try again after it draws only the re-opened view passed on the base too (they guard that dropping the reset changed nothing else). The four screen tests that claim the banner failed with the base `notes_list_screen.dart` and `trash_view.dart` put back (no `NoteCard` drawn, no `Try again` button); the two "nothing held shows the panel" tests passed on the base too, as the plan expects (the panel was already what showed).

## Review round 1

- 2026-10-10 reviewer, at `eeeeff32` (base `4e846639`), own worktree. Exit: accept. No finding that blocks.

Gates, run:

```text
cd mobile && fvm flutter analyze    No issues found!
cd mobile && fvm dart format .      Formatted 249 files (0 changed)
cd mobile && fvm flutter test       +2174: All tests passed!
cairn arch check                    no findings
```

Mutations, each restored after its run (`git status` clean at the end):

| Mutation | Went red |
| --- | --- |
| the three resets put back in `_recoverFrom` | 4 notifier tests: keeps its cards and both section ends when the re-opened view is refused; ... dropped too; ... core is gone; holds its cards while the re-opened view is counted |
| `_body` shows the panel on any trouble (`if (trouble != null)`) | 3 list screen tests (over notes held; its Try again; names its Try again at font scale 2) and the trash "read refused over cards held" test |
| the banner's Try again calls nothing | the list "its Try again draws the list" test and the trash "read refused over cards held" test |

Own probe, written in the worktree and deleted: a re-opened view whose count answers (2 cards, nothing pinned or archived) and whose window is refused. Passed: 4 cards kept, `pinnedCount` 1, `archivedCount` 1, `trouble` refused; `showAnother` after it clears the trouble. With the reset put back it failed.

Six cases, derived from `open_notes_view.dart` and `_body` at the tip:

1. View dropped, re-open refused, notes held: `_stopWith` before `_viewId` changes; cards and both section ends as they were; banner over the cards; Try again redraws the dropped id, meets `NoSuchView` and re-opens.
2. The same with nothing held: `cards` empty, so the panel, not the empty-account sentence.
3. Re-open answers, its first count or window refused: `_cards`, `_pinnedCount`, `_archiveStart` are written only after the window answers, so the old cards keep their own section ends; banner; Try again redraws the re-opened id with `mayReopen: true`.
4. Try again while another refusal lands: `retry` clears the trouble and joins the drain already running, whose loop draws the full range again; either the trouble comes back over the same cards or the draw clears it. Cards are never emptied, so it is the banner or nothing, never the panel.
5. A refused trash read while an Undo is pending: the snackbar stays; Undo is its own command; the resume after it drains nothing new, and the core's change event for the view draws it and takes the banner down, or the banner stays with its Try again. Delete forever on a held card the core no longer has answers with its own sentence.
6. `showAnother` with the banner up: cards, section ends and trouble cleared and notified first, so a spinner, then the new view or the panel; an in-flight answer for the old id fails its generation check. No old card under the new title.

No case leaves a section end pointing past the held cards, or a stale list without Try again.

Boundaries: the diff touches only the plan's files plus the new banner widget and the two slice docs. `_spliced`, B052's gate, `showAnother`, `_recoverFrom`'s order, `lib/sync/`, `TroublePanel`, the labels, editor and devices screens, `test/support/` and `pubspec` are untouched. The sentences are `_sentenceFor`'s.

Frames: the banner sits first in the scroll view in the list and above "deleted after" in the trash, in light and dark. With a systemic-hold banner it stands first, both on `errorContainer` with a line between them: two notices about two things, in the order the plan gives, not two competing states. At font scale 2 nothing clips; the banner's text grows about 1.5 times, not 2, because `MaterialBanner` caps its content at 1.5 (Flutter's `_kMaxContentTextScaleFactor`), as it does for the sync banners. The semantics test finds Try again as a button with a tap action.

Executor's choices:

- No screen-reader name on the banner's icon: right. The icon only repeats what the sentence says. The sync banners' names add a category ("Sync problem"); here a name would only say "error" before the sentence says it.
- The `NotesViewTrouble` comment fix ("Two cases and no third"): right; the enum has two cases.

Docs: `notes-list.md`, the list slice page and `meta.yml` are true at the tip; no "used to", "no longer" (other than "the core no longer holds this view", which describes the present state) or "before" about the old behaviour.

Acceptance criteria: 1 shown (4 notifier tests red under mutation 1, and the probe); 2 shown (list and trash tests red under mutations 2 and 3; the "nothing held" tests guard the panel, which the base also showed); 3 shown (first notifier test); 4 shown (gates above).

Noticed, nit: the rewrapped `why:` in `mobile/doc/slices/list/meta.yml` leaves line 101 at 87 characters among lines of about 70.
- 2026-10-10 lead: review round 1 at eeeeff32, exit accept, 1 nit (an 87-character line in the list slice's meta.yml; rewrapped by the lead). Rebased onto d212fdda in agent1, no conflict, tip d0b92e99; analyze, format, fvm flutter test (2185 passed, 0 failed) and cairn arch check run again. Accepted. Frames under artifacts-eeeeff32/ are open to veto on row 1.
