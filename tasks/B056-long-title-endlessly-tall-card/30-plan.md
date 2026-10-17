# Plan — B056

The title gets Keep's bound in the editor: 999 characters, a longer
paste cut to fit, a character past it not added, a toast each time
(RFC018 option d). The rule is the core's. The shell asks the core
before it draws, so no frame shows text past the limit (RFC015 option
a). The card is not touched.

## Open to veto

No one was here to ask; each row is the obvious default, taken.

| # | Default | Why | What a veto changes |
|---|---|---|---|
| V1 | The limit counts Unicode scalars. | The core counts every title and body offset in scalars (`application/editor.rs:22-27`). Keep on Android likely counts UTF-16 units; the two agree for every letter in the BMP and differ only for characters outside it (most emoji): such a title holds up to 999 emoji here, about 499 in Keep. | UTF-16 counting in the core, with the cut kept at a scalar boundary. |
| V2 | The cut falls at a scalar boundary. It may split a grapheme (a letter and its accent mark, a flag, a joined emoji). | Android's own length filter cuts the same way; a grapheme rule needs a Unicode segmentation crate. | Cut back to the last whole grapheme; a dependency to measure first. |
| V3 | A title already longer than 999 is left whole. Nothing cuts it on read, on a merge or on a kept copy (`editor/content.rs:72`). In the editor it takes no insert; deletes work; a replace inside it takes what fits below 999. The card draws it whole. | Two devices each typing up to 999 merge past the limit; cutting on read would write, and lose text, with nobody typing. Nothing has shipped, so no older data exists. | Cut on the next edit, which loses text another device wrote. |
| V4 | Undo after a cut paste takes back what went in, as for any paste today. The cut tail is kept nowhere. | Keep's toast says the text was cut; nothing in Keep offers the tail back. | A tail kept for undo: new state in the session. |
| V5 | The toast says "Title is too long", the same for a paste and a keystroke, as a snackbar through the editor screen's `_say` (`note_editor_screen.dart:577-581`). A new one replaces the last. | The English of Keep's "Titel ist zu lang."; the editor's other Keep toasts ("Empty note discarded") are snackbars. A snackbar is a live region, so a screen reader reads it. | Other wording, or an Android toast through a platform channel. |
| V6 | The field asks the core synchronously before drawing, through a text input formatter on the title field: the formatter passes the title's length after the deleted range and the inserted text, the core answers what goes in and whether it was cut. The pure function lives beside `title_insert`, which uses it, so the two cannot disagree. Depends on `B045`, which lands the first synchronous call and the Dart seam it sits behind. | Keep never draws the extra character. RFC015 a admits a pure synchronous call. A formatter is Flutter's own place to refuse input before it reaches the controller, which avoids writing the field inside the keyboard's report. | A flag on `Reply::Edited` and a re-read: the paste or the character shows for one round trip, then goes. No dependency on B045. |
| V7 | The same answer folds a pasted line break into a space in the field at once. `titleInsertIsRewritten` (`title_operations.dart:34-35`) and its two callers (`open_note_editor.dart:740-745`, `:1148-1152`) go: no title insert holds a line break any more. The trap "`TitleInsert` folds a line break and does not say so" (`mobile/doc/architecture/editor.md:496-517`) is rewritten to what is true. | The shell's copy of the fold rule is the kind P001 keeps out of Dart, and the formatter makes it unreachable. | Keep the fold as today: the formatter applies the core's text only when it was cut. |
| V8 | The core's answer does not change. An insert the core cut answers `changed: true`; one with no room answers `changed: false`. No new `Reply` field, `Failure` or `Command`. | The shell asked first, so it knows. A shell that did not ask is cut silently, and the core's view log absorbs the difference as unseen ("The document is the judge", `application/editor.rs:719-747`), so its next read repairs the field. | A `cut` flag on `Reply::Edited`: a vocabulary change and the wasm check. |
| V9 | The cut applies while the keyboard is composing, as Android's own length filter does. | Keep's field behaves so; waiting for the composition to end would draw text past the limit. | Cut after the composition ends. |
| V10 | The number 999 is one constant beside `title_insert` in `keepclone-document`. No shell names it, and no Dart outside tests holds it. | P001: the rule in the core, the bytes in the shell. | — |

## Analysis

What the tree does at efe947c0:

