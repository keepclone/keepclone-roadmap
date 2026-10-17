# Result — B056

Branch `fix/B056-long-title-endlessly-tall-card`, cut from 176a145b
(B045) and rebased onto 0324aafd (D040). Tip: c47e20b6. The core gates
below ran on the rebased tree. The mobile and package gates ran again
on c47e20b6, which changes only two test files from it.

Under the lead: the lead set `in-progress`, commits this store and runs
`roady task review`; this session committed the worked repository on
the branch with the lead's permission.

## Commit

Committed as c47e20b6:

```text
fix(editor): stop a title at 999 characters, as keep does, and say so

A title had no length limit, so a pasted 2,000-character title made
one card as tall as it liked. Keep stops the title at 999 characters
with a toast; the card then draws it whole (RFC018 option d).

The core holds the rule: title_insert folds line breaks, then cuts to
the room left, through one pure function the shell asks synchronously
before it draws. A formatter on the title field draws the core's
answer, so no frame shows text past the limit or a line break, and the
screen says "Title is too long". The shell's own copy of the fold
(titleInsertIsRewritten) goes.

Closes B056
```

## Summary

- **Core.** `keepclone-document` has `TITLE_LIMIT` (999) and
  `editor::title_insertion(title_length, text)`: the text folded to one
  line, cut to the room left, and whether it was cut. `title_insert`
  writes exactly that answer. Nothing else cuts a title: a title merged
  past 999 is kept whole, takes deletes, takes no insert until below.
  `keepclone_core::title_insertion` is the facade's plain function; no
  message, reply or failure changed.
- **Binding.** `api.rs` gets a second `#[frb(sync)]` function,
  `title_insertion`, returning a `TitleInsertion { text, cut }` struct
  of its own; both halves regenerated.
- **Shell.** `CoreClient` gets a fourth member, `titleInsertion`. A
  `TitleInsertFormatter` on the title's `TextField` asks it for every
  value that inserts text, draws the core's text with the caret,
  selection and composing region carried into it, and calls
  `onTooLong` on a cut; the screen shows the snackbar "Title is too
  long". `titleInsertIsRewritten` and its two callers are gone (V7).
- **Card.** Not touched.

