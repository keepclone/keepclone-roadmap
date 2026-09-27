# B152 plan

Prepared 2026-09-27 at main `b10bbe62`. **Held for the maintainer on one
fork** (where a burst goes when the note moved under it). Phases 1 and 3
are complete and do not depend on the answer; Phase 2 is written as the
recommendation and runs only once the maintainer has picked.

## Analysis

### The refusal

`Failure::ViewOutOfDate { note_id, view, held }`, answered by
`Application::edit` (`core/crates/keepclone-core/src/application/
editor.rs:215`) when the note's log does not hold the named view. For
an operation that carries typed text that happens only when the view is
**retired** - below `Editors.floor` (`editor.rs:60-82`) because the
note's log was dropped by a close and reopen (`B155`), a `Start` or a
fork reset (`B151`, `forget_reset_views` -> `renew`, `editor.rs:
425-442`) - or **pruned** past `KEPT` (`view_log.rs:41`, unreachable in
practice per `T045`). The second `ViewOutOfDate` source,
`rebase_operation` refusing a line- or gap-indexed operation against a
view that is not current (`view_log.rs:319`, answered at `editor.rs:
225`), carries no typed text: `_joinRow` draws nothing ahead of the
answer and the other line-indexed operations are buttons.

`NoteNotOpen` is the same burst's front: a keystroke sent while the
session is closed is refused so, the reconcile sends `OpenNote`, and
every keystroke sent after that names the old view, which the reopened
log's floor retires (`B155`).

`holds` failing is sticky until a read: every later operation names the
same `_view`, so from the first refused text operation to the read
**every** text operation is refused. What went before it was taken; the
client answers in order (`CoreClient.send`).

### Why the core is right to refuse

A retired view names text no log relates to the document: the reset's
document is a different version (the view's text now lives in the
copy), and a pass that moved a closed note wrote into no session. A
core rebase across a close would need the document version each view
was counted in (a redesign of the view log's contract in
`core/doc/architecture/application-api.md`), and across a reset any
placement in the pulled text is `B151`'s anomaly. So the core half is
not this task.

### What the shell does

```yaml
open_note_editor.dart (b10bbe62):
  504-546 _bodyReported, 548-579 _titleReported, 1420-1446 _acceptRow:
    `_shown` / `_shownTitle` / row.shown take the field's value first,
    then the operations are sent against `_view`
  650-665 _sendEdit: onError -> _actRefused, _afterFailure
  1083-1098 _afterRefusal: NoteNotOpen -> notOpen; anything else ->
    refused; one read either way
  810-857 _reconcileNow: waits for nothing in flight; the generation
    discards a read the typing overtook; then _show
  882-947 _show/_showBody/_showRows: `_shown` and `_view` taken
    together from the note, the field written where it differs
```

So the refused burst is repainted away, and after the read there is no
record of it: `_shown` became the note's text.

```text
SD  today: a burst refused for a retired view (note unmoved)

 person      shell (field "Oat milk", _view 0)         core
  "!" ──▶ _shown "Oat milk!"  Edit(v0, Insert 8 "!") ──▶ floor 3: refused
  "?" ──▶ _shown "Oat milk!?" Edit(v0, Insert 9 "?") ──▶ refused
                 ◀── ViewOutOfDate{0, held 3} (both)
  gap     reconcile: Note ──────────────────────────────▶ "Oat milk", v3
          _show: field := "Oat milk"      "!?" in neither
```

## Implementation Strategy

### Phase 1 - keep the burst; send it again where the note did not move (mobile)

The editor remembers, per text field (body, title), the text the first
text operation refused `ViewOutOfDate` or `NoteNotOpen` since the last
draw was counted in. When the reconcile's read lands:

- **The note's text equals that text** (per field): nothing moved under
  the burst. The editor takes the read's view, does **not** write the
  field, and sends what the field shows over the read's text as
  operations against the new view, through the same conversion the
  keystroke path uses (`diffTexts` -> `bodyOperations` /
  `titleOperations`, a row's text through `_shown` as `_acceptRow`
  does). Then it asks the ordinary read that follows an answer, so the
  marks, the buttons and a list marker's automatic edit are drawn from a
  note that holds the burst.
- **It differs**: the note moved (a reset, a pass while closed, the
  bound). Today's repaint, until Phase 2 lands.

```text
SD  after phase 1 (note unmoved)

 person      shell                                     core
  "!" "?" ─▶ refused as above; burst counted in "Oat milk" (body)
  gap     reconcile: Note ──────────────────────────────▶ "Oat milk", v3
          "Oat milk" == counted-in text:
            _view := 3; field untouched ("Oat milk!?")
            Edit(v3, Insert 8 "!?") ─────────────────────▶ Edited
            read after the answer ──────────────────────▶ "Oat milk!?", v3
            _show: nothing moved, nothing written
```

