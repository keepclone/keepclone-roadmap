# Plan — B084

## Analysis (main 24d1efa7)

```yaml
the picker (mobile/editor):
  note_editor_screen.dart:340-358  _bodyChanged: the first `#` under the
    caret reads Labels once (_loadLabels -> _editor.labelsOnFile) into
    _labelsOnFile; _rereadLabels (486) drops and re-reads it after a
    create answer (373) and after the label sheet closes (472)
  open_note_editor.dart:1599  labelsOnFile: _core.labels(); CoreRefused
    -> []; no answer -> _inTrouble (the lock trap, editor.md:735)
  inline_label_picker.dart:68-74  _matches: drops trashed, then
    name.toLowerCase().contains(token) -- a filter and a trash rule in
    Dart; Create row first for any non-empty token (B076)
the sheet (mobile/labels):
  label_sheet.dart:65-73  _drawn: LabelsCarried's rows filtered by
    name.toLowerCase().contains(field)
  label_sheet_actions.dart:59  read() -> labelsCarried(noteIds);
    couldNotRead (157) is the sheet's re-read sentence
the core:
  application/name_order.rs:39  fold_name, pub(super): lower-case, then
    a table (ß -> ss, Latin-1 + Latin Extended-A to base letters);
    compare_names over it orders Labels (labels.rs:293) and titles
    (views.rs:254). No containment helper.
  application/labels.rs:33 labels(), 283 listed(): one snapshot, sorted
  application.rs:207  dispatch; tests/session.rs:432 lists one of each
    account command for the no-account routing test
  document account/labels.rs:442  fold: the sameness fold, accents kept
the old client (frontend/, read-only):
  core/util/name_order.dart  nameContains = foldName(name)
    .contains(foldName(query)); foldName = removeDiacritics(
    lower-case + ß->ss); no trim; empty query matches everything
  diacritic 0.1.6's table is wider than fold_name's: it also strips
  combining marks U+0300-036F and maps Latin Extended-B, Latin Extended
  Additional (Vietnamese), ligatures (ﬁ) and fullwidth forms. Zürich,
  Straße, Ærø, Łódź fold alike in both; "Hà Nội" does not in the core.
Cargo.lock: no unicode-normalization (only unicode-ident, unicode-xid)
```

So today the shell filters a list the core handed out, and to fold
without a Dart fold the filter has to move to the core: a new read, one
message change.

## Implementation Strategy

**Core.** `name_order.rs` gains `pub(super) fn name_contains(name,
query) -> bool`: `fold_name(name).contains(&fold_name(query))`, no trim,
the old client's `nameContains`. A new read
`Command::LabelsMatching { query: String }` answers the existing
`Reply::Labels { labels }`: `listed(&snapshot)`, active only, kept where
`name_contains(name, query)` — so the order is `Labels`' and an empty
query answers every active label. It writes nothing and raises nothing.
Refusals as `Labels` has them.

**Picker.** The screen asks the core for the rows instead of filtering
them: whenever the token under the caret differs from the last one
asked, `labelsMatching(token)` (via `OpenNoteEditor`, same refusal and
no-answer handling as `labelsOnFile`, which it replaces). The rows
drawn are the answer for the token under the caret; while that answer
is out the previous rows stay (no flicker); an answer for a token no
longer under the caret is not drawn over a newer one. Still no read
until a `#` is under the caret. `_rereadLabels` re-asks for the current
token. `InlineLabelPicker` takes the rows as given: no `trashed` check,
no containment.

**Sheet.** `LabelSheetActions.matching(query)` returns the ids the core
answers; the sheet draws the `LabelsCarried` rows whose id is in the
latest answer for the field's text, in `LabelsCarried`'s order. An
empty field draws every row and asks nothing. A failed match read keeps
the rows last drawn and says `couldNotRead` in the notice line.