Where to look: `editor/text.rs` (the rule), `title_insert_formatter.dart`
(what the field draws), `note_editor_title_limit_test.dart` (the claims
through the screen).

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| A paste past 999 leaves exactly 999 and a toast shows | core: `a_paste_that_would_pass_the_limit_is_cut_to_fill_the_title_to_999`, `the_cut_counts_scalars_not_bytes`, `a_line_break_is_folded_before_it_is_counted`; widget: "a paste past the limit is drawn cut on its first frame, sent cut, and the toast says so" | the title holds 990 + 9 characters; the first frame with every reply held draws the cut text, the `TitleInsert` sent carries `012345678`, the snackbar shows |
| A character typed at 999 is not added; same toast | core: `a_character_typed_into_a_title_of_999_writes_nothing`; widget: "a character typed into a full title is not drawn, not sent, and the toast says so", and its composing twin | no version, nothing to undo; the field keeps 999 characters, no `TitleInsert` is sent, the toast shows; with a word composing the region stays (996, 999) and the caret 999 |
| Editing inside a full title works; delete then type takes the typed text | core: `a_title_merged_past_the_limit_is_kept_whole_and_takes_no_insert`; widget: "a delete in a full title and then a character typed takes the character, with no toast"; widget: "a word selected in a full title and pasted over with a longer one is asked about without the word, and cut to fit" | a delete is not asked about; the next character is asked at 998 and lands; no toast. A replace in one report (`hello` selected at the end of a full title, `goodbye` pasted) is asked at 994, the title's length without the word, and draws `goodb` with the caret at 999 and the toast |
| The rule is in the core; the shell shows the toast | core: `what_a_title_insert_writes_is_what_the_shell_is_told` (7 lengths × 6 texts, line breaks, emoji, combining accents), `a_title_insert_past_the_limit_stores_999_and_the_next_read_catches_up` (a shell that did not ask is cut by the core, and the next read's view takes the next keystroke where it was typed); package: `title_insertion_test.dart` against the real library | the core cuts whatever it is sent; `grep -rn 999 mobile/lib` finds no limit (see Tests) |
| A screen reader hears the toast | widget: "a screen reader hears the toast: it is in a live region" | the toast's text has an ancestor semantics node flagged `isLiveRegion` |
| Card and its docs unchanged; application-api.md names the bound; editor.md says how the field learns the cut | `git diff 0324aafd c47e20b6 --stat` touches no `note_card*.dart`, `masonry_layout.dart`, ADR; `application-api.md` `title:` row; editor.md "A title insert is drawn as the core will write it" | as stated |
| `frontend/` not edited | `git diff 0324aafd c47e20b6 --stat -- frontend` | empty |
| Tests prove the claims; the gates are clean | Tests below | as listed |

**Each check can fail.** Mutations run on this tree and reverted:

- `title_insert` asking `title_insertion(0, text)` (no room taken into
  account): of the new core tests the filter `title` runs, the 6 that
  check a cut fail, in all three files; the fitting-insert guard
  passes, as it does on the base.
- The formatter left off the field (`inputFormatters: const []`): all 7
  widget tests of the first round fail.
- `onCut` never called: the 4 toast tests of the first round fail.
- The offset after the insert not moved by the cut: 5 widget tests of
  the first round fail.
- The removed range ignored when the title's length is counted
  (`removed * 0` in `_lengthLeft`, the reviewer's mutation): the
  replace test fails, and the other 737 editor tests pass
  (`B056-r3-mutation-length-left`).

`a_title_insert_that_fits_leaves_nothing_for_a_read_to_catch_up` (claim
8) holds on the base too: it guards that the cut path adds no unseen
change to an insert that fits, not the change itself.

## Changes

| File | What it now does |
|---|---|
| `core/crates/keepclone-document/src/editor/text.rs` | `TITLE_LIMIT`, `TitleInsertion`, `title_insertion`; `title_insert` writes its answer |
| `core/crates/keepclone-document/src/editor.rs` | exports the three |
| `core/crates/keepclone-core/src/lib.rs` | `title_insertion(u32, &str)`, native-only, type kept off the root |
| `core/bindings/flutter/src/api.rs`, `frb_generated.rs`, `mobile/packages/keepclone_core/lib/src/rust/*` | the synchronous call and its struct, regenerated |
| `mobile/lib/core/core_bindings.dart`, `core_client.dart`, `bridge_core_client.dart` | the fourth member; the bridge logs a throw and answers the insert as asked |
| `mobile/lib/notes/editor/title_insert_formatter.dart` (new) | asks the core, draws its text, carries caret, selection and composing region, calls `onCut` |
| `mobile/lib/notes/editor/note_title_field.dart`, `note_editor_screen.dart` | the formatter on the field; the screen passes the question and the toast |
| `mobile/lib/notes/editor/input/title_operations.dart`, `open_note_editor.dart` | `titleInsertIsRewritten` and its two callers removed; `_MineToo` delegates the new member |
| tests | 6 + 1 in `keepclone-document`, 2 in `application_editor.rs`, 3 in the package, 2 in `core_client_test.dart`, 8 in the new `note_editor_title_limit_test.dart`; dropped: the removed function's 3 tests and `open_note_editor_test.dart`'s "a title insert holding a line break is reconciled", which wrote the controller past any formatter and asserted the removed reconcile (claim 12 replaces it through the screen); 7 test doubles implement the new member |

## Tests

| Gate | Result |
|---|---|
| `cd core && cargo fmt --check` | clean |
| `cd core && cargo clippy --all-targets -- -D warnings` | clean |
| `cd core && cargo test --no-fail-fast` | 108 binaries: 1954 passed, 0 failed, 62 ignored |
| `cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings` | clean |
| `flutter_rust_bridge_codegen generate`, twice | the second run left every generated file's md5 unchanged |
| bare-name check | only `Enrolment`, `Account`, `Storage`, `SecureStore`, each one item by two paths |
| `cd core && cargo build -p keepclone-flutter` | built |
| `cd mobile/packages/keepclone_core && fvm flutter test` | 25 passed, the 3 new among them (B056-r3) |
| `cd mobile && fvm dart format .` | 0 changed |
| `cd mobile && fvm flutter analyze` | No issues found |
| `cd mobile && fvm flutter test` | 2318 passed, 0 failed (B056-r3). The first run failed one, `open_note_editor_test.dart` "a title insert holding a line break is reconciled": a test of the reconcile V7 removes; dropped (see Changes) |
| `cairn arch check`, `cairn adr check` | No findings |
| `grep -rn 999 mobile/lib`; `grep -rnF '\r' mobile/lib` | both empty. On 176a145b the second finds `titleInsertIsRewritten`, the shell's copy of the fold |

Not run: the `cargo ndk` and `flutter build apk` rows — the handset
check is the maintainer's.

## Device check

For the maintainer, on a phone with Gboard, on a build of this branch:

1. Open a note. Copy a text of about 2,000 characters and paste it into
   the title. The title holds 999 characters, the snackbar says "Title
   is too long", and the card in the list shows the whole 999.
2. In that full title, type a letter at the end while Gboard shows a
   word suggestion (a word composing). The letter does not appear, the
   snackbar shows again, and the suggestion strip and shift state do
   not flicker or reset (Risk: a formatter that rewrites a value may
   restart input on Gboard).
3. Delete one character and type one: it is taken, with no snackbar.
4. Paste a text holding a line break into an empty title: it shows as
   one line at once, with a space where the break was.
5. With TalkBack on, repeat step 2: TalkBack reads "Title is too long".

## Documentation

- `core/doc/architecture/document.md` — `title_insert`'s row: the
  fold, then the cut at `TITLE_LIMIT`; nothing else cuts a title.
- `core/doc/architecture/application-api.md` — the `title:` row names
  the editor's bound and that the card draws the 999 whole; the
  "every command" row names both synchronous calls.
- `core/doc/architecture/bindings.md` — the section is now "A call is
  synchronous only because it is pure", with both calls, why
  `TitleInsertion` is off the core's root, and F099's need for both in
  the page.
- `mobile/doc/architecture/editor.md` — the fold trap rewritten as "A
  title insert is drawn as the core will write it" (the formatter, the
  toast, the carried composing region, the silent cut when the shell did
  not ask); the optimistic-field paragraph, the `automatic` row and
  "Where the rules are not" follow.
- `mobile/doc/architecture.md`, `mobile/doc/slices/core/core.md` — four
  members; `mobile/doc/slices/editor/editor.md` — the new file.
- Left alone: ADR-0031 and every card doc (the card is not touched).

## Follow-up

- F099 (backlog) has to load `title_insertion` into the browser page as
  well as `removed_by_return`; bindings.md says so, F099 itself is not
  edited.

Folded in: `mobile/doc/slices/editor/editor.md` said "The four files
under `input/`"; there are seven, and the count is gone.
