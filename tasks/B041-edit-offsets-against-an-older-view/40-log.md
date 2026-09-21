# Log

## Baseline, before the first edit

Branch `fix/B041-edit-offsets-against-an-older-view`, cut from
`c1af3be1f559c2083c38c82fcb69a3e391dcae6d` (main's tip, F113's editor on
it).

```yaml
cd core && cargo fmt --check:                       clean
cd core && cargo clippy --all-targets -- -D warnings: clean (exit 0)
cd core && cargo test:                              green (exit 0)
disk: core/target 7.6G at the start; / 89% used
```

The rest of the Definition of done (the wasm build, the two `cargo ndk`
lines, the regeneration gate, the two Flutter suites, `tool/measure`) is
run at the end against the same tree; nothing in it was red at the start
of the branch because the branch is `main`'s tip unmodified.

## Readings the plan left open, and what was taken

```yaml
TextEdit's integer width:
  the plan writes Retain(u32)/Insert(u32)/Delete(u32); taken as usize.
  keepclone-document counts every length in usize (len_unicode, the
  Range<usize> delete_text takes), so u32 would have added a lossy cast
  at every use inside the crate. The wire is unaffected: view stays u32
  (V1).
one event carrying two roots:
  an import that moves the body and the title is one Loro event with two
  ContainerDiffs; each becomes its own log entry, so such an import
  advances the view by 2. The shell carries a number it never
  interprets, so this costs nothing, and per-field entries are what lets
  a title operation rebase through the title's deltas alone (row 12).
step 2 before step 3:
  rows 18/19 ("any operation -> ViewOutOfDate") and row 21 ("an
  operation that names no position never refuses") both read on a
  positionless operation. The plan's own order settles it: step 2
  (the view must be one the core holds) runs before step 3 (positionless
  ops apply untouched), so a positionless op naming an unreachable view
  is refused and row 21 is about the transform under a view the core
  holds.
```

## What can fail, proved

Each entry: the production line broken, the test that went red, restored.

```yaml
- claim: the watch is renewed with the document compaction replaces (R2)
  test:  keepclone-document tests/text_changes.rs
         a_document_replaced_by_compaction_goes_on_reporting
  broke: dropped the `if self.watch.is_some() { reopened.watch_… }` from
         LoroDocument::reopened_as_self
  red:   |
    assertion `left == right` failed: the watch is renewed with the
    document compaction replaces
      left: 0
     right: 1
```

```yaml
- claim: an operation is read in the view it named
  test:  keepclone-core tests/application_view.rs, 18 of the 31 rows
  broke: `if false &&` on the `!log.is_current(view)` arm of
         Application::rebased, so nothing is ever transformed
  red:   |
    text_typed_after_somebody_elses_insertion_keeps_its_place
      left: "oat Oat !milk"
     right: "oat Oat milk!"
    — the description's own case, character for character

- claim: the tie-break is V3's (forward for a position that opens)
  test:  an_opening_position_holds_on_to_the_text_that_followed_it,
         a_backspace_takes_back_the_persons_own_character,
         the_head_of_the_text_is_not_a_special_case,
         a_keystroke_after_an_automatic_list_continuation_lands_past_it
  broke: Anchoring::Backward -> Anchoring::Forward in view_log::map_offset
  red:   |
      left: "Oat Xoat milk"     left: "OatXX milk"
     right: "Oat oat Xmilk"    right: "OaXXX milk"

- claim: a delete drawn around a remote insertion keeps it (D2b)
  test:  a_delete_around_a_remote_insertion_keeps_what_it_was_drawn_around,
         a_delete_around_two_remote_insertions_keeps_both,
         a_two_span_delete_that_joins_lines_keeps_the_first_lines_attributes
  broke: rebased DeleteText's two ends with map_offset instead of
         map_range, so it is one span again
  red:   |
      left: "buy  milk"         left: "buy Y milk"
     right: "buy XXX milk"     right: "buy XY milk"
    — the remote text is seen lost

- claim: an Edit's automatic tail is logged as unseen (D3)
  test:  a_keystroke_after_an_automatic_list_continuation_lands_past_it,
         an_automatic_edit_is_written_down_as_a_change_the_shell_did_not_make
  broke: dropped `log.absorb(changes.into_iter().skip(1))`
  red:   |
      left: "1. milk\noats2. "      left: 0
     right: "1. milk\n2. oats"     right: 1

- claim: the log is pruned at 64 and says so (V6)
  test:  a_view_the_log_no_longer_reaches_is_refused_with_what_is_held
  broke: `while self.entries.len() > usize::MAX` in ViewLog::absorb
  red:   the 65th entry no longer refuses; the panic is the
         `refusal(&refused)` helper, the reply being Edited

- claim: the randomized convergence property
  test:  local_operations_land_where_they_meant_whatever_lands_between_them
  broke: the same `if false &&` as the first entry
  red:   |
    seed 1: the document was EeidgF2DIKGJHb3f4Cj567Bhk89
      left: "EF2DIKGJH34C567B89"
     right: "E012FA4GIKHJ8CB9"
```

