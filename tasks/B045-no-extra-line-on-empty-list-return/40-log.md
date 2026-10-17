# Log — B045

## Preparation

- The evidence named `F113`'s veto row V11; the row is `B041`'s.
  Corrected in `10-description.md`.
- Re-checked after F134: the flash is on main. F134 was the `#` picker in
  checklist rows; a bulleted item is still text in the one body field.
- Measuring the flash away (AC1's second branch) is not expected to
  hold: the documented commit alone (11–17 ms, `editor.md:46`) is about
  a frame, and three reads follow it.
- Found while reading: a character typed inside that round trip is
  refused for its view and, the read's text differing from what it was
  counted in, handed over as unplaced typing (`_burstSentAgain`). Option
  A covers it; option C leaves it.
- The fix is a fork with no obvious default (`30-plan.md`, "Signal").
- 2026-10-09 lead: facts corrected after RFC015's review: the core
  answers this return changed but not automatic (`lines.rs:50` returns
  `finish(document, true)`, which is `Edit::changed()`;
  `tests/operations.rs:308` asserts `!edit.automatic`), and the editor
  re-reads only on automatic, so no re-read follows and there was no
  repair to pin. A scratch widget test at ae32cfc7, deleted afterwards,
  showed it: note "• ", keyboard "• \n", fake core answering as the
  real one (body "", automatic false, caret 0). The field showed
  "• \n" after one frame, after the answer, after settling and 5 s
  later, and no note read was sent. The next keystroke, sent against
  the old view, was refused `offsetOutOfRange` (as the real core does
  when it maps the offset past the body's end); that refusal asked one
  read, the field showed "", and the letter was gone with no message.
  A letter typed before the answer went the same way. So the entry
  above is wrong: the letter is dropped, not handed over as unplaced
  typing. Read from `view_log.rs`, not run: where lines follow the
  item, the letter is not refused but lands at the start of the next
  line. Corrected in `10-description.md`, `30-plan.md` and RFC015.
- 2026-10-18 lead: the maintainer accepted RFC015 option a on
  2026-10-17: a synchronous pure core question, the shell asking the
  re-read itself. The plan's phase 2 was written for it and stands;
  signal closed, components core + mobile, ai_confidence 3 -> 4. Stays
  at backlog; needs a slot, no re-preparing.

## Execution

Branch `fix/B045-no-extra-line-on-empty-list-return`, cut from efe947c0
as the lead's brief said (not from `main`'s tip); the lead ran
`roady task start` and takes `roady task review` and the commit's
permission.

Assumptions in the Definition of done, checked before the first edit:

- `_bodyReported` is the only path a keyboard's `\n` takes into a text
  note: held. `NoteBodyField` is a bare `TextField` with no
  `onSubmitted` or shortcut; the controller's one listener is
  `_bodyReported`.
- `lines.rs:50` is the marker-only branch, answering changed and not
  `automatic`: held (`finish(document, true)` is `Edit::changed()`).
- `FakeCoreClient` with `WithholdingCore` can answer `SplitLine` changed
  with `automatic: false` and hold `Note` reads: held; the new test's
  fake is an `answering` function under a `WithholdingCore`.
- `api.rs` has no `#[frb(sync)]`: held (only `stream_dart_await`,
  `opaque`).
- B044 has not landed: false. B044 is 97c45d62, inside efe947c0 (lead's
  correction). Cutting from efe947c0 satisfies the Boundary that asked
  for a rebase onto B044 before touching `note_body_field.dart` or
  `note_editor_screen.dart`; neither was needed in the end.
- Line numbers in the description are shifted by B044 (`_bodyReported`
  is at :669, `_answered` at :895, `_raised` at :1390); the code is as
  described.

D036 (fold-in from the lead): nothing left to change. 52a4a96a (B226)
already rewrote both `attachments` comments in `messages.rs` (now
:1421 and :1986) and regenerated the Dart, which carries them
(`messages.dart` :156, :1716); its body names D036 without a keyword.
No D036 commit was made: an empty commit would only carry a footer.
Said to the lead as a signal.

Decisions inside the plan's latitude:

- The question is a third member of `CoreClient`
  (`int removedByReturn(String line)`), not a separate interface handed
  to the editor. Every screen already holds a `CoreClient`; a second
  object would have to be threaded through both push sites of the
  editor screen. Cost: every implementer of `CoreClient` (two in `lib/`,
  two shared fakes, five test-file fakes) and of `CoreBindings` (two
  test fakes) gains one line. The seam's docs say three members now.
- The facade's `keepclone_core::removed_by_return` is native-only, as
  the document crate is a native dependency of the facade; the browser
  shell needs it in the page anyway (F099), recorded in `bindings.md`.
- `BridgeCoreClient.removedByReturn` catches a throw from the library,
  logs it and answers 0: a throw inside the keyboard's report would
  stop the editor before it sent the return.
- The shared fake answers from `returnRemoves`, data the test writes,
  and knows no marker (V2).

The tests pass on the first run; the mutations in `50-result.md` show
they can fail.
The scratch probe of 2026-10-09 is reproduced by mutation 1: with the
answer ignored, the field draws "• milk\n• \n" and the next letter is
refused `offsetOutOfRange` and dropped; with a line below, it lands at
the start of that line ("\nxmilk"), which the preparation had only read
from `view_log.rs`.

Rebase (lead's request): main moved while the work ran. 3ff385b1 was
rebased onto 106ba3cb, by hash, with no conflict; the tip is 276aabce.
8d3a6706 (U019) added to `editor.md` that a new note holding only a
marker is kept; the new section here is about a return that ends a
list, and both stay true side by side. Every gate ran again on
276aabce, the regeneration twice: neither run changed a generated file.
D036 is the lead's to close against 52a4a96a, with no commit here.

Second rebase, after review passed at 276aabce: onto a2fa11cf (B126),
by hash, no conflict; tip 176a145b. The suites and the regeneration
(twice, no generated file changed) ran again on it.
- 2026-10-18 lead, review round 1: exit accept (0 findings) at 276aabce, with the reviewer's signal "the lead should not close B045 until the maintainer's handset verdict is in 50-result.md". Not an RFC: the skill says no task waits in review for a step only the maintainer can run; the handset step (V6) stays in 50-result.md under Device check. Gates and the three mutations rerun by the reviewer; every check but the handset could run. Then rebased clean onto a2fa11cf, every suite rerun, tip 176a145b.
