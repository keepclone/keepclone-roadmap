# Plan

Prepared at `344a02b` with the maintainer absent, so every fork below is
closed with a default and stays open to veto. Read **Open to veto**,
**Boundaries** and **Definition of done**; the rest is the executor's.

**This is an `F110` serial set. It lands alone** (`bindings.md`, "`api.rs`
and the two generated halves are a serial merge point"), as `B041` did.

---

# Open to veto

Defaults this preparation took. Strike a row and the executor takes the
other side.

| # | Default taken | The other side, and why not |
|---|---|---|
| V1 | **Two flat fields on `Note`, not a nested type**: `unchecked_rows: Vec<ChecklistRow>` and `checked_rows: Vec<ChecklistRow>`. `shows_checkboxes` already says whether the mode is on, and two lists are what `F114` reads. | `checklist: Option<Checklist>`, which would say "mode off" in the type instead — at the cost of a second type, and of a `Checklist` in `messages.rs` standing beside `keepclone_document::Checklist`, re-exported at the crate root (`keepclone-core/src/lib.rs:68`). That is the bare-name key frb picks arbitrarily from (`bindings.md`); no document type appears in the generated Dart today, so the risk is unproven rather than dismissed, and the gate's collision line is what would settle it. |
| V2 | **The names are `unchecked_rows` / `checked_rows`** (`uncheckedRows` / `checkedRows` in Dart and in the fixture). | Bare `unchecked` / `checked` — `note.checked` reads as a bool beside `Line.checked`, which it is not. |
| V3 | **`ChecklistRow { line: u32, parent: Option<u32>, context: bool }`**, mirroring `ChecklistItem` one for one with `usize` narrowed through the existing `count()`. No further field. | Add `indented` or `checked`: the first is `parent.is_some()` and is already on `Line`, the second is what the section it stands in says. |
| V4 | **Both lists are empty while `shows_checkboxes` is false**, from an explicit branch in `note_of`. | Fill them always. `Checklist::of` over a hidden-box body answers every line as an unchecked row — a view nobody draws, and one a shell would have to learn to ignore. |
| V5 | **The conversion lives in `application/editor.rs`**; `messages.rs` gains the struct and the two fields and no import. | Convert in `messages.rs`: it would pull a document type into the file that must stay free of them and of every `cfg`, which is what makes the wasm target a real check on it (`application-api.md`, "The rule the shape is held to"). |
| V6 | **`Order::of` runs twice per note read** — once in `lines_of`, once inside `Checklist::of`. | Thread one `Order` through both: two functions coupled for a cost nothing has measured, on a path walked when a note opens and when a remote change lands, never per keystroke. |
| V7 | **The new application-layer test goes in `core/crates/keepclone-core/tests/application_editor.rs`**, the file that already drives the editor through `Session::dispatch`. | A file of its own for one subject the existing file already covers. |
| V8 | **The golden-path fixture's `noteRead` note carries the two keys as empty arrays, and the fixture gains no step.** | Add a `showCheckboxes` step so one row crosses non-empty through both replays. It would re-cut every later step's expected reply — the note's lines, the card's preview plan, `tickedCount` — for a claim `application_editor.rs` carries directly. This is the row most worth striking if the maintainer wants the Dart decoder exercised. |
| V9 | **No new enum, so `src/third_party/keepclone_core/application/messages.rs` and `tests/vocabulary_stubs.rs` are not touched.** | — a struct with `pub` fields is not forced opaque; only enums need a stub. |

---

# Boundaries

```yaml
the wire:
  - core/bindings/flutter/src/api.rs gains no line. A new message costs
    zero there (bindings.md). If the executor believes it needs one, it
    stops and says so
  - no new Command, Operation, Reply or Failure, and no new enum
    anywhere. The ten checklist operations are untouched
  - no usize on the wire (application-api.md): every count and index is
    u32, and Option<u32> for the parent
  - messages.rs imports no document type and carries no cfg. That is
    what keeps the wasm target a real check on it
the document crate:
  - core/crates/keepclone-document/** is READ, never edited. Checklist,
    ChecklistItem and Order are used as they stand; no method is added
    to Session or to the Document trait, and Checklist::of's rules —
    the order, the context row, which section a line falls in — are not
    restated, adjusted or second-guessed in the facade
what does not move:
  - Note.lines stays the body in text order and lines_of is not changed.
    Nothing is reordered to make the new answer
  - Line gains no field
  - the view and the view log are B041's: no field, no refusal and no
    entry is added, and note_of's `view` argument is passed through
    unchanged
  - preview.rs and cards.rs are not touched. The card reads
    Checklist::of its own way; it is not refactored into a shared helper
    "while we are here"
the Dart side:
  - mobile/lib/** is NOT touched. This task adds the answer; F114 draws
    it. Nothing under mobile/lib may name uncheckedRows or checkedRows
    when this task is done
  - the only hand-written Dart that changes is
    mobile/test/support/golden_path.dart and
    mobile/test/notes/editor/note_fixture.dart, and only as far as the
    analyzer demands
  - mobile/packages/keepclone_core/lib/src/rust/** and
    core/bindings/flutter/src/frb_generated.rs are regenerated, never
    hand-edited
  - frontend/** is read-only and nothing imports from it
no back-compat:
  - nothing has shipped. The new fields are required; no
    #[serde(default)] to keep an older fixture parsing, and no document
    or comment says what the answer used to be
```

---

# Definition of done

## The gate

Every line is a row in `doc/toolbox.md`, except the four greps, which are
narrow enough that only this change moves them. The executor establishes
its own baseline before the first edit (step 1); `cfg`/document imports in
`messages.rs` were 0 at `344a02b`.

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test

cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  && git -C ../../.. status --porcelain core/bindings/flutter mobile/packages \
     | grep -v '^??' | wc -l          # 0: regenerating moves nothing
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate 2>&1 \
  | grep 'randomly pick one' \
  | perl -ne 'my ($k) = /\(key="([^"]+)"/; my %n; $n{$1} = 1 while /"name":"([^"]+)"/g; print "$k\n" if keys %n > 1'
                                      # prints nothing: ChecklistRow is
                                      # bound to one definition

cd mobile && fvm flutter analyze      # No issues found!
cd mobile && fvm flutter test         # all green, with no core library built

grep -rnE "keepclone_document|cfg\(" \
  core/crates/keepclone-core/src/application/messages.rs | wc -l   # 0
grep -rn "ChecklistRow" core/bindings/flutter/src/api.rs | wc -l   # 0
grep -rnE "uncheckedRows|checkedRows" mobile/lib | wc -l           # 0
git status --porcelain frontend | wc -l                            # 0
```

The fixture and both generated halves change, so the real library is
driven once as well. It needs the machine-wide stack on `:8080` and the
second device's binary, which the two builds above it produce:

```sh
cd core && cargo build --release -p keepclone-flutter
cd core && cargo build --release -p keepclone-flutter --examples
cd mobile && KEEPCLONE_CORE_LIB=../core/target/release/libkeepclone_flutter.so \
  fvm flutter test tool/measure
```

Quote no number from a debug library.

## Claims the suite has to carry

Each is a claim, not a recipe; how to isolate it is the executor's.

- a note whose `shows_checkboxes` is false answers both lists empty,
  however its body reads;
- with it true, every unticked line stands once in `unchecked_rows` and
  every ticked one once in `checked_rows`, and no line is an item twice;
- **after a `Drag` the two orders disagree in one answer**: the checklist
  rows read in the order the drag made, while `lines` still reads in text
  order. This is the property that has nothing pinning it today and the
  reason a shell may not derive the view;
- a nested row names its flat parent's text index in `parent`; a flat row
  names none;
- a run of ticked nested lines under an unticked parent is preceded in
  `checked_rows` by one row with `context: true` naming that parent, and
  that parent also stands in `unchecked_rows`;
- turning the boxes off empties both lists again in the same session;
- the golden path replays with the two new keys on the `noteRead` note,
  through the Rust replay and through the Dart decoder.

---

# Analysis

## What the core answers today

```yaml
has the view:   Checklist::of(&[Line]) and ChecklistItem{line,parent,context}
                in core/crates/keepclone-document/src/model.rs:485-548,
                reached by Note::checklist() (model.rs:663). The card
                reads it in application/preview.rs:93
lacks the view: the editor's answer. note_of
                (core/crates/keepclone-core/src/application/editor.rs:585)
                builds Note.lines through lines_of, in TEXT order, and
                messages.rs's Line (l. 1223) carries spans, heading,
                checked and indented — no key, parent, rank or position
not derivable:  a drag writes placements and never text (document.md
                D11), so after one drag the text order is not the
                checklist's; the document crate pins exactly that in
                tests/checklist.rs:116. Deriving it in Dart is also a
                checklist rule in the shell, which
                mobile/doc/architecture/editor.md forbids by name
```

`lines_of` already builds an `Order::of(lines)` for `indented`, so the
resolved nesting is half-answered and the sections are not.

## What already exists and is reused

```yaml
count(usize) -> u32:   editor.rs:693, saturating, for line and parent
Order / Checklist:     imported into editor.rs from keepclone_document
                       the way StoredLine and StoredNote already are
shows_checkboxes():    note.shows_checkboxes(), already read at
                       editor.rs:598 for the field of the same name
```

## Why the answer is plain data

`ChecklistRow` is three scalars: `u32`, `Option<u32>`, `bool`. It carries
no handle, no id and no reference into the document, so it crosses
`flutter_rust_bridge` and `postMessage` alike — the rule
`application-api.md` holds the whole API to, and what `U010` checked for
`F099`'s web shell. The struct's fields are all `pub`, so frb does not
force it opaque and no attribute stub is needed; only enums need one.

## No test pins this today

`core/crates/keepclone-core/tests/application_editor.rs` drives
`ShowCheckboxes`, `Drag`, `Indent` and `SetChecked` (l. 329-345, 511-515)
and asserts on `note.title`, `note.shows_checkboxes` and
`note.lines[0].spans` — never on an order. The claim this task adds has
nothing standing behind it at `344a02b`.

---

# Implementation Strategy

**One struct, two fields, one branch.** `messages.rs` declares
`ChecklistRow` and puts the two `Vec<ChecklistRow>` on `Note`.
`note_of` asks `note.shows_checkboxes()` once: false gives two empty
vectors, true gives `note.checklist()` mapped row by row. The mapping is
a private function beside `span_of` and `attachment_of`, which is where
every other document-to-vocabulary conversion in this file already lives.

**The facade restates no checklist rule.** Which section a line falls in,
what order the rows read in, where a context row goes and what `parent`
means are all `Checklist::of`'s, and the facade copies its answer across
without touching it. That is what keeps the document crate the one place
the rule is written, and it is why the mapping is three field
assignments and nothing else.

**Rejected on the way.** A nested `Checklist` message (V1). A `checked`
or `indented` field on the row (V3). Filling the lists while the boxes
are hidden (V4). Sharing a helper with `preview.rs` — the card counts
items and drops empty ones, the editor drops nothing, and one function
serving both would carry a flag.

---

# Files to Modify

| File | Why |
| --- | --- |
| `core/crates/keepclone-core/src/application/messages.rs` | `ChecklistRow`, documented as what a row names; the two fields on `Note`, documented as sections in checklist order and empty while the boxes are hidden |
| `core/crates/keepclone-core/src/application/editor.rs` | the import, the branch in `note_of`, and the row mapping beside the other conversions |
| `core/crates/keepclone-core/tests/application_editor.rs` | the claims above, `Drag` first |
| `core/crates/keepclone-core/fixtures/golden-path.json` | `"uncheckedRows": []`, `"checkedRows": []` on the `noteRead` note (`showsCheckboxes` is false there) |
| `core/bindings/flutter/src/frb_generated.rs` | regenerated |
| `mobile/packages/keepclone_core/lib/src/rust/**` | regenerated, `messages.freezed.dart` included |
| `mobile/test/support/golden_path.dart` | `_note` builds the two lists; a `_checklistRow` decoder beside `_line` |
| `mobile/test/notes/editor/note_fixture.dart` | `noteOfLines` (l. 40) is the one place `Note(` is built; the two lists arrive empty. Its header counts `Note`'s required fields and is already wrong — ten today, twelve after this |
| `core/doc/architecture/application-api.md` | "The editor session": what the two lists answer, and that the shell draws them rather than deriving them |

Not touched, and checked: **`core/bindings/flutter/src/api.rs`** — a new
message costs zero lines there. **the third-party stubs and
`tests/vocabulary_stubs.rs`** — no enum is added. **`core/bindings/wasm/`**
— it names no `Note`. **`mobile/lib/**`** — a boundary, with a gate line.

No slice moves and no edge is added: both files are already in
`core/application`, which `cairn context` confirms.

---

# Task Checklist

1. Establish the baseline: run every gate line at the branch point and
   write the numbers down.
2. `ChecklistRow` and the two fields in `messages.rs`. `cargo test` red
   where it should be.
3. `note_of`: the branch and the mapping. `cargo test` green again
   except the fixture.
4. The claims in `application_editor.rs`, the `Drag` one first. Each
   load-bearing claim is seen red before it is green: the `Drag` one
   against step 2's still-empty answer, the `context` one against a
   mapping that drops the flag, the `shows_checkboxes` one against a
   `note_of` that fills unconditionally.
5. The fixture, then `cargo test -p keepclone-core --test golden_path`.
6. Regenerate both halves; the no-op line and the collision line.
7. The two Dart test-support files; `fvm flutter analyze`, `fvm flutter
   test`.
8. `application-api.md`.
9. The whole gate, `tool/measure` included, then `50-result.md`.

---

# Risks

```yaml
the regeneration is the serial point:
  two branches that both regenerate conflict in files nobody can merge
  by reading. What would show it: a conflict in frb_generated.rs or
  messages.freezed.dart. The mitigation is order, not code — this task
  lands alone and before F114
the fixture covers the fields only empty:
  V8's cost. A wrong key name in the Dart decoder is caught (the decoder
  asserts the key is present), a wrong row mapping in Dart is not. What
  would show it: F114's first widget test over a real answer. Strike V8
  to close it here instead
Order::of twice per note read:
  V6. A note is read when it opens and when a remote change lands, not
  per keystroke, so nothing here is on the keystroke path. What would
  show it: tool/measure's keystroke median moving, which it should not,
  since Edited carries no Note
the two lists and lines can disagree about nesting:
  lines_of derives `indented` from Order::of and the row derives
  `parent` from the same Order, so they cannot — unless the mapping
  starts computing either itself. What would show it: a claim asserting
  lines[row.line].indented == row.parent.is_some() for every non-context
  row
Option<u32> across frb:
  it reaches Dart as a nullable field that is NOT `required` in the
  constructor — `Note`'s own `colour` and `updatedAt` already do
  (`lib/src/rust/third_party/keepclone_core/application/messages.dart`).
  So a `ChecklistRow` built in Dart with `parent` simply left off is a
  flat row, and a mis-mapped parent is not a compile error. What would
  show it: the claim that a nested row names its parent
```