## Corrections to the plan

```yaml
step 6 rebases the kept entries against the operation in the VIEW's
coordinates, not against `changes[0]`:
  the plan's step 6 says to rebase every kept entry against the first
  change the document reported, which is counted in the document. An
  entry is counted in the view it was absorbed into, and the two are
  different texts; transforming across them is type-wrong and gives the
  wrong answer wherever the operation and the entry touch the same
  characters (an insert inside a span the entry deleted, say). So the
  entries are transformed against what the operation writes counted in
  the view it named — Jupiter's own pairwise pass.
  What the plan wanted from the document is kept: the document's first
  reported change is compared with what the rebased offsets said, and an
  operation that wrote something else — an armed backspace taking an
  automatic edit back, a list command, a repair — has ALL of what it
  wrote written down as unseen instead. So "the editor wrote more than
  the offsets said" is still answered by the document and not by a
  guess, and it is answered on the safe side.
step 8 runs before step 6:
  dropping what the named view has already seen first is what leaves the
  entries that remain in one coordinate frame, which is what the pairwise
  transform needs. Every operation in flight names the same view (the
  shell reconciles only with nothing in flight), so nothing can ask for a
  dropped entry; one that does is ViewOutOfDate, which is row 18.
a fork-reset note's log is dropped:
  refresh_open_notes opens a fresh session over a document a fork
  replaced (R2's other half). The entries counted against the document
  that is gone name nothing, so Account::take_reset_open_notes reports
  those notes and the editor puts a fresh log in their place. The next
  operation carrying an old number is ViewOutOfDate, which is what the
  NoteChanged raised beside it already tells the shell to answer.
```

## The shell's half, proved the same way

```yaml
- claim: the fixture and the Dart fake both say what the core says
  broke: `"view": 1` on the fixture's second edit step
  red:   |
    Rust  golden_path.rs: "fixtures/golden-path.json is not what the
          core answers: step 6 (a line typed under it) claims ..."
    Dart  golden_path_test.dart: the probe's walk throws inside the
          fake ("the golden path expects ... and the shell sent ..."),
          so the probe draws nothing and
          `Expected: exactly one matching candidate / Actual: Found 0
          widgets with text "Shopping"`

- claim: the field and the view it is the view of move together
  test:  open_note_editor_test.dart, the four rows of
         "an operation names the view its offsets were counted in"
  broke: dropped `_view = note.view` from OpenNoteEditor._show
  red:   |
    every send carries the view the field is showing  Actual: <0>
    a note read while another device typed moves ...  Expected: <1>
    a refused view is reconciled, and does not loop   Expected: <2>
```

## The gate, in full

Every line run from this worktree, against the shared stack on `:8080`,
which was neither restarted nor rebuilt.

