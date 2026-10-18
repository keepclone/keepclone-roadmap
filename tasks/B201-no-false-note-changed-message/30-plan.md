# B201 plan

Prepared 2026-10-18 at main `0901209e`, while `B200` is in progress on
the same functions. Mobile only: no core, message or binding change.
Every open question is closed by a default below; none carries a
signal. ADR-0043 r6 ("says so and offers the typed text to copy") is
met by the shorter sentence; no ADR changes.

**Lands after `B200`** (`depends_on`). Line numbers below are at
`0901209e`; B200 moves them. The executor reads the tree B200 left.

## Open to veto

| # | Default | Why | The other choice |
|---|---|---|---|
| 1 | In the bound's case the editor says "What you typed last could not be placed." and nothing more. | It is the half of today's sentence that is true there. ADR-0043's prose says the app "says the typing could not be placed". No new words. | Add a reason or an instruction, such as "…could not be saved. Copy it and type it again." New words in a v2.1 fix. |
| 2 | When the text moved and the read also hands over the bound's view, it is said as moved. | The note changed is then true. The split reads only whether the text moved. | Say the short sentence whenever the bound's view comes back. It hides a change that did happen. |
| 3 | The editor hands the screen the typing together with whether the note moved, in one take-once value from `takeUnplacedTyping` (a record). | One value cannot disagree with itself, and B200 keeps the hand-over take-once. | A second getter, `unplacedBecauseMoved`, read beside the take. Two fields that must be cleared together. |
| 4 | The bound's offer takes the same form as the moved one: B200's banner with Copy and Dismiss when something was typed; a burst that only deleted is said without Copy, as B200 says it. | Only the words are wrong today. The form is B200's decision, and a second form for a rare case is code nobody sees. | A plain snack bar for the bound, since it is rare. Its typing would again be lost to the next sentence, which is what B200 fixes. |

## Analysis

### What the code does today (0901209e)

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  275-278   _resentAgainst: the view a burst was last sent again against;
            set at 1156, read at 1145, nowhere else
  280-281   _unplaced: String?, what takeUnplacedTyping answers
  415-426   takeUnplacedTyping: hands it over once; its doc names only
            the moved case
  1106-1162 _burstSentAgain; the doc (1117-1118) says "So is a burst
            refused again for the view the last resend named"
  1142-1151 stands = every touched field's read text equals the text
            the burst was counted in;
            if (!stands || note.view == _resentAgainst) _unplaced = ...
mobile/lib/notes/editor/note_editor_screen.dart:
  410-418   _sayWhatCouldNotBePlaced: takes the typing, calls
            sayTypingCouldNotBePlaced; doc names the moved case only
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  175-199   sayTypingCouldNotBePlaced(context, {typed}): the one
            sentence; doc names the moved case only
mobile/doc/architecture/editor.md:
  360-368   "it is not:" (the moved case and its sentence)
  369-372   the bound: "Said as moved, and nothing is sent a third time"
mobile/test/notes/editor/open_note_editor_test.dart:
  1006-1024 the bound staged: the fake refuses the resend for the view
            it handed over; checks the hand-over is '!'
mobile/test/notes/editor/note_editor_screen_test.dart:
  454-513   group "typing the note moved under is said, and handed over"
  2130      _couldNotBePlaced, the sentence's text
  2472-2473 _Note.refusesTheNextEdit: one refusal, then edits are taken;
            every read hands over view 0
