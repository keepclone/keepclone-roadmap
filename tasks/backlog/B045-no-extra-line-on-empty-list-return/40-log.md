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
