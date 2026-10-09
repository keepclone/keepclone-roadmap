# Plan — T043

Written against `main` at 630c580d.

Words used below:

- **anchor**: a caret position the core keeps as a named character
  (`keepclone_document::Anchor`), so it moves with another device's
  edit. The shell never sees it.
- **token**: the `u32` `HoldCaret` answers; the shell hands it back in
  `ResolveCaret`. A resolved token is spent.
- **held caret**: an anchor the shell asked for with `HoldCaret`.
- **answered caret**: the anchor the core holds for `Reply::Edited`'s
  `anchor_id`. Already kept one per open note (`drop_answered`).

## Open to veto

Closed by the preparer under a lead. Each stands unless the maintainer
says otherwise.

| # | Question | Default | Why |
| --- | --- | --- | --- |
| V1 | Who forgets the previous held caret? | The core, on the next successful `HoldCaret` for the same note. A per-note map of the newest held token sits beside `Editors.answered` | The answered caret already works this way (`drop_answered`). The shell keeps only the newest token (`_anchorRequest`), so it never resolves an older one on purpose. A release command is what `resolve_caret`'s doc rejects: a shell that forgets to send it leaks again. `mobile/doc/architecture/editor.md` already names this as the core's to do |
| V2 | Scope of "the previous one" | Per note, not per screen. Held and answered carets are separate: a hold never drops the answered caret, and an edit never drops the held one | The core cannot tell two screens apart (one client drives all, `OpenNote` names a note only). Two screens on one note is not a path the app takes; there the older screen's resolve is refused `NoSuchAnchor` and its field keeps the caret it draws |
| V3 | A refused `HoldCaret` | Drops nothing. The previous token stays resolvable | The shell keeps its previous `_anchorId` when a hold fails (`_holdFailed` does not touch it) |
| V4 | Does a message change? | No message changes shape. The doc comments of `Command::HoldCaret` and `Failure::NoSuchAnchor` in `messages.rs` say a newer hold replaces the token. Those comments are copied into the generated Dart, so both binding halves are regenerated | `messages.rs` is in the generator's `rust_input`; leaving the doc stale is a false doc. `B043` (ready) adds `Command::MarksOn` and regenerates too: whichever lands second rebases onto the other and regenerates again. Generated files are never merged by hand |
| V5 | May a superseded anchor be freed though another device's edit may still need it? | Yes | An anchor is local to this process and not part of the CRDT document: `anchor()` only encodes a Loro cursor. Another device's edit never reads it. The only reader is the shell's `ResolveCaret`, which sends its newest token only |
| V6 | A resolve of a token superseded by a hold sent before it | Refused `NoSuchAnchor`; the shell's existing refusal path keeps the caret the field draws | This happens only when the person moves the caret during a reconcile. Today that resolve answers the older position, which the person has already moved away from |
| V7 | Does the shell change? | Only the doc of `CoreEditor.holdCaret` and the cost paragraph in `mobile/doc/architecture/editor.md` | No Dart logic depends on older tokens staying alive |
| V8 | Where the measurement lives | One new printed arm in `keystroke_over_a_session.rs`, ignored like the others | It is the existing measurement of a session's per-keystroke cost, run by its `doc/toolbox.md` row |