```yaml
core, the rule:
  keepclone-document/src/editor/text.rs:354-369   title_insert: folds
      "\r\n", "\n", "\r" into one space, checks `at`, inserts. No length
      check anywhere.
  keepclone-document/src/session.rs:374-380       Session::title_insert,
      one undo step through `run`
  keepclone-document/src/editor/content.rs:72-88  write_title (copy
      review) writes a title whole, outside undo
core, the facade:
  keepclone-core/src/account/notes.rs:117-120,:196  NoteOperation::
      TitleInsert -> session.title_insert
  keepclone-core/src/application/messages.rs:670-673  Operation::
      TitleInsert { at, text }; :803-820 Reply::Edited (changed,
      automatic, caret, anchor_id, can_undo, can_redo)
  keepclone-core/src/application/view_log.rs:394-397  written_by counts
      the insert as the text sent; the document's own change is
      compared with it (application/editor.rs:724-747) and a mismatch is
      absorbed as unseen
binding:
  core/bindings/flutter/src/api.rs   no #[frb(sync)] function today
      (frb used at :18, :57); B045 adds the first
shell:
  mobile/lib/notes/editor/note_title_field.dart:76-80  the TextField,
      no inputFormatters
  mobile/lib/notes/editor/open_note_editor.dart:714-746  _titleReported
      diffs, sends TitleDelete then TitleInsert; :740 and :1148 ask a
      re-read for an insert holding a line break
  mobile/lib/notes/editor/input/title_operations.dart:12-24 the
      operations; :34-35 titleInsertIsRewritten
  mobile/lib/notes/editor/note_editor_screen.dart:772-778 builds
      NoteTitleField; :577-581 _say shows a snackbar
docs:
  core/doc/architecture/document.md:1151-1157  title_insert's row
  core/doc/architecture/application-api.md:429-431  the card's title
      row (stays true); :39 "every command: asynchronous" (B045 adds
      the exception)
  mobile/doc/architecture/editor.md:496-517  the fold trap
```

## Phases

### Phase 0 — after B045

B045 lands the first synchronous call, its record in
`core/doc/architecture/bindings.md`, and the Dart seam the shell asks
it through. This task adds its function the same way, and changes
nothing of that pattern.

### Phase 1 — the rule, in the core

- One pure function beside `title_insert`: from the title's length in
  scalars and the text to insert, what goes in (folded, cut to fit) and
  whether it was cut. `title_insert` uses it.
- The facade exposes it as a plain function; nothing about a session,
  an account or storage reaches it.

Claims, `keepclone-document` tests:

1. A paste into a title of 990 scalars leaves a title of 999: the old
   title and the paste's first 9 scalars.
2. An insert into a title of 999 writes nothing and the answer says
   nothing changed.
3. The fold comes before the count: a pasted "\r\n" is one scalar of
   the 999.
4. A title of more than 999 scalars, made by two devices' edits merged,
   reads whole, takes a delete, takes no insert, and after a delete
   takes what fits below 999.
5. Undo after a cut paste gives back the title as it was before the
   paste.
6. For titles near the limit and texts holding line breaks and
   characters outside the BMP, the function's answer is what
   `title_insert` writes.

Claims, `keepclone-core` tests:

7. Through `Command::Edit`, a `TitleInsert` past the limit stores 999
   scalars, and the next read's view lets the next title keystroke land
   where it was typed.
8. A `TitleInsert` that fits leaves no unseen change behind: its answer
   needs no read.

### Phase 2 — the binding (lands alone)

- The function in `api.rs` as a synchronous call, as B045's is.
- Regenerate both halves; the collision check after it.
- `core/doc/architecture/bindings.md`: the function joins the list of
  synchronous calls B045 starts.

### Phase 3 — the shell

- The function reached through `lib/core/`, behind the seam B045 made,
  so a test fakes the answer as data.
- A text input formatter on the title field asks it for every change
  that inserts text, draws the core's text, and keeps the caret and the
  composing region inside the text it drew. When the core says "cut",
  the screen shows the toast.
- `titleInsertIsRewritten` and its two callers go (V7).

Claims, widget tests through `NoteEditorScreen`, the fake core answering
as the real one:

9. A paste that would pass the limit: the first frame after it shows
   the cut text, the `TitleInsert` sent carries the cut text, and the
   toast shows.
10. A character typed at the limit: the field does not change, no
    `TitleInsert` is sent, and the toast shows.
11. A delete followed by typing at the limit: the typed text is taken
    and no toast shows.
12. A paste holding a line break is drawn folded on its first frame,
    and no note read is asked for it.
13. A paste that fits shows no toast.
14. The toast is in a live region of the semantics tree.

### Phase 4 — docs

- `core/doc/architecture/document.md:1151-1157`: the length bound in
  `title_insert`'s row, and that nothing else cuts a title (V3).
- `core/doc/architecture/application-api.md`: beside the `title:` row,
  a line that the editor bounds the title's length at 999 scalars and
  the card still draws it whole.
- `mobile/doc/architecture/editor.md`: the fold trap rewritten; how the
  field learns the core cut the text (it asks before drawing).

### Phase 5 — the handset

The steps go in `50-result.md` for the maintainer, with Gboard:
a 2,000-character paste into a title; typing past 999 while a word is
composing; TalkBack reading the toast.

## Files to modify

