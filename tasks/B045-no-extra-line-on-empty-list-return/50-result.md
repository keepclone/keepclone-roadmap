# Result — B045

## Commit

Committed by the executor under the lead's permission, on
`fix/B045-no-extra-line-on-empty-list-return`; tip **176a145b**, base
a2fa11cf (first cut from efe947c0 as 3ff385b1, rebased onto 106ba3cb
as 276aabce, where review passed, then onto a2fa11cf; neither rebase
conflicted). Not pushed.

```text
fix(editor): end a list on return without drawing a line the note lacks

A return on a list item holding only its marker ends the list: the core
removes the marker and inserts no line. The field had already drawn the
keyboard's line, and nothing redrew it until the next keystroke, which
was then dropped at the note's end or put on the line below.

The core now answers one synchronous, pure question: how many characters
a return on a line removes (RFC015, option a). split_line asks the same
function. The editor asks it inside the keyboard's report, draws the
core's text in that frame, and asks the re-read itself.

Closes B045
```

Steps the lead took over: `roady task start`, `roady task review`, the
store's commit, and the permission to commit here.

D036 got no commit: 52a4a96a (B226) already carries its comments in
`messages.rs` and in the generated Dart (`40-log.md`); the lead closes
it against that commit.

## Summary

Return on "• " (nothing else on the line) now behaves as in Keep: the
marker goes, the caret stays on that line, no extra line is drawn on
any frame, and a letter typed next lands on that line.

```text
SD  return on "• " at the end of "• milk\n• "

 key ─▶ field "• milk\n• \n" ─▶ core.removedByReturn("• ") = 2   (sync)
                                field written "• milk\n", caret 7
                                SplitLine(at: 9), view 0  (as before)
                                reconcile asked ─▶ read hands over view 1
 frame drawn: "• milk\n"
```

- Core: `marker::removed_by_return(line)`, pure; `split_line` uses it,
  so the two cannot disagree. The facade re-exposes it as `u32`; the
  Flutter binding exposes it with `#[frb(sync)]`, the first synchronous
  call over the bridge.
- Shell: `CoreClient` gains a third member, `removedByReturn`. In
  `_bodyReported`, a value that inserted exactly one `\n` asks it for
  that line; a nonzero answer writes the field to the note's text in
  the keyboard's report and asks the reconcile. Dart holds no marker
  rule; it cuts the number of characters the core names.
- Where to look first: `open_note_editor.dart` `_bodyReported` and
  `_listEndedBy`; `lines.rs` `split_line`.

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| The extra line is not shown | `note_editor_list_end_test.dart`, "no frame after the return shows the added line…": every answer held, one frame after the return the body's rendered text is `• milk\n`; still so with the note read held; after release the field equals the note | Passes. Mutation 1 (core answer ignored, as on the base) fails it: drawn `• milk\n• \n` |
| A widget test drives a return on a marker-only line and asserts the field against the note | same test: `_drawn(tester) == core.body` (`• milk\n`), caret 7, and a note read happened | Passes; mutation 2 (no re-read asked) fails on "only a read hands over the view" |
| Checked on a handset with a real keyboard, verdict recorded | Maintainer's (V6); steps under "Device check" below | **Open**: not run by the executor |
| `fvm flutter analyze` and `fvm flutter test` clean | `cd mobile && fvm flutter analyze`: No issues found. `cd mobile && fvm flutter test`: +2303, All tests passed | Clean |

The plan's claims, each a widget test in the same file:

| Claim | Test | Without the fix (mutation 1) |
|---|---|---|
| P1.1 after the answers, a read happened, field holds `• milk\n`, caret at the emptied line | first test | fails: `• milk\n• ` drawn |
| P1.2 a letter typed after the answers lands, nothing dropped | "a letter typed once the answers are in…" | fails: `x` refused `offsetOutOfRange`, body `• milk` |
| P1.3 on `• \nmilk`, the letter lands on the emptied line | "with a line below the item…" | fails: body `\nxmilk` (the letter on the next line) |
| P2.4a no frame shows the added line, reads held | first test | fails, as above |
| P2.4b a letter typed before any answer lands, nothing unplaced | "a letter typed right after the return, before any answer…" | fails: body `• milk`, letter dropped |
| P2.4c a return on `• milk` still draws its new line at once | "a return on an item with text after its marker…" | passes either way, by design: it guards the ordinary return |
| P2.1 function and `split_line` agree for every marker kind | `what_a_return_removes_is_what_the_return_does` (16 lines × caret at end and at 0) | mutation 3 fails it |