This is a resend of what the person typed, not a merge: the shell sends
only when its offsets still mean what they meant, and holds no rule
about where text goes in text that moved. Rejected on the way:

- **Replaying the refused operations as sent.** Same effect when
  nothing moved, but it needs a queue of operations and their answers
  kept beside `_shown`; the field already is that record.
- **Diffing the field against whatever the read answers.** Where the
  note moved, that diff deletes the other device's text and writes the
  person's over it.
- **Treating a refusal as a retry of the same command.** The view it
  named is gone; only a read hands over one that holds.

### Phase 2 - a burst whose note moved (HELD, see below)

Runs only after the maintainer picks. The recommendation (option C) is
mobile-only and needs no message change; options A and B are core
tasks of their own and would leave Phase 2 here as "today's repaint,
pinned".

### Phase 3 - docs (mobile)

`mobile/doc/architecture/editor.md`:
- "An operation names the view it was computed against": the bullet
  "`Failure.viewOutOfDate` is a reconcile and never a retry" restated -
  still a reconcile, still no retry of the refused command, and the
  burst sent again against the view the read hands over when the note
  did not move; what happens when it moved (Phase 2's answer).
- "`Command.start` closes every editor session": the refused keystrokes
  of the reopen are kept, not re-read away.
- The `ReconcileReason.refused` row in "No keystroke waits for the
  core" if its wording ("the field is showing a character the note does
  not have") no longer says what the read does with it.

`mobile/doc/slices/editor/editor.md` only if a sentence there becomes
untrue.

## Files to Modify

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  the counted-in text per field, set on the first text operation
  refused ViewOutOfDate / NoteNotOpen since the last draw and cleared by
  every draw; the branch in the reconcile between "send the burst again"
  and _show; the doc comments of _afterRefusal and the fields
mobile/test/notes/editor/open_note_editor_test.dart:
  a group for the claims below; the fake core gains what it needs to
  refuse a burst until a read and to close the session under the
  editor; "a refused view is reconciled, and does not loop" (739-761)
  keeps its no-loop claim and stops pinning the loss
mobile/test/notes/editor/note_editor_screen_test.dart:
  only if the checklist-row claim needs the screen to drive rows
mobile/doc/architecture/editor.md: Phase 3
```

## Task Checklist

1. Baseline: the done gate at `b10bbe62`, recorded in `40-log.md`.
2. Write the tests first (the group name in the done gate), red at the
   base. Each claims:
   - a burst refused `ViewOutOfDate` until a read that answers the same
     text at a new view ends in the note and the field, and the field
     never showed the note's text without the burst in between;
   - the next keystroke after it names the view the read handed over;
   - the same for a burst whose first refusal is `NoteNotOpen` and the
     rest `ViewOutOfDate` after the reopen;
   - the same in the title, and in a checklist row (the burst lands in
     its row, no row redrawn without it);
   - a burst refused part-way (the first operations taken): nothing the
     core took is sent again, and the note reads what was typed once;
   - a note that moved under the burst: whatever Phase 2 settles
     (until then: repainted to the note, as today, and said nowhere);
   - a resend refused `ViewOutOfDate` again for the view the read just
     handed over is not sent a third time (a count, as B133's fakes
     bound theirs);
   - an `Internal` or `OffsetOutOfRange` refusal of a keystroke, and a
     line-indexed `ViewOutOfDate` of a row-start backspace, repaint as
     today and send nothing again;
   - the composing region and the caret stay where the person left
     them across the resend.
3. Implement Phase 1 in `open_note_editor.dart`.
4. Show each claim red under a mutation (the resend dropped; the
   comparison skipped so a moved note is resent; the counted-in text
   taken after the refusal rather than before it), record in
   `40-log.md`.
5. Phase 2, once the maintainer has picked.
6. Phase 3 docs.
7. Done gate.

## Boundaries

- **Nothing under `core/`, `mobile/packages/`, `mobile/lib/core/`,
  `frontend/`.** No message, binding or core-comment change: the core's
  refusal is correct, and `B084` holds the message slot. `KEPT`'s
  comment and application-api.md's bound paragraph stay true (the bound
  is reached only by moved text).
- **`ReconcileReason` keeps its four values** (`automatic`, `refused`,
  `remote`, `notOpen`); the resend is part of the `refused` and
  `notOpen` reconciles, not a fifth reason. The enum's "four and only
  four" is the design's premise (`open_note_editor.dart:25-49`).
- **Never send text into a note that moved under the burst** in Phase
  1: no diff against a read that differs from the counted-in text. That
  is `B151`'s anomaly moved into the shell.
- **Only text the keystroke path drew ahead is sent again**: body,
  title and row values, and a row's return (`_splitRow`, drawn into
  `_shown` before the answer). A button's act (`_operation`: marks,
  headings, checklist operations, pictures), a row-start backspace
  (`_joinRow`, drawn nothing ahead), a `CaretMoved`, an undo or a meta
  write refused keeps today's read-and-repaint.
- **Only `ViewOutOfDate` and `NoteNotOpen`** start a resend.
  `_afterRefusal`'s other arms, `_readRefused`, `_holdRefused`, the
  lock (`B133`/`B142`) and `_endsWhenGone` (`B119`) are unchanged:
  `B156` decides what an `Internal` write refusal does.
- **The generation guard stays** ("A late answer may not rewind the
  field"): a read the typing overtook is still discarded, and the
  resend is decided only on a read that stands.
- **No `Timer`, delay or retry count on the keystroke path**; the one
  bound is "once per view a read hands over".
- `_show`'s pairing of `_shown` and `_view` in one statement holds
  wherever the view is taken without the text being written: the
  resend's first operation names the new view only because the field's
  text, the read's text and the burst are one fact at that moment.
- `leave()`, `_closeSession`, `refresh()` (which never takes a view)
  and the copy review (`mobile/lib/sync/`) are not touched.

## Definition of done

```sh
cd mobile && fvm dart format .        # Formatted N files (0 changed)
cd mobile && fvm flutter analyze      # No issues found!
cd mobile && fvm flutter test         # All tests passed (base + the new group)
cairn arch check                      # the same findings as the baseline
git diff --stat b10bbe62 -- core/ mobile/packages/ mobile/lib/core/ \
  mobile/lib/sync/ frontend/          # empty
grep -n "group('a keystroke refused for a view the core no longer holds" \
  mobile/test/notes/editor/open_note_editor_test.dart   # one line
grep -n "never a retry" mobile/doc/architecture/editor.md   # nothing
grep -n "^  [a-zA-Z]*,$" mobile/lib/notes/editor/open_note_editor.dart
  # automatic, refused, remote, notOpen - and nothing else
```

Every claim in step 2 seen red at the base or under its mutation, with
the output in `40-log.md`.

**No device step.** A burst refused for a retired view needs a close
and reopen, a `Start` or a fork reset under a live editor while typing,
none of which a person can stage on a device; the fake core throws what
the bridge's typed calls throw. Optional by hand: ordinary typing in a
note and in a checklist on the emulator shows nothing doubled (the
resend is idle without a refusal).

No cargo target: nothing in the core changes.

## Open to veto (defaults taken)

| # | Default | Why | Alternative |
|---|---|---|---|
| 1 | The fix is the shell's: keep the burst, send it again against the read's view | The core's refusal is correct (no log relates a retired view to the document); a core rebase across a close is a redesign of the view log, across a reset it is `B151`'s anomaly | A core rebase over document versions per view (option B below), a task of its own |
| 2 | Resend only when the read's text equals the text the burst was counted in, per field | That is the only case in which the burst's offsets still mean what the person saw; it holds no rule about merging | Diff the field against any read (deletes the other device's text) |
| 3 | `NoteNotOpen` refusals of text are part of the burst | The same loss in the same burst: the keystrokes before the reopen meet `NoteNotOpen`, the ones after it `ViewOutOfDate` | `ViewOutOfDate` only, as titled; the front of a reopen's burst stays lost |
| 4 | Buttons, undo and meta writes are not resent | Their effect is undrawn or trivially redone by a tap; resending a tick against a moved list is `T044`'s ground | Resend them when unmoved too |
| 5 | A value split by the refusal (a replacement's delete taken, its insert refused) reads as moved | Its counted-in text is no text the shell held; conservative, and needs a pass to land between two operations of one value | Keep a per-operation record to resend the half that was refused |
| 6 | One resend per view a read hands over | Bounds a core that refused the view it handed over (B133's "hold_curable_arms_trust_the_core") | No bound (a loop on that core defect) |
| 7 | Stays in v2.1 | Rare and bounded; after B151/B155 nothing is misplaced, only lost | v2.0 beside B151's reset |
| 8 | The moved case keeps today's repaint until the maintainer answers | No default is obvious (below) | Hold all of B152 |

## Held for the maintainer: where does a burst go when the note moved under it?

Reached by a fork reset with typing in flight (the most reachable
moved case), a pass that moved the note while the copy review's late
close had it closed, and the 64-change bound.

```text
SD  a fork reset under a burst (today, and after phase 1)

 person          shell (field "Buy milk", _view 2)     core
 types " an"
  " " ─────▶ Edit(v2, Insert 8 " ") ───────────────────▶ Edited
                                        pass: reset (ADR-0027, horizon)
                                          note := "Call the plumber"
                                          copy C := "Buy milk " (what this
                                                    device had)
                                          log renewed at floor 5
                                          NoteChanged, NoticeRaised{note, C}
  "a" ─────▶ Edit(v2, Insert 9 "a") ───────────────────▶ ViewOutOfDate{2, 5}
  "n" ─────▶ Edit(v2, Insert 10 "n") ──────────────────▶ ViewOutOfDate{2, 5}
  gap        reconcile: Note ──────────────────────────▶ "Call the plumber", v5
             "Call the plumber" != "Buy milk " (counted-in)
             field := "Call the plumber"
 sees: the other device's note, the copy banner; "an" is in neither
```

| Option | What the person sees | Pros | Cons |
|---|---|---|---|
| **A. The copy takes it** (core) | The note turns into the other device's; the copy they are told about ends "Buy milk an" | Nothing lost and nothing more to say: their words continue the version they were typing; Keep-like | Covers the reset only. A rule (where refused text goes) is the core's (P001): the reset hands the old log to the copy, an Edit naming a retired view of a reset note is written into the copy, and the answer must say so - a message change after `B084`, and ADR-0027's "what the copy holds" extended to keystrokes in flight. A shell-side write to the copy (it knows the id from `NoticeRaised`) would put that rule in the shell |
| **B. The note takes it, rebased** (core) | The characters land where typed, around the other device's changes | Right for a pass while closed and for the bound | Not for a reset (writing into text never seen is `B151`'s anomaly). Needs the view log to keep the document version per view across a close: a contract change in application-api.md, with its own preparation |
| **C. Say it and hand it over** (mobile) | The field turns into the note; one sentence - "This note changed while you typed. What you typed last could not be placed." - with *Copy*, which puts the burst's typed text on the clipboard | Every moved case; no message, no core, no ADR; nothing lost silently; one paste into the copy or the note | The person does the paste; Keep never asks it. A refused deletion can only be said, not handed over |
| **D. Lock with the fields kept** (mobile, B142's lock) | The field keeps "Buy milk an", read-only, with a sentence; back leaves | Nothing lost; one mechanism with B133/B142 | The read cures the view, so the lock has to be one of its own; the person is stuck on text the note no longer has until they leave |

**Recommendation: C now, in this task**, from the person's side: it
ends the silent loss everywhere it can happen with no message change and
no rule in the shell, and at a reset it sits beside the copy banner that
already tells the person where their version is. **A later**, as a core
task after `B084`, if a device ever shows a reset under typing: it is
the better outcome there and C's sentence would then say nothing in
that case.

If C is picked, Phase 2 for the executor:

- On a read that differs from the counted-in text, after the repaint,
  the screen says the sentence once with a *Copy* action carrying the
  text the burst inserted, in order (the insertions of the diff from
  the counted-in text to the field, joined); a burst that only deleted
  says the sentence without *Copy*.
- The sentence lives in `widgets/say_why_disabled.dart` beside the
  lock's, and is said by the screen from a flag the editor sets, as
  `refusedAnAct` is read.
- Claims: the sentence is said once per moved burst; the clipboard
  holds the burst's typed text; nothing is sent into the note; a
  moved burst of a note in the trash or gone says the trash's or the
  gone note's sentence, not this one.
- Boundaries add `note_editor_screen.dart` and `say_why_disabled.dart`;
  `Clipboard` is Flutter's own (no dependency).

## Risks

- **The comparison misses a moved note whose text came back equal**
  (a reset to an identical text, marks aside). The burst then lands at
  its offsets in identical text, which is where the person typed it;
  harmless.
- **A read that answers during continuous typing is discarded** by the
  generation, so the resend waits for the gap, as the repaint did; a
  burst typed across several discarded reads is still one burst.
- **An automatic edit inside the burst** (a return after a marker): the
  resend's answer says `automatic` and the ordinary reconcile draws it;
  shown only if a test covers a marker in the burst.
- **A merge with `B084`** (in progress, same file, the `#` picker's
  reads): textual only.
- What would show it wrong: a character doubled after a refusal (resent
  twice), text of the other device deleted (a moved note resent), or
  the old test's `'Oat milk'` passing again.