```

So the bound and the moved case leave the editor as the same string,
and the screen cannot tell them apart.

### Why the bound means the note did not move

The core never gives out a view number twice for a note while the app
runs (ADR-0043 r4). `Editors` keeps a floor and raises it past every
retired log (`core/crates/keepclone-core/src/application/editor.rs`,
around 94-110 and 172-184). So a read handing over the view a resend
was just refused for is the core refusing its own answer: a defect. In
that read `stands` is true when the text is the burst's counted-in
text, which is then the note as it was. Only the bound's half of the
condition is wrong to say as moved.

```text
SD  the bound, the note unmoved (after the change)

 person   editor (field "Oat milk!")               core (defective)
  "!" ──▶ Edit(v0, Insert 8 "!") ───────────────▶ refused: view retired
          read ─────────────────────────────────▶ "Oat milk", v1
          stands; _resentAgainst := 1
          Edit(v1, Insert 8 "!") ───────────────▶ refused ViewOutOfDate v1
          read ─────────────────────────────────▶ "Oat milk", v1
          v1 == _resentAgainst, stands: not moved
          draws "Oat milk"; hands over ("!", moved: false)
 screen   "What you typed last could not be placed."  Copy · Dismiss
```

### What B200 leaves for this task, and the lines both touch

B200's plan (Boundaries) keeps the sentence's words and leaves the
bound's case here. B200 changes, in the same places:

```yaml
open_note_editor.dart:
  _typedIn: one line per place (B200's; B201 does not touch it)
  _burstSentAgain 1145-1150: B200 keeps the decision and the join;
    B201 adds whether the note moved to what is kept there
  takeUnplacedTyping's doc, _burstSentAgain's "kept for the screen to
    hand over": B200 rewrites the words; B201 adds the bound's case
say_why_disabled.dart sayTypingCouldNotBePlaced: B200 makes it a
  banner (Copy, Dismiss) and changes _copy; B201 picks the sentence
note_editor_screen.dart _sayWhatCouldNotBePlaced: B200 may touch its
  doc; B201 passes whether the note moved
editor.md 360-373 and 409-412: B200 rewrites the Copy line and the
  "only copy" paragraph; B201 rewrites the bound's entry (369-372)
the screen test group 454-513 and the editor test group: both add
  tests there
```

## Implementation Strategy

1. `open_note_editor.dart`: `_unplaced` and `takeUnplacedTyping` carry
   the typing and whether the note moved (default 3), set in
   `_burstSentAgain` from `!stands` (default 2). Still handed over once.
   Doc comments on `_unplaced`, `takeUnplacedTyping` and
   `_burstSentAgain` say both cases.
2. `say_why_disabled.dart`: `sayTypingCouldNotBePlaced` takes whether
   the note moved and says today's sentence when it did, "What you typed
   last could not be placed." when it did not (default 1). The form,
   Copy, Dismiss and the delete-only shape stay as B200 leaves them
   (default 4). Its doc names both cases.
3. `note_editor_screen.dart`: `_sayWhatCouldNotBePlaced` passes it
   through; its doc names both cases.
4. `mobile/doc/architecture/editor.md`: the bound's entry (369-372) says
   the read is drawn, and the screen says only that what was typed could
   not be placed, with Copy as in the moved case, because the note did
   not move. "Nothing is sent a third time" and "the whole bound" stay.

Rejected on the way: the other choices in the veto table. One more:
deciding the sentence in the screen by comparing the drawn text with
the field before the read. The screen does not hold the counted-in text,
and the editor already computes `stands`.

## Files to Modify

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  _unplaced, takeUnplacedTyping, _burstSentAgain's assignment; their docs
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  sayTypingCouldNotBePlaced: the bound's sentence; its doc
mobile/lib/notes/editor/note_editor_screen.dart:
  _sayWhatCouldNotBePlaced: passes whether the note moved; its doc
mobile/test/notes/editor/open_note_editor_test.dart:
  the takeUnplacedTyping checks follow the new value; the claims below
mobile/test/notes/editor/note_editor_screen_test.dart:
  the group at 454; _Note may need to refuse more than one edit
mobile/doc/architecture/editor.md:
  the bound's entry in the resend trap
```

## Task Checklist

1. Check the assumptions below against the tree B200 left.
2. Write the claims below as tests; run them at the base and record
   which are red.
3. Steps 1-3 of the strategy.
4. Step 4.
5. The gate; record each red claim's mutation in `40-log.md`.

Claims each test must prove. The executor picks the mutation. Widget
claims drive the real `NoteEditorScreen` over the shared fake core
(`test/support/`, T117). The bound is a core defect, so the test that
stages it says so in a comment, as the editor test at 1006 does; every
other refusal stays the one the core gives (T083).

```yaml
screen (note_editor_screen_test.dart):
  the bound, the note unmoved: the burst and its resend are both
    refused for the view, the text unchanged. The short sentence is
    shown, today's sentence is not, and Copy hands over what was typed.
    Red at the base
  the bound, a burst that only deleted: the short sentence, no Copy
  kept as they are: the moved case's sentence, Copy and the delete-only
    shape; the trash's sentence for a note now in the trash; B200's
    claims
editor (open_note_editor_test.dart):
  the bound with the text unmoved hands over the typing marked as not
    moved; nothing is sent a third time (today's test at 1006, extended)
  a moved burst hands over its typing marked as moved (any of today's
    moved tests)
  the bound's view handed over with text that moved is marked as moved
    (default 2)
  the hand-over is still taken once
```

## Boundaries

- **`_burstSentAgain`'s decisions do not change**: which bursts are sent
  again, which are handed over, the bound itself, the lock, gone and
  trash guards. Only what is kept for the screen gains whether the note
  moved.
- **What Copy hands over does not change.** `_typedIn` and its shape are
  B200's.
- **The moved case's words stay**: "This note changed while you typed.
  What you typed last could not be placed."
- **The form stays B200's**: banner, Copy, Dismiss, the clipboard
  failure, the delete-only shape. Only the words in the bound's case
  change.
- **No core, message or binding change**: nothing under `core/`,
  `mobile/packages/`, `mobile/lib/core/`.
- **No other slice and no other sentence** is touched.
- **`test/support/` is not changed to stage the defect.** A core that
  refuses its own view is staged in the test file's own fake (`_Note`
  or `_Core`), not in the shared fake every screen relies on.
