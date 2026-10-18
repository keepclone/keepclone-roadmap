# Do not say the note changed when it did not

# Abstract

When typing cannot be added to a note, the editor says "This note
changed while you typed. What you typed last could not be placed." with
a Copy button. In one rare case, caused by a fault in the app's core,
the note did not change at all, so the first sentence is untrue. There
the editor should say only that the typing could not be placed, and keep
Copy.

# Context

Found in `B152`'s execution, 2026-09-27 (its `50-result.md`, Findings,
"The bound's sentence is the moved one"); read again at 0901209e.

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  1142-1151 _burstSentAgain: hands the typing over when
            !stands (the note moved)  ||  note.view == _resentAgainst
            (the bound: the read hands over the view the last resend
            named). One hand-over, nothing saying which case it was
  415-426   takeUnplacedTyping: the typing, once
mobile/lib/notes/editor/note_editor_screen.dart:410-418
  _sayWhatCouldNotBePlaced: the one caller
mobile/lib/notes/editor/widgets/say_why_disabled.dart:175-199
  sayTypingCouldNotBePlaced: "This note changed while you typed. What
  you typed last could not be placed." + Copy
mobile/doc/architecture/editor.md:369-372 (the resend trap):
  "the read hands over the view the last resend named: a core refusing
  the view it handed over. Said as moved"
```

The bound is reached only through a core defect. The core never gives
out a view number twice for a note (ADR-0043 r4; the floor in
`core/crates/keepclone-core/src/application/editor.rs`), so a read
handing over the view a resend was just refused for is a core refusing
its own answer. Rare, but the sentence then tells the person their note
changed when nothing did.

ADR-0043 r6 asks only that the app "says so and offers the typed text to
copy"; its prose says the app "says the typing could not be placed". The
second sentence alone meets it. No ADR changes.

The reference: Google Keep has no refusal of this kind and never shows a
sentence about the person's typing. The bar is that what the app says
is true.

`B200` (in progress) turns the offer into a banner with Copy and Dismiss
and changes what Copy hands over, in the same functions. This task lands
after it and changes only the words said in the bound's case.

Decided (defaults open to the maintainer's veto, `30-plan.md`):

- **The bound's words:** "What you typed last could not be placed." The
  second half of today's sentence, alone.
- **When both hold** (the text moved, and the view is the bound): said
  as moved, which is then true.
- **Everything else as the moved case:** the same form B200 lands,
  Copy when something was typed, none for a burst that only deleted.

# Goal

When the bound is what stopped the resend and the note's text did not
move, the editor says that what was typed last could not be placed,
with Copy as in the moved case, without saying the note changed.

# Acceptance Criteria

- A burst whose resend the core refuses for the view it just handed
  over, over a note whose text did not move, is said as "What you typed
  last could not be placed." alone. Nothing said claims the note
  changed.
- In that case Copy still hands over what was typed, and a burst that
  only deleted is said without Copy.
- A note that moved under the burst keeps today's sentence, in every
  case B152 and B200 cover.
- The resend trap in `mobile/doc/architecture/editor.md` says what the
  bound's case says.
- The mobile gate (`fvm dart format .`, `fvm flutter analyze`,
  `fvm flutter test`) is clean.

# Evidence

- `mobile/lib/notes/editor/open_note_editor.dart:1142-1151, 415-426`,
  `mobile/lib/notes/editor/widgets/say_why_disabled.dart:175-199`,
  `mobile/doc/architecture/editor.md:369-372` at 0901209e
- `B152`'s `50-result.md`, Findings; its `40-log.md` (the bound's
  probe)
- ADR-0043 r4 and r6; `core/crates/keepclone-core/src/application/
  editor.rs` (the floor: a view number is never given out twice)
- The editor test "a resend refused again for the view the read handed
  over is not sent a third time, and what was typed is handed over"
  (`mobile/test/notes/editor/open_note_editor_test.dart:1006-1024`)
  stages the bound today
