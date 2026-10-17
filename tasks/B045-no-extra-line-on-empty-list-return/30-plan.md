# Plan — B045

## Signal, answered: how the extra line is kept off the screen

**Decided: option A, RFC015 accepted by the maintainer on 2026-10-17.**
The core offers one synchronous, pure function; the shell asks it
before drawing and asks the re-read itself afterwards. Phase 2 runs as
written. The record of synchronous calls (pure, no account, no storage,
answered from the arguments alone) goes in `core/doc/architecture/
bindings.md` and `application-api.md`'s "every command: asynchronous"
row gains the exception; the browser shell (F099) must load the
function into the page, since it cannot come from the worker.

The bug is on main. Nothing in Dart may know what a list marker is
(P001; `editor.md`, "Where the rules are not"). So the shell cannot see,
before the core answers, that this return ends a list.

| | Option | What the person sees | Cost |
|---|---|---|---|
| A | The core answers a synchronous question: "does a return on this line end the list, and how many characters go?" The field draws that answer in the same frame. | No extra line, as in Keep. A character typed right after lands. | First synchronous call over the bridge (`#[frb(sync)]`, none today). A core function, the binding, regenerated Dart, the shell. The browser shell needs the same call later. |
| B | The body field keeps every return out of the field and draws it from the core's answer. | Every return in a text note appears 2-3 frames late. | Breaks "No keystroke waits for the core"; typing in that window needs holding. |
| C | Add the re-read this return lacks (today none follows it): the core answers `automatic` (also arms the next backspace to put the bullet back), or the edit's answer gains a "wrote other than asked" flag, or the shell re-reads after every return. Pin it with a test; measure the flash on a handset. | The extra line for one round trip, the text below jumping down and back. A character typed inside the round trip is still counted in the old text: dropped at the end of the note, placed on the next line elsewhere. | Small, no new kind of call. AC1 can only pass if the handset measurement shows nothing visible, which the 11–17 ms commit makes unlikely. |

Rejected without a row: reading the marker in Dart (P001); a per-line
flag on the note read (stale after any typing that asks no read, so the
flash stays in common cases).

**Recommendation: A.** It is the only option that removes the line and
keeps keystrokes optimistic. The rule stays in Rust: the shell asks, it
does not decide. The choice to admit a synchronous pure call next to
`dispatch` is the maintainer's (ADR-0038 names `dispatch` as the path;
`core/doc/architecture/bindings.md` would record the exception).

Phase 1 runs first; phase 2 is written for A, which was chosen.

## Open to veto

| # | Default | Why |
|---|---|---|
| V1 | Tests drive `NoteEditorScreen` through the platform text input, with `test/support`'s fake core answering what the real core answers (marker gone, no line, `automatic: false`, the view moved on; a later keystroke against the old view refused `offsetOutOfRange` at the note's end) as data the test sets. | Widget tests; `fvm flutter test` runs with no core library. |
| V2 | The fake core learns no marker rule. | No marker rule in Dart, a fake included. |
| V3 | One new test file, `test/notes/editor/note_editor_list_end_test.dart`. | B044 adds its own file; no shared test file to merge. |
| V4 | Scope is the marker-only return. The continued marker drawn a round trip late ("• a" + return shows "• a" and an empty line, then "• ") and "* " becoming "• " stay as they are. | The task names one case; A's function could serve both later. |
| V5 | The widget tests use "• "; the core's own test covers every marker kind (Phase 2). | The shell never sees a marker kind. |
| V6 | The phone check is the maintainer's, with Gboard on a handset; the executor writes its steps in `50-result.md`. | The emulator does not compose. |
| V7 | `components` is `core, mobile`: A was chosen. | |

## Analysis

```yaml
draws a bulleted item:  NoteBodyField - one TextField, the marker is text
                        (note_body_field.dart; rows only while
                        checkboxes show, and markers are not read then)
return in the field:    the framework puts "\n" in the field; it is
                        drawn on the next frame (_bodyReported :641)
                        and sent as SplitLine (body_operations.dart)
core on "• " + return:  marker removed, no line; answer changed, NOT
                        automatic (keepclone-document editor/lines.rs:50,
                        pinned by tests/operations.rs:308); the removal
                        goes into the view log as unseen, so the core's
                        view moves on
no repair:              _answered asks a reconcile only on automatic
                        (:870); _raised ignores the editor's own change
                        event (:1361); the caret hold after the return is
                        answered, not refused. The field keeps the extra
                        line until the next keystroke (probe, 40-log.md)
the next keystroke:     sent against the old view. At the note's end the
                        core maps it past the body's end and refuses it
                        offsetOutOfRange; that asks a read; the read draws
                        the note; the letter is dropped with no message
                        (_typedRefused keeps a burst only for
                        viewOutOfDate and noteNotOpen, so _burstSentAgain
                        hands nothing over). With lines below, the core
                        takes the letter at the next line's start and no
                        read follows (read from view_log.rs, not run)
round trip:             commit 11-17 ms (editor.md:46) + three reads, once
                        a re-read is asked
```