- **No ADR changes.** ADR-0043 r6 already allows the shorter sentence.
- **No log line carries the typing** (mobile/CLAUDE.md, Logging).
- **Nothing new a person can do** (v2.1).

## Definition of done

Product checks (doc/toolbox.md, mobile/CLAUDE.md):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

Assumptions about the tree. The executor checks them before the first
edit:

- `B200` is done and merged. `sayTypingCouldNotBePlaced` shows a banner
  with Copy and Dismiss, and its sentence is still today's.
- `takeUnplacedTyping` has one caller in `mobile/lib/`,
  `note_editor_screen.dart`'s `_sayWhatCouldNotBePlaced`.
- `sayTypingCouldNotBePlaced` has that one caller.
- `_resentAgainst` is set and read only in `_burstSentAgain`.
- The sentence's text appears in `mobile/lib/` only in
  `say_why_disabled.dart`, and in `mobile/test/` only as the screen
  test's `_couldNotBePlaced`.
- The screen test's `_Note` refuses one edit (`refusesTheNextEdit`) and
  hands every read over at view 0.
- The core never gives out a view twice for a note (ADR-0043 r4, the
  floor in `core/.../application/editor.rs`), so the bound is reached
  only through a core defect.

## Risks

- **B200 lands in a shape its plan did not name** (another signature,
  another place for the sentence). What shows it: the first assumption
  fails. Adapt to B200's shape; the words and the split are this
  task's, the form is not.
- **The short sentence gives no reason.** In the bound's case there is
  none the person can act on; Copy is what they need. What would show
  it: a report that the sentence confused someone. The case needs a
  core defect.
- **A fake that reuses view 0** (the screen's `_Note`) reaches the
  bound in any test that retires the view twice without moving the
  text. The real core does not (r4). What shows it: an existing screen
  test whose sentence changes under this task.
