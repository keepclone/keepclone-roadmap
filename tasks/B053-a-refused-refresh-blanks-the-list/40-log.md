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
