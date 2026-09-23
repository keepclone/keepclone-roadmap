# Log — B076

## Drift against b35575d (the plan was read at 870cd9f)

roady warned the plan is older than F128's result. Every seam still
holds; only line numbers and one boundary moved:

```yaml
inline_label_picker.dart:31-34      unchanged (named at 32-34)
note_editor_screen.dart:208-213     now 203-218 (_attach, _create);
  the picker's callbacks at 361-362, not 312-313
application/labels.rs:52,78         now 111 (create), 136 (rename)
document labels.rs:157, 339         now 181 (create), 372 (find_by_name),
  fold at 417
tests/application_account.rs:261,318  now 363, 420
application-api.md:860 (the trap)   now 956
labels_screen.dart:193-201          now 200-208; the sheet's own create
  sentences are in label_sheet_actions.dart:142-148 (F129/F136)
editor -> labels edge               exists now (F136): the registry lets
  the editor reach labels/open_label_sheet.dart only, so the picker's
  sentences stay the editor's own, as the plan said
B075                                landed; Failure tags already shifted
```

Mobile tests constructing `Failure.labelNameInUse(name:)` sit in
`test/notes/list/notes_list_label_test.dart` and
`test/notes/labels/{label_sheet_actions,labels_screen}_test.dart`: the
new required field makes them analyzer errors (bindings.md's trap), so
they take `labelId` and nothing else.

## Baseline (b35575d, before the first edit)

```yaml
cargo fmt --check:        clean
cargo clippy -D warnings: clean
cargo test:               997 passed, 0 failed, 39 ignored
fvm flutter analyze:      No issues found
fvm flutter test:         1179 passed
grep "toLowerCase() ==" mobile/lib:  inline_label_picker.dart:33
grep named inline_label_picker.dart: 32, 41
```

The meta's status was not set to in-progress: the lead's brief forbids
writing the store through roady, and the harness refused a hand edit of
00-meta.yml.

## Execution

- **How the id reaches the application.** `Labels::answering_to` in
  the document crate (the id `find_by_name` finds, name trimmed) and
  `Account::label_answering_to` over it; the application asks it only
  after `create_label` answered `None` or `rename_label` `false`. No
  signature of either changed, so the ~120 call sites in tests stay.
  With nobody answering to the name, the refusal was for something
  else: `LabelNameEmpty` for a create, `NoSuchLabel` for a rename
  (the purge case the document's `false` also covers). Both arms are
  unreachable behind the application's own blank and resolve checks.
- **The token comes off after the label is on, not before.** The plan's
  "token stays on a refusal" cannot hold with the old order (token off,
  then AddLabel) without writing the token back as a second edit and an
  undo step. `_takeOff` removes the `#token` only if the body still
  spells it at the hashtag's start.
- **`OpenNoteEditor.addLabel` answers its refusal** (`Future<Failure?>`,
  through `_changed`, which now returns the failure it reconciled). It
  swallowed every refusal before, so a refused pick could not be said.
- **The new widget tests are in their own file**,
  `test/notes/editor/note_editor_hashtag_test.dart`, not in
  `note_editor_screen_test.dart` as the plan named: F140 landed on main
  (19db648) during this run with twelve hunks in that file's `_Note`
  fake, and a second fake of the picker's needs is small.
- A first cut of the tests seeded the fake note with the typed body;
  the `#` never opened the picker (no change reached the field), and a
  refused AddLabel's reconcile re-read a body without the token. The
  fake now holds what the test types, as the core would.

## Mutations, each seen red, then restored

```yaml
core, answering_to with a Dart-like to_lowercase fold:
  a_refused_create_names_the_label_the_document_crate_folds_it_onto
core, a rename refusal carrying the renamed id:
  a_rename_onto_a_name_another_label_holds_is_refused_naming_the_holder
picker, the lower-cased `named` restored:
  a name a label has in another case is still offered to create, first
editor, the in-use branch dropped:
  a create the core refuses as in use ends on the label that holds ...
editor, token off before creating:
  a create refused otherwise is said, and the token stays (+ no answer)
editor, `on Object` removed (CoreRefused only):
  a create the core does not answer is said, never dropped
editor, onPick as before (token off, AddLabel unobserved):
  a pick refused because the label is gone says so, and the token stays
editor, default sentence renders the failure:
  no sentence renders what a refusal carries
```

## At the end

Committed on b35575d as the brief asked. `git merge-tree` against main
(19db648, where F140 has landed) shows three files changed on both sides
(`editor.md`, `note_editor_screen.dart`, `open_note_editor.dart`) and
no conflict. The gates were not run on the merged tree.

## Review (fresh reviewer, 2026-09-23)

Branch `review/B076`: 311f4c8 rebased onto 314f82c (F140 and T056 in
between), no conflict. Everything below ran on the merged tree.

### Seams

```yaml
lock vs a # create (F140 acceptsEdits):
  found: the lock can land while CreateLabel is out (it is not counted
    in _inFlight, so a reconcile runs); the AddLabel after it wrote a
    label onto a trashed note, against "every send gate reads
    acceptsEdits" and "a trashed note is read and never written"
  fixed: _label reads acceptsEdits between the create's answer and
    AddLabel; nothing is sent, the token stays, the lock's sentence is
    the one said
lock vs a pick, or the lock landing after AddLabel was taken:
  _takeOff's write crosses the lock and F140's _putBackBody writes the
  field back (no Edit sent, region cleared); before the lock lands it
  is a keystroke in flight, which F140 already accepts. No change
_takeOff "only if the body still spells it":
  load-bearing, and untested before: another device's edit landing
  while a create is out moves the token; without the check the delete
  by offset took "milk" out of "eggs milk #gym". Now tested
composing (B070): _takeOff writes no region, which is right for the
  word it removes; where the check skips, no write, region kept
hashtag test fake vs the screen test's _Note after F140:
  the fake answered no trashedAt; it gains trashElsewhere and
  editElsewhere (a NoteChanged from a remote origin, as the screen
  test's _trashElsewhere), and a local _CreateHeld client holds the
  CreateLabel answer so a pass can land while it is out.
  fake_core_client.dart unchanged
```

### Gates (final tree)

```yaml
cargo fmt --check:            clean
cargo clippy -D warnings:     clean
cargo test:                   1000 passed, 0 failed, 39 ignored
codegen generate:             nothing moved (git status empty)
collision check:              prints nothing
fvm dart format .:            0 changed
fvm flutter analyze:          No issues found
fvm flutter test:             1216 passed (1214 before the review's two)
grep "toLowerCase() ==" mobile/lib:   nothing
grep named inline_label_picker.dart:  nothing
boundaries: name_order.rs, frontend/, test/support, notes/list,
  notes/labels: untouched by the diff
```

### Mutations, each seen red, then restored

```yaml
answering_to by a to_lowercase fold:        core strasse test red
rename refusal carrying the renamed id:     core rename test red
lowercase `named` restored in the picker:   "still offered to create" red
in-use branch dropped:                      "ends on the label that
                                            holds the name" red
token off before creating:                  "refused otherwise" and
                                            "does not answer" red
`on Object` removed:                        "does not answer" red
onPick as before (token off, unobserved):   "pick refused ... gone" red
default sentence renders the failure:       "no sentence renders" red
acceptsEdits guard removed (review):        "create answered after
                                            another device trashed" red
startsWith check removed from _takeOff
  (review):                                 "token another device
                                            moved" red: 'eggs  #gym'
```

### Re-derived

- `answering_to` is `find_by_name` on the trimmed name: the same fold,
  active before trashed, lowest id. It matches only named entries
  (Active, Trashed), which are chain ends, so an alias is never
  answered; its survivor is.
- The application asks for the holder only after `create_label` answers
  `None` / `rename_label` `false`; `labels_view` reads the record
  `create`'s `adopted_labels_record` just wrote. `LabelNameEmpty`
  (create) is unreachable behind the application's `trim` check;
  `NoSuchLabel` (rename) behind `no_such_label`'s resolve, which already
  refuses a purged id.
- Executor finding 2, probed with a throwaway document test:
  `Labels::rename` takes the raw id and does not resolve it. On a merged
  alias `l2 -> l1 "Work"`: renaming `l2` to `Errands` writes an Active
  entry over the alias, so `l2` becomes a label of its own and every
  note carrying `l2` leaves "Work"; renaming `l2` to `WORK` is refused
  as in use naming `l1`, its own survivor. Pre-existing in `rename`,
  outside this task (B076 only reads the holder's id); for the lead.

### Changes

`note_editor_screen.dart` (the guard, a doc line), `editor.md` (the
lock row, why the check stands), `note_editor_hashtag_test.dart` (two
tests, the fake's remote events, `_CreateHeld`). Squashed onto 314f82c
with the executor's message, the body naming both.
