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