Mutations run (each reverted; `git diff` clean before the commit):

1. `_listEndedBy` with the core's answer multiplied by 0 (the base's
   behaviour): 4 of 5 new widget tests fail, output in
   `B045-mutation-1.txt` (scratchpad).
2. `_wants(ReconcileReason.automatic)` commented out: the first test
   fails, "only a read hands over the view" (reads stayed at 1).
3. `split_line` asking `removed_by_return(plain.trim_start())`: the
   agreement test and the existing
   `return_on_a_line_of_only_spaces_and_a_marker_ends_the_list` fail.

## Changes

```yaml
core/crates/keepclone-document/src/marker.rs:   removed_by_return, pure
core/crates/keepclone-document/src/editor/lines.rs:
  split_line ends the list through removed_by_return
core/crates/keepclone-document/tests/operations.rs:
  the function and split_line agree; what the function answers
core/crates/keepclone-core/src/lib.rs:
  removed_by_return on the facade, u32, native-only (F099 for the page)
core/bindings/flutter/src/api.rs:   removed_by_return, #[frb(sync)]
core/bindings/flutter/src/frb_generated.rs,
mobile/packages/keepclone_core/lib/src/rust/{api,frb_generated}.dart:
  regenerated; Dart: int removedByReturn({required String line})
mobile/packages/keepclone_core/test/removed_by_return_test.dart:
  the sync call against the real library, no core started
mobile/lib/core/core_bindings.dart:   CoreBindings.removedByReturn
mobile/lib/core/core_client.dart:     CoreClient's third member
mobile/lib/core/bridge_core_client.dart:
  asks the bindings; a throw is logged and answered 0
mobile/lib/notes/editor/open_note_editor.dart:
  _bodyReported draws a list-ending return as the core will write it
  and asks the reconcile; _MineToo forwards the question
mobile/test/support/fake_core_client.dart:
  answers from returnRemoves (test data), records returnsAsked
mobile/test/support/withholding_core.dart:   forwards, never holds it
mobile/test/notes/editor/note_editor_list_end_test.dart:   new, 5 tests
mobile/test/core/core_client_test.dart:
  answered before start() and with a command out; a throw answers 0,
  logged. Two bindings fakes gain the member
mobile/test/{phase_route,sync/copy_notice,notes/list/open_notes_view,
  core/withholding_core,notes/editor/note_pictures}_test.dart:
  their CoreClient fakes gain the member
```

## Tests

Every line ran on 276aabce, where review passed. On the tip 176a145b
the suites and the regeneration ran again: `cargo test` 108 suites,
1945 passed, 0 failed, 62 ignored; the package's `fvm flutter test`
+22; `cd mobile && fvm flutter test` +2312 (B126 added tests); the
regeneration twice, no generated file changed. The block below is the
276aabce run.

```yaml
cd core && cargo fmt --check:                          clean
cd core && cargo clippy --all-targets -- -D warnings:  clean
cd core && cargo test --no-fail-fast:
  108 suites, 1945 passed, 0 failed, 62 ignored
cd core && cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings:
  clean
regeneration (cd mobile/packages/keepclone_core &&
  flutter_rust_bridge_codegen generate), run twice on 276aabce:
  the md5 of every generated file the same as committed after each run
  (on the first cut: 3 generated files changed against efe947c0);
  `.fvmrc` untouched
bare-name collisions in the regeneration output:
  Enrolment, Account, Storage, SecureStore only (the four known ones)
cd core && cargo build -p keepclone-flutter:           ok
cd mobile/packages/keepclone_core && fvm flutter test: +22, all passed
  (the new file alone: +2)
cd mobile/packages/keepclone_core && fvm flutter analyze: no issues
cd mobile/packages/keepclone_core && fvm dart format .: 0 changed
cd mobile && fvm dart format .:                        0 changed
cd mobile && fvm flutter analyze:                      no issues
cd mobile && fvm flutter test:                         +2303, all passed
cairn arch check:                                      no findings
grep -rln "^import 'package:keepclone_core" mobile/lib: core_bindings.dart only
```