```yaml
cargo fmt --check:                                    clean
cargo clippy --all-targets -- -D warnings:            clean
cargo test:                                           green
cargo build --target wasm32-unknown-unknown -p keepclone-wasm: ok
cargo clippy --target wasm32-… -p keepclone-wasm:     clean
cargo ndk -t x86_64 clippy -p keepclone-flutter:      clean
cargo ndk -t arm64-v8a -t x86_64 build --release:     ok, jniLibs written
cargo build -p keepclone-flutter:                     ok
regenerating moves nothing:                           0
the bare-name collision line:                         printed nothing
mobile/packages/keepclone_core fvm flutter test:      19 passed
mobile fvm flutter analyze:                           no issues
mobile fvm flutter test:                              172 passed
fvm dart format:                                      0 changed
cargo build --release -p keepclone-flutter[ --examples]: ok
fvm flutter test tool/measure (release, shared stack): 3 passed
grep -rn ViewOutOfDate core/crates/keepclone-core/src mobile/lib: 5
grep -rn "offset that has moved" mobile/doc/…/editor.md: nothing
grep -rn TextDelta keepclone-document/src, not src/loro/: nothing
```

### The keystroke, over the bridge

Measured over the release library against the shared stack, 200
samples, `c1af3be` (before) and this branch (after):

```text
                       before            after
one keystroke   median 989us      median 995us
                  mean 990us        mean 1003us
Command.phase   median 162us      median 148us
```

The fast path is the one comparison it was meant to be: an operation
naming the view the core holds takes no transform at all, and the
subscription's cost on a local commit does not show above the noise
between two runs of the same measurement.

## Not run

`F113`'s by-hand check 4 — two devices on one note, typing into one
while the other's edit lands — was not run: it needs the emulator, and
this session was told not to restart or wipe it. Its automated twin is
`tool/measure`'s whole slice, which does land device B's edit in the
open note, and the matrix row it would exercise is
`text_typed_after_somebody_elses_insertion_keeps_its_place`.

## The commit

Squashed onto `c1af3be1f559c2083c38c82fcb69a3e391dcae6d`. The
pre-squash tip was `c0130ea054481c92d43ebaf220d4d0ad58d0cf57`, over
four working commits (the document crate, the core, the tests, the
shell, the docs). Nothing was pushed.

## Rebased onto F111

`git rebase --onto 9db7ea9 c1af3be` — one commit, no conflict. F111
touched nothing under `core/`, so the release, NDK and `tool/measure`
lines were not re-run; the numbers above still stand.

### The seams, checked rather than assumed

```yaml
a required field on a freezed class:
  nothing F111 added constructs a Note, a Command.edit or a
  Command.holdCaret, and nothing of it decodes the fixture — the
  analyzer is clean, which is the check that would have said otherwise
  (bindings.md, "A field renamed in Rust is a Dart analyzer error at
  every call site"). The five auth screens and their tests reach the
  core through lib/core/ for accounts and devices only.
the probe's "write a note":
  still pushes NoteEditorScreen, which builds OpenNoteEditor, which
  takes its view from the Note it draws. The probe names no offset of
  its own, so there was nothing to carry the view through.
  no_secret_is_rendered_test.dart walks that button against a core that
  refuses everything, so it exercises the refusal path and builds no
  Note.
the shared seam:
  test/support/fake_core_client.dart is imported by six F111 tests and
  by this task's golden-path probe. It needed no change for either: the
  decoder's shape does not reach it.
the doc index rows:
  mobile/doc/architecture.md has three rows for three pages in
  architecture/, none duplicated and none lost; F111 added auth.md's
  and this task left editor.md's. That row and the editor slice page
  now say what the page gained — an offset is counted in the view the
  operation names — which is the only thing either was missing.
  `cairn arch check | grep mobile/` is 0.
regenerating on the rebased tree:
  still moves nothing (0), and .fvmrc is untouched.
```

### The gate, re-run

```yaml
cargo fmt --check:                            clean
cargo clippy --all-targets -- -D warnings:    clean
cargo test:                                   848 passed, 0 failed, 39 ignored
cargo build -p keepclone-flutter:             ok
regenerating moves nothing:                   0
packages/keepclone_core fvm flutter test:     19 passed
mobile fvm flutter analyze:                   no issues
mobile fvm flutter test:                      302 passed
fvm dart format:                              0 changed
cairn arch check | grep mobile/ | wc -l:      0
```

The commit is `44179b1`, parent `9db7ea9`. Nothing was pushed.