## Phases

### Phase 1 — the line goes without a keystroke (runs whatever the signal)

Today no re-read follows this return, so each claim below fails on
main. What makes them pass follows the signal: under A, the shell asks
the reconcile itself when it drew the core's same-frame answer, as it
does for a title insert the core rewrites (open_note_editor.dart:712);
under C, the asker C chooses.

Claims, one widget test each:

1. After return on the last line of "• milk\n• ", once the core's
   answers are in and with no further keystroke, a note read has
   happened, the field holds the note's text ("• milk\n") and the caret
   is at the start of the emptied line.
2. A letter typed once those answers are in lands on the emptied line,
   and nothing is dropped (today: refused `offsetOutOfRange`, dropped
   with no message).
3. On "• \nmilk", a letter typed once the answers are in lands on the
   emptied line, not at the start of "milk".

### Phase 2 — the fix (option A, after the signal)

1. Core: a pure function over one line's text that says how many
   characters a return removes when it ends the list, 0 otherwise.
   `split_line` uses it, so the two cannot disagree. Claim: for every
   marker kind, with and without leading spaces, and with text after the
   marker, the function and `split_line` agree.
2. Binding: exposed as a synchronous call; regenerated. A section in
   `core/doc/architecture/bindings.md` says why it is synchronous (the
   answer is needed before the next frame) and that it holds no session.
3. Shell: reached through `lib/core/` behind an interface tests can fake.
   In `_bodyReported`, when the delta is one inserted "\n" and the core
   says the line ends the list, the field is written to the note's
   expected text before the frame. `SplitLine` is sent as today, and
   the shell asks the reconcile itself (`_wants`), since the core's
   answer is not `automatic` and stays so.
4. Widget claims:
   - With every note read held, no frame after the return shows the
     added line or the marker.
   - A character typed right after the return, before any answer, is on
     the emptied line once the answers are in, and nothing is handed
     over as unplaced.
   - A return on a line with text after its marker still shows the new
     line at once.

### Phase 3 — docs and the phone

- `mobile/doc/architecture/editor.md:285-290`: say what is true now.
- `50-result.md`: the handset steps and the verdict for the maintainer.
- Noticed: typing inside the round trip after "* " becoming "• " is
  refused the same way (one line, not a task).

## Boundaries

- No list-marker test in Dart (`"• "`, `"- "`, `"* "`, digits): ask the
  core (A) or do nothing (C).
- `split_line`'s outcome does not change; only when the shell learns it
  (under C, its `automatic` flag changes only if that is the asker C
  picks).
- An ordinary return still draws at once; no keystroke awaits the core.
- No new `Command`; `dispatch` and the command vocabulary stay as they
  are.
- Not touched: `_reconcileNow`, `_reconcileWhenReady`, `_burstSentAgain`.
- Not touched: the checklist path (`checklist_fields.dart`,
  `note_checklist_body.dart`, `widgets/checklist_row.dart`) and
  `note_body_field.dart`, `note_editor_screen.dart`. B044 (in progress)
  changes those for the `#` picker; if this work needs any of them,
  rebase onto B044's landing first.

## Definition of done

Product checks (`doc/toolbox.md`):

```bash
cd mobile && fvm dart format . && fvm flutter analyze && fvm flutter test
cairn arch check
# option A also:
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
# and the Flutter binding's regeneration and build rows
```

Assumptions about the tree, checked before the first edit:

- `_bodyReported` is the only path a keyboard's "\n" takes into a text
  note.
- `lines.rs:50` is the marker-only branch and answers changed, not
  `automatic`.
- `FakeCoreClient` with `WithholdingCore` can answer `SplitLine` with a
  changed body and `automatic: false`, and hold `Note` reads (the probe
  of 2026-10-09 did).
- `core/bindings/flutter/src/api.rs` has no `#[frb(sync)]` function.
- B044 has not landed.

## Risks

- A: writing the field inside the keyboard's own report may restart
  input on Gboard (suggestion strip flickers, shift state lost). The
  handset check shows it.
- A: if the shell's guess and the core's answer ever differ, the
  reconcile the shell asks draws the core's text: a flash, never wrong
  content. Until it lands, a keystroke after a caret move past the
  removed marker is counted in the old view and lands as many
  characters early as the marker had (read from `view_log.rs`, not
  run).
- C: the handset shows the flash; AC1 then fails and the signal comes
  back.