Not run: `fvm flutter test tool/measure` (no live test was added; the
synchronous call is proved through the package test instead), the
handset (below).

## Device check

The maintainer's (V6), with Gboard on a handset. Build the release core
into `jniLibs/` and the debug APK (`doc/toolbox.md`, the `cargo ndk`
build row, then `cd mobile && fvm flutter build apk --debug`), install
over the current app.

1. New note, checkboxes hidden. Type `* ` then `milk`: the line reads
   `• milk`.
2. Press return. Expected: a new line `• ` with the caret after it
   (this continued marker may appear a frame late; out of scope, V4).
3. Press return again. Expected, watching closely: the `• ` goes, the
   caret stays on that line at its start, and **no empty line appears
   below it at any moment**. Nothing below jumps down and back.
4. At once type `x`. Expected: `x` on that same line (`• milk` / `x`),
   nothing lost, no "could not be placed" message.
5. Again with a line below: a note `• ` / `milk` (caret at the end of
   `• `), return, then `x`. Expected: `x` / `milk`; the letter is not on
   the `milk` line.
6. Gboard after step 3 (the risk in the plan): does the suggestion strip
   flicker, does the keyboard lose its shift state, does the next letter
   come out capitalised as at a line start? Record what it does.
7. A return in the middle of ordinary text (`milk|bread`) still splits
   at once.

Verdict: pending.

## Documentation

- `core/doc/architecture/bindings.md`: new trap "One call is
  synchronous, and only because it is pure" — the rule for which calls
  may be synchronous (pure, no account, session, storage, lock or
  network), why this one is, and that F099 needs it in the page.
- `core/doc/architecture/application-api.md`: the "every command:
  asynchronous" row names the one synchronous call beside the commands.
- `core/doc/architecture/document.md`: the return table names
  `marker::removed_by_return`.
- `mobile/doc/architecture/editor.md`: the wrong paragraph (the edit
  "answers automatic" and "the reconcile repairs it") replaced; new trap
  "A return that ends a list is drawn as the core will write it", with
  the window an offset is still counted in the old view; the
  `automatic` row and the optimistic-field paragraph name the case.
- `mobile/doc/slices/core/core.md`, `mobile/doc/architecture.md`: the
  seam has three members, the third answered at once; the shared fake
  knows no marker.
- Left alone: `mobile/CLAUDE.md`'s "goes over the bridge, which is
  asynchronous on the Dart side by construction" (a `build()` rule, and
  the file is not an agent's to change); ADR-0038 (RFC015 found no
  sentence it bends).

## Follow-up

- F099: the browser shell needs `removed_by_return` in the page, and
  the facade's function is native-only until the document crate is a
  dependency there (`bindings.md`).
- D036: its acceptance criteria hold on efe947c0 via 52a4a96a; the lead
  can close it without a commit.

## Noticed

- The plan's Phase 3 note: typing inside the round trip after `* `
  becomes `• ` is refused the same way. Not run here, and not touched
  (V4).
- `agent2/frontend/packages/keepclone_core/` holds untracked build
  leftovers from September; not this task's, left as found.
- Reviewer: a letter typed after moving the caret past the removed
  marker, before the re-read lands, goes in as many characters early as
  the marker had. Named in RFC015 and in `editor.md`; not tested.
- Reviewer: `mobile/CLAUDE.md` line 94 still says the bridge is
  asynchronous on the Dart side by construction; the maintainer may
  want to reword it now that one call is synchronous.