No row changes an ADR. ADR-0043 r5 ("a kept position is a marker the
core holds") still holds.

## Measurement first (phase 1)

Estimate from the code, per held caret, 64-bit, glibc:

```text
HeldCaret value: note_id String (24) + Anchor Vec<u8> (24)   =  48 B
BTreeMap<u32, HeldCaret> leaf: 11 × (4 + 48) + ~12 ≈ 584 B,
  appended keys leave leaves about 6 full                    ≈  99 B
note_id heap: a 36-character id, 48-byte chunk               =  48 B
Anchor heap: postcard Cursor ≈ 22 B (Some, peer ≤10, counter
  ≤3, root "body" 5, type 1, side 1), 32-byte chunk          =  32 B
                                                   total     ≈ 180 B
```

One hold is sent per keystroke and per caret move (`_bodyReported`,
`_caretMoved`), and none is resolved while no reconcile runs. So:
1,650 keystrokes (B109's session) ≈ 300 KB; 10,000 ≈ 1.8 MB; the
growth has no bound until `CloseNote`.

What is measured: the process's resident memory before and after
10,000 `HoldCaret`s on one open note, no edit between them, in a new
printed arm of `keystroke_over_a_session.rs`. Bytes per hold are
printed. The same arm, run after phase 2, gives the figure afterwards.

**The number that decides**: the change is made if 10,000 holds
retain 64 KB or more (about 6.5 bytes per hold). The bar sits an order
of magnitude below the estimate on purpose: the change is a few lines,
so only a measurement that shows the estimate badly wrong should cancel
it. Under the bar, stop after phase 1 and report the number to the
lead: the acceptance criteria would then need to change.

Rejected: a counting global allocator. It would sit under every timed
arm in the same test binary and change their figures.

## Boundaries

- `Editors.answered`, `drop_answered` and `hold_answered` in
  `application/editor.rs` keep their behaviour: the answered caret is
  dropped only by the next edit's answer, a close or a `Start`.
- `B041`'s offset rules are untouched: `held_offset`, `caret_tie`,
  `view_log.rs` and the document crate's `anchor`/`resolve`.
- No message changes shape: no new `Command`, `Reply` or `Failure`
  variant or field. `core/bindings/flutter/src/api.rs` does not change.
  Generated files change only by regenerating.
- `open_note_editor.dart` keeps its logic: `_holdCaret`,
  `_resolvedCaret`, `_answeredNow` and `_anchorRequest` are not edited.
- The existing timed arms and the three guards in
  `keystroke_over_a_session.rs` keep what they measure.
- Nothing under `frontend/` changes.

## Phases

### Phase 1 — measure

- Add the arm (V8). Run it in release by its toolbox row. Write the
  figure and the decision into `40-log.md`. Stop if under the bar.

### Phase 2 — the core forgets the previous held caret

- `application/editor.rs`: on a successful `hold_caret`, drop the
  note's previous held caret, then record the new token as the note's
  newest. `close_note` and `close_every_editor` clear the new map as
  they clear `answered`. Update the module doc, the `Editors` doc and
  `resolve_caret`'s doc.
- `application/messages.rs`: the doc of `Command::HoldCaret` and of
  `Failure::NoSuchAnchor` say a newer hold on the note replaces the
  token (V4).
- Regenerate the Flutter binding (toolbox row) and check that the
  generated diff is those doc comments only.
- Tests, each named after its claim. What each must prove:
  - after a thousand holds on one open note, the session keeps one
    held caret for it: every superseded token is refused
    `NoSuchAnchor`, the newest resolves (the acceptance criterion's
    test; it should also show what is retained, not only refusals);
  - a hold on one note leaves another open note's held caret
    resolvable;
  - a hold leaves the note's answered caret resolvable, and an edit
    leaves the held caret resolvable (V2);
  - a refused hold leaves the previous token resolvable (V3);
  - a held caret still resolves across a remote insertion, as the
    existing `a_caret_held_across_*` tests already show; they stay
    green unchanged.

### Phase 3 — docs and the after figure

- Run the phase 1 arm again; write before and after on
  `core/doc/architecture/application-api.md`, beside "An anchor never
  leaves the core", and say there that a new hold replaces the note's
  previous one.
- `doc/toolbox.md`: the `keystroke_over_a_session` row lists the new
  arm. The test file's module doc lists it too.
- `mobile/doc/architecture/editor.md` ("The cost is one unresolved
  anchor per keystroke…") and `mobile/lib/core/core_editor.dart`'s
  `holdCaret` doc: the core keeps only the newest held caret per note.

## Definition of done

Product checks (`doc/toolbox.md`): in `core/`, `cargo fmt --check`,
`cargo clippy --all-targets -- -D warnings`, `cargo test`; the
`keystroke_over_a_session` measurement row (the new arm); the binding
regeneration row and its hash check; in `mobile/packages/keepclone_core`,
`fvm flutter test`; in `mobile/`, `fvm dart format .`,
`fvm flutter analyze`, `fvm flutter test`.

Assumptions about the tree, to check before the first edit:

- `Editors.held` is written only by `Editors::hold` and emptied only by
  `resolve_caret`, `drop_answered`, `close_note` and
  `close_every_editor`.
- No test holds two carets on one note and then resolves the older
  one; if one does, it is a test of today's leak and changes with V1.
- No shell code, fake or fixture relies on an older token staying
  resolvable (`mobile/test` answers `ResolveCaret` from its own fakes;
  `golden-path.json` holds no caret through `HoldCaret`).
- `HoldCaret` is called by no Rust or JS outside `keepclone-core`'s
  source and tests (the wasm binding and the playground do not send it).
- `messages.rs` is in `flutter_rust_bridge.yaml`'s `rust_input`, so its
  doc comments reach the generated Dart.

## Risks

- `B043` lands first: the generated files conflict. Rebase onto it and
  regenerate; never resolve generated files by hand.
- `T085` (ready) also edits `keystroke_over_a_session.rs`. A conflict
  there is a rebase, not a design question.
- Resident memory on a shared host is noisy. Holds alone, with no edit
  between them, keep the Loro document's own growth out of the figure;
  a figure near the bar is run again before it decides anything.