**Message slot.** One command added, zero lines in `api.rs`, a
regeneration: it lands alone (`bindings.md`, "a change here lands
alone"), after `F144` (in progress) and any other message change ahead
of it.

Rejected:

- A Dart fold (a `diacritic` port or package): the second fold `F129`
  rejected; `P001`.
- `fold_name` exposed as a sync binding function with the containment
  in Dart: the fold stays single, but which labels a view holds becomes
  a shell rule (`P001` r3), and it adds an `api.rs` function where a
  message costs none.
- A `search_key` on `Label`: the typed token still needs folding.
- `LabelsCarried` gaining a query for the sheet: two reads grow a query
  where one suffices; the id join is display.
- A debounce: `editor.md` "Where the rules are not" says nothing is
  debounced; a read is one snapshot, cheaper than the edit before it.
- Widening `fold_name` here: it moves the title and label order too, so
  it is its own task (filed; see V2).

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/name_order.rs:
  name_contains; module doc says the fold also answers a search
core/crates/keepclone-core/src/application/labels.rs:
  labels_matching; the module doc's "Nothing here folds a name" says a
  search matches through name_order's fold and never decides sameness
core/crates/keepclone-core/src/application/messages.rs:
  Command::LabelsMatching { query }, doc comment (copied into the Dart)
core/crates/keepclone-core/src/application.rs:  the dispatch arm
core/crates/keepclone-core/tests/application_account.rs:  the new tests
core/crates/keepclone-core/tests/session.rs:  LabelsMatching in the
  one-of-each account command list
core/bindings/flutter/src/frb_generated.rs,
mobile/packages/keepclone_core/lib/src/rust/**:  regenerated only
mobile/lib/core/core_notes.dart:  labelsMatching(query)
mobile/lib/notes/editor/open_note_editor.dart:  labelsMatching replaces
  labelsOnFile
mobile/lib/notes/editor/note_editor_screen.dart:  ask per token; the
  answer kept with the token it answered
mobile/lib/notes/editor/widgets/inline_label_picker.dart:  draws the
  rows given; the class doc names who chose them
mobile/lib/notes/labels/label_sheet_actions.dart:  matching(query)
mobile/lib/notes/labels/widgets/label_sheet.dart:  _drawn from the
  answer's ids
mobile/test/...:  core_client_test (the command sent),
  note_editor_hashtag_test, label_sheet_test, label_sheet_actions_test;
  fakes that answered the picker's Command_Labels answer
  Command_LabelsMatching (note_editor_screen_test,
  no_secret_is_rendered_test, note_purged_elsewhere_test as needed)
docs:
  core/doc/architecture/application-api.md: the labels list (115-121)
    and the Labels yaml (1707+) gain LabelsMatching; the trap "A label
    name is folded by the document crate, never by name_order" says
    name_order's fold also answers a search, which draws and never
    decides sameness
  mobile/doc/architecture/editor.md: "The # picker decides no name's
    sameness" -- the rows are the core's answer per token;
    "Where the rules are not" gains which labels a typed text matches
  mobile/doc/architecture/labels.md: "The field filters what is drawn"
    -- the rows the core's match names; the "case ignored -- the old
    client's filter" claim goes (the old client folded accents)
```

## Task Checklist

- [ ] P0 Rebase onto whatever message change landed last (`F144`);
      baseline both gates and the test counts
- [ ] P1 Core: `name_contains`, `LabelsMatching`, tests red first;
      regenerate; the collision check prints nothing
- [ ] P2 Picker: the per-token read, the rows as answered; tests
- [ ] P3 Sheet: `matching`, `_drawn` from the answer; tests
- [ ] P4 Docs; the gate; every mutation below repeated and seen red;
      the emulator walk

## Load-bearing tests (each seen red first; the mutation to repeat)

| claim | mutation |
| --- | --- |
| core: "Zürich" answers `zurich`, `ZÜR`; "Straße" answers `strasse`; "Strasse" answers `straße` | `to_lowercase().contains` in `name_contains` |
| core: a trashed label is not answered; merged and purged ids are no row | drop the active filter |
| core: an empty query answers every active label, in `Labels`' order | filter before `listed` sorts, or return early |
| core: `LabelsMatching` on a device with no account says so | leave it out of the routing |
| picker: `#zur` sends `LabelsMatching("zur")` and draws exactly the answer, in its order, under `Create "zur"` | filter the answer again in Dart |
| picker: a trashed label the fake answers is drawn (the core, not the shell, hides it) | restore the `trashed` check |
| picker: an answer for a token no longer under the caret never replaces the rows of a later one | draw every answer on arrival |
| picker: no read until a `#` is under the caret | ask on every body change |
| picker: a create answer and the sheet's close re-ask for the current token | re-ask with the token the create was for |
| picker: a refused read draws no rows and keeps Create; no answer locks as today | swallow `Object` |
| sheet: `zurich` typed draws the rows whose ids the answer names, with their marks, in `LabelsCarried`' order | draw the answer's labels instead of the carried rows |
| sheet: an empty field draws every row and sends no `LabelsMatching` | ask for `""` |
| sheet: a failed match read keeps the last rows and says `couldNotRead` | clear the rows |

## Boundaries

- **No fold outside `name_order.rs`, and `fold_name`'s table and
  `compare_names` unchanged**: the title order and the label order must
  not move in this task (V2).
- **Sameness untouched**: the document crate's `fold`, `find_by_name`,
  `answering_to`, `LabelNameInUse` and B076's handler (`_label`,
  `_create`, `_pick`, `_takeOff`) are not edited.
- **The Create row does not wait for the read**: it is drawn from the
  token alone, first, for any non-empty token.
- `Command::Labels` and `Command::LabelsCarried` keep their shape and
  callers; the labels screen is not touched.
- No debounce, no timer, no second queue: the read goes through the
  session's client like every other command.
- `LabelSheetActions`' `read`, `apply` and `create` and their sentences
  unchanged; `test/support/fake_core_client.dart` unchanged.
- No checklist-row picker (`F134`), no placement (`B044`).
- `frontend/` read-only; `mobile/packages/keepclone_core/**` and
  `frb_generated.rs` only by the generator; `api.rs` not edited.

## Definition of done

```sh
cd core && cargo fmt --check                          # clean
cd core && cargo clippy --all-targets -- -D warnings  # clean
cd core && cargo test                                 # green, count > P0's
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  && git -C ../../.. status --porcelain core/bindings/flutter \
       mobile/packages | grep -v '^??' | wc -l        # 0 on a second run
# the collision check from doc/toolbox.md prints nothing
cd mobile && fvm dart format .                        # no changes
cd mobile && fvm flutter analyze                      # no issues
cd mobile && fvm flutter test                         # green, count > P0's
grep -rn "toLowerCase" mobile/lib/notes/              # nothing
grep -n "trashed" mobile/lib/notes/editor/widgets/inline_label_picker.dart
                                                      # nothing
grep -n "fn name_contains" core/crates/keepclone-core/src/application/name_order.rs
                                                      # one line
```

**Emulator walk** (by hand, results in `50-result.md`). The core
changed, so the `.so` is rebuilt with the `cargo ndk` row (both targets
are in `rust-toolchain.toml`) and a release APK installed, per "The
shell on the emulator, against the packed release library". Enrol
against a stack of the branch's own ("A stack that is nobody else's",
e.g. `-p b084`), never the shared one.

1. Make labels "Zürich", "Straße", "Work"; trash a fourth, "Zurzach".
2. In a note type `#zur`: Create "zur", then Zürich; no Zurzach.
   `#strasse`: Straße. `#ZÜ`: Zürich. Screenshot each.
3. Pick Zürich from `#zurich`: the chip shows, the token leaves.
4. Select two notes, open the batch bar's label sheet, type `zurich`:
   the Zürich row with its mark. Screenshot.

## Open to veto

| # | default taken | the other way | why this one |
| --- | --- | --- | --- |
| V1 | The core answers the search: `Command::LabelsMatching { query }` → `Reply::Labels`, active only, `Labels`' order | `fold_name` as a sync binding fn, containment in Dart; or a Dart fold | P001 r3: what a view holds is the core's; a message costs no `api.rs` line |
| V2 | `name_order`'s `fold_name` as it stands (Zürich, Straße, Latin-1 and Extended-A); its gap to the old client's `diacritic` table filed as its own task | widen here: by table (combining marks, Latin Extended-B / Additional, ligatures, fullwidth), or with `unicode-normalization` (NFD, strip marks; covers every decomposable accent, Vietnamese included, in a few lines; costs a crate and its tables in both the `.so` and the wasm build, and still needs the table for ø, ł, æ, ß) | widening moves the title and label order too, which this task's boundary keeps still; the named cases already fold |
| V3 | `F129`'s sheet filter moves in this task, joined by id | a separate task; or `LabelsCarried` gains a query | the Goal's "no containment in Dart" covers both; one command serves both; the old client folded both |
| V4 | While a token's answer is out the previous rows stay; an older token's answer is never drawn over a newer | clear the rows until answered | no flicker per keystroke; a stale row is still a real label |
| V5 | No trim, empty query = every active label (the old client's `nameContains`) | trim the query | a `#` token holds no space; the sheet's field is what was typed |
| V6 | A failed match read in the sheet keeps the rows and says `couldNotRead`; in the picker a refusal draws no rows (as `labelsOnFile`) | silent in the sheet | never fail silently; the sheet already says a failed re-read |
| V7 | One task, in the message slot after `F144` | split core and mobile | the core half alone changes nothing a person sees |

## Seams and risks

- **Rows lag the keystroke.** `BridgeCoreClient` runs one command at a
  time, so the read waits behind the edit just sent (11–17 ms). V4 is
  what keeps that from flickering; the Create row never waits.
- **The message slot.** `F144` (in progress) adds a command; `T048` (in
  progress) may add a `Failure`. Whichever lands first, the other
  rebases and regenerates.
- **`F134`** will feed the picker from a checklist row: the per-token
  read belongs to the screen, not the body field, so a row can drive it
  too. **`B044`** moves the picker's placement in the same widget.
- **`B139`** (the sheet over the editor's lock) edits `label_sheet.dart`.
- A label renamed on another device while a `#` is open shows on the
  next keystroke's answer, not at once; as today, the picker does not
  follow `LabelsChanged`.