| File | Why |
|---|---|
| `core/crates/keepclone-document/src/editor/text.rs` | the constant, the pure function, `title_insert` through it |
| `core/crates/keepclone-document/src/editor.rs`, `src/lib.rs` | export the function |
| `core/crates/keepclone-core/src/lib.rs` (or the module B045 uses) | expose it on the facade |
| `core/crates/keepclone-document/tests/operations.rs`, `tests/undo.rs` | claims 1-6 |
| `core/crates/keepclone-core/tests/application_editor.rs` | claims 7-8 |
| `core/bindings/flutter/src/api.rs`, `frb_generated.rs`, `mobile/packages/keepclone_core/lib/src/rust/**` | the synchronous call, regenerated |
| `mobile/lib/core/` (the seam B045 adds) and its fake in `mobile/test/support/` | the shell's way to ask |
| `mobile/lib/notes/editor/note_title_field.dart` | the formatter, and a callback for the toast |
| `mobile/lib/notes/editor/note_editor_screen.dart` | pass the question and the toast to the field |
| `mobile/lib/notes/editor/input/title_operations.dart`, `open_note_editor.dart` | remove `titleInsertIsRewritten` and its two callers |
| `mobile/test/notes/editor/` (one new test file), `test/notes/editor/input/title_operations_test.dart` | claims 9-14; drop the removed function's test |
| `core/doc/architecture/document.md`, `application-api.md`, `bindings.md`, `mobile/doc/architecture/editor.md` | Phase 4 |

## Boundaries

- **The card is not touched**: `note_card.dart`,
  `note_card_metrics.dart`, `masonry_layout.dart`, `Card.title`, the
  preview's bounds. `ADR-0031` `r1` and `F054`'s criterion stay as
  they are.
- **No new message**: `messages.rs` keeps its `Command`, `Operation`,
  `Reply` and `Failure` variants and fields as they are (V8). The core
  answers a title edit as today.
- **No title is cut but by an insert**: not on read, not by a merge,
  not by `write_content`, not by a migration. `title_delete` and
  `title_delete_spans` do not change.
- **No rule in Dart**: no 999 and no list of line-break characters in
  `mobile/lib`. The shell asks; the fake answers what a test sets and
  learns no rule.
- **`open_note_editor.dart` changes only by the removal in V7**:
  `_titleReported`'s diff and send, `_sendEdit`, `_reconcile*`,
  `_burstSentAgain`, `_sendAgain`'s other lines stay as they are.
- **The body and the checklist rows get no bound.** Keep's body limit
  is a different question.
- **`api.rs` and the generated halves land alone**, after B045
  (`bindings.md`, "`api.rs` and the two generated halves are a serial
  merge point").
- **The wasm binding and the browser shell are not touched**; F099
  takes the call into the page, as B045 records.
- **`frontend/` is not edited** (F117).

## Definition of done

Product checks (`doc/toolbox.md`), no expected output written here:

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate 2>&1 | grep 'randomly pick one' | …
cd core && cargo build -p keepclone-flutter
cd mobile/packages/keepclone_core && fvm flutter test
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
# for the handset:
cd core && cargo ndk -t arm64-v8a -t x86_64 -o <jniLibs> build --release -p keepclone-flutter
cd mobile && fvm flutter build apk --debug
```

Assumptions about the tree, checked before the first edit:

- B045 has landed: `api.rs` holds one `#[frb(sync)]` function, and the
  shell reaches it through a seam in `lib/core/` that the fake in
  `test/support/` implements.
- `title_insert` (`text.rs:357`) is the only path a typed or pasted
  title takes into a note; `write_content` and sync imports are the
  only other writers of a title.
- No core test, example or measurement inserts a title past 999
  scalars through `title_insert`; `examples/state_size.rs:269` types
  one character at a time and stays below it.
- `NoteTitleField`'s `TextField` (`note_title_field.dart:76`) has no
  `inputFormatters`, and nothing else writes the title controller from
  the keyboard.
- `titleInsertIsRewritten` is used only at `open_note_editor.dart:740`
  and `:1148`, and tested only in `title_operations_test.dart`.
- The editor screen's `_say` (`note_editor_screen.dart:577`) is
  reachable where `NoteTitleField` is built (`:772`).

## Risks

- **A formatter that changes the value may restart input on Gboard**
  (the suggestion strip flickers, shift is lost). Shown only by the
  handset check.
- **A composing region cut through its middle** must stay valid, or the
  framework throws on the next frame. Claim 10 with a composing value
  is what shows it.
- **Another device's edit can lengthen the title between the question
  and the core's write.** The core then cuts more than the field shows;
  the read that edit's event asks redraws the field. Read from
  `application/editor.rs:719-747`, not run.
- **A typed burst refused for its view and sent again**
  (`_sendAgain`) against a title that grew meanwhile is cut silently by
  the core; the read that follows repairs the field, and the toast does
  not show for that cut.
- **B045 lands a different seam than this plan reads.** Phase 3 follows
  what landed; a broken assumption is a log line, not a signal.
