# Plan — B045

## Signal: how the extra line is kept off the screen

The bug is on main. Nothing in Dart may know what a list marker is
(P001; `editor.md`, "Where the rules are not"). So the shell cannot see,
before the core answers, that this return ends a list.

| | Option | What the person sees | Cost |
|---|---|---|---|
| A | The core answers a synchronous question: "does a return on this line end the list, and how many characters go?" The field draws that answer in the same frame. | No extra line, as in Keep. A character typed right after lands. | First synchronous call over the bridge (`#[frb(sync)]`, none today). A core function, the binding, regenerated Dart, the shell. The browser shell needs the same call later. |
| B | The body field keeps every return out of the field and draws it from the core's answer. | Every return in a text note appears 2-3 frames late. | Breaks "No keystroke waits for the core"; typing in that window needs holding. |
| C | Keep today's repair; pin it with a test; measure the flash on a handset. | The extra line on 1-2 frames, the text below jumping down and back. A character typed inside the round trip is refused and handed over as unplaced typing (`_burstSentAgain`, open_note_editor.dart:1062). | Smallest. AC1 can only pass if the handset measurement shows nothing visible, which the 11–17 ms commit makes unlikely. |

Rejected without a row: reading the marker in Dart (P001); a per-line
flag on the note read (stale after any typing that asks no read, so the
flash stays in common cases).

**Recommendation: A.** It is the only option that removes the line and
keeps keystrokes optimistic. The rule stays in Rust: the shell asks, it
does not decide. The choice to admit a synchronous pure call next to
`dispatch` is the maintainer's (ADR-0038 names `dispatch` as the path;
`core/doc/architecture/bindings.md` would record the exception).

Phase 1 runs whatever is chosen. Phase 2 is written for A and waits for
the answer. Under C, phase 2 becomes the handset measurement alone.

## Open to veto

| # | Default | Why |
|---|---|---|
| V1 | Tests drive `NoteEditorScreen` through the platform text input, with `test/support`'s fake core answering what the real core answers (marker gone, `automatic: true`) as data the test sets. | Widget tests; `fvm flutter test` runs with no core library. |
| V2 | The fake core learns no marker rule. | No marker rule in Dart, a fake included. |
| V3 | One new test file, `test/notes/editor/note_editor_list_end_test.dart`. | B044 adds its own file; no shared test file to merge. |
| V4 | Scope is the marker-only return. The continued marker drawn a round trip late ("• a" + return shows "• a" and an empty line, then "• ") and "* " becoming "• " stay as they are. | The task names one case; A's function could serve both later. |
| V5 | The widget tests use "• "; the core's own test covers every marker kind (Phase 2). | The shell never sees a marker kind. |
| V6 | The phone check is the maintainer's, with Gboard on a handset; the executor writes its steps in `50-result.md`. | The emulator does not compose. |
| V7 | `components` stays `mobile` until the signal is answered; A adds `core`. | |

## Analysis

```yaml
draws a bulleted item:  NoteBodyField - one TextField, the marker is text
                        (note_body_field.dart; rows only while
                        checkboxes show, and markers are not read then)
return in the field:    the framework puts "\n" in the field; it is
                        drawn on the next frame (_bodyReported :641)
                        and sent as SplitLine (body_operations.dart)
core on "• " + return:  marker removed, no line, automatic
                        (keepclone-document editor/lines.rs:50)
the repair:             _answered :867 asks a reconcile; _reconcileNow
                        :984 reads note, answered caret, held caret;
                        _show draws
round trip:             commit 11-17 ms (editor.md:46) + three reads
typing inside it:       the automatic edit moves the core's view; the
                        next keystroke is refused, and since the read's
                        text differs from what it was counted in, it is
                        not sent again (_burstSentAgain :1062)
```

## Phases

### Phase 1 — pin today's repair (runs whatever the signal)

Claims, one widget test each:

1. After return on the last line of "• milk\n• ", once the core's
   answers are in, the field holds the note's text ("• milk\n") and the
   caret is at the start of the emptied line.
2. The test of claim 1 fails when the reconcile the automatic answer
   asks for does not run.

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
   expected text before the frame. `SplitLine` is sent as today; the
   reconcile still runs.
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
- `split_line`'s outcome does not change; only when the shell learns it.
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
- `lines.rs:50` is the marker-only branch and finishes with
  `automatic`.
- `FakeCoreClient` with `WithholdingCore` can answer `SplitLine` with a
  changed body and `automatic: true`, and hold `Note` reads.
- `core/bindings/flutter/src/api.rs` has no `#[frb(sync)]` function.
- B044 has not landed.

## Risks

- A: writing the field inside the keyboard's own report may restart
  input on Gboard (suggestion strip flickers, shift state lost). The
  handset check shows it.
- A: if the shell's guess and the core's answer ever differ, the
  reconcile draws the core's text: today's flash, never wrong content.
- C: the handset shows the flash; AC1 then fails and the signal comes
  back.
