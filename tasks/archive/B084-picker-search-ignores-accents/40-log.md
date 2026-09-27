# Log — B084

Branch `fix/B084-picker-search-ignores-accents`, cut from main at
44dc3fab (F144's `SyncNow` already in the generated halves).

## Baseline (P0, 44dc3fab)

```yaml
cargo test --no-fail-fast:   1445 passed, 0 failed, 53 ignored
fvm flutter test:            1666 passed
fvm flutter analyze:         clean (the only issue seen was the first
                             edit's own undefined Command.labelsMatching)
grep toLowerCase lib/notes:  4 hits (label_sheet.dart 68/71,
                             inline_label_picker.dart 69/72)
grep trashed picker:         1 hit (line 71)
grep fn name_contains:       nothing
```

## What the plan did not say

- **The sheet's close re-ask needed the body's focus.** The screen used
  to read every label regardless of focus, so the rows were there when
  the body took the focus back. Asking per token uses `_hashtag`, which
  is null while the sheet holds the focus, so the re-ask after the
  sheet closed asked nothing and the picker kept stale rows (the
  existing test "a label made in the sheet is offered by the # picker
  at once" went red). Fix inside the plan's files: `_bodyFocus` now
  calls `_bodyChanged` (redraw plus ask) instead of `_redraw`, so the
  body taking the focus back is a token change; `_reaskForTheToken`
  forgets the last token so that ask happens. Documented in editor.md's
  picker yaml.
- **The merged/purged core test lives in `tests/application.rs`**, not
  `application_account.rs`: the `a_merged_label` and `purged` fixtures
  are there.
- **No test depends on random ids for its verdict.** The merged test
  reads the survivor and alias back from the fixture, whichever id won;
  so the 20-run rule did not apply, and no filtered cargo run (not a
  toolbox row) was made.
- **Test fakes standing in for the core's fold**: the editor and list
  fakes answer `LabelsMatching` for unaccented names by lower-cased
  containment (the list's also reads ß as ss), and the tests that are
  about accents script the answer per query. `fake_core_client.dart`
  unchanged.

## Mutations (P4), each seen red, then reverted

```yaml
core:
  to_lowercase().contains in name_contains:  3 red (accents, ß, trash)
  drop the active filter:                    2 red (trash, empty query)
  return self.labels() on an empty query:    1 red (empty query)
  LabelsMatching routed as a device command: 2 red (session routing)
mobile set A (one run):
  filter again in Dart + trashed check:  "asked ... drawn as given",
                                         "whatever it carries", and the
                                         stale test (Zürich dropped)
  swallow Object in labelsMatching:      open_note_editor lock test
  draw answer labels in the sheet:       sheet "rows the core matched"
  clear the rows on a failed match:      sheet "match that fails"
mobile set B (one run):
  draw every answer on arrival:          stale-answer test
  re-ask with the create's token:        create re-ask test
  ask for "" on an empty field:          sheet "emptied field"
mobile C:
  ask on every body change:              "nothing is asked until a #"
                                         (and 58 other screen tests)
sheet close re-ask: seen red naturally (above)
```

## Done gate (70f34118)

```yaml
cargo fmt --check:                       clean
cargo clippy --all-targets -D warnings:  clean
cargo test --no-fail-fast:               1451 passed, 0 failed, 53 ignored
cargo build -p keepclone-flutter:        ok
regeneration, second run:                0 lines moved
collision check:                         prints nothing (4 known
                                         one-item names reported)
fvm dart format .:                       0 changed
fvm flutter analyze:                     no issues
fvm flutter test:                        1679 passed
grep toLowerCase lib/notes:              nothing
grep trashed picker:                     nothing
grep fn name_contains:                   one line (43)
```

## Emulator walk

Debug APK of 70f34118 for x86_64 (cargo ndk -t x86_64, then
`flutter build apk --debug --target-platform android-x64`), installed
with `install -r` over the golden-path account on emulator-5554
against the machine-wide stack, as the lead directed (not the plan's
release APK on a stack of its own). `adb shell input text` refuses
non-ASCII; ü, Ü and ß were typed through Gboard's long-press popup
(`input motionevent DOWN`, then MOVE/UP onto the accent). `#` needs
`KEYCODE_POUND` (the device shell reads it as a comment). Frames under
`screenshots/B084-70f34118/`. Restored afterwards: test note deleted
forever, the four labels trashed and deleted forever, the dcb097b APK
reinstalled with `install -r`, `reverse tcp:8080` in place, the list
shows the golden-path account synced.

Tip: 70f34118.

## Review round 1 (on 70f34118)

Fresh read-only reviewer, detached worktree at 70f34118.

### Gate, re-run

```yaml
cargo fmt --check:                       clean
cargo clippy --all-targets -D warnings:  clean
cargo test:                              1451 passed, 0 failed, 53 ignored
regeneration:                            0 lines moved
collision check:                         prints nothing (4 known reported)
fvm dart format .:                       0 changed
fvm flutter analyze:                     no issues
fvm flutter test:                        1679 passed
diff --stat doc/adr frontend api.rs:     empty
fake_core_client.dart, keepclone-document, labels_screen.dart: untouched
name_order.rs: only name_contains and doc lines added (table and
  compare_names unchanged; the existing order tests green)
no Timer, no debounce, no toLowerCase under lib/notes/
```

### Derivation

```yaml
name_contains:   fold_name on both sides; "" is in every name; a
                 whitespace-only query is kept and matches only names
                 holding it (the old client's nameContains: no trim,
                 "Trim typed input where it is read", and its filter
                 fields never trimmed); a query longer than the name is
                 simply false; ß both ways (Straße/strasse, Strasse/
                 straße), case by to_lowercase before the table
labels_matching: listed() (sorted by compare_names, merged aliases on
                 the survivor, purged ids no row) then !trashed then
                 name_contains: the order is Labels' by construction
dispatch:        one arm, same &mut self read shape as LabelsCarried;
                 session.rs routes it as an account command
doc comment:     a person's ask, <= 80 columns in Rust and in the
                 copied Dart (messages.dart:687-697)
picker:          _bodyChanged asks only when the token differs from
                 _askedFor; _askAbout drops an answer when ask != _asks,
                 so only the latest ask ever draws; rows are kept while
                 out; Create is drawn from hashtag.token, first
focus listener:  fires on every focus change of the body but asks only
                 when a token is under the caret and differs from the
                 last asked: leaving the body (token null) asks nothing,
                 coming back to the same token asks nothing; it asks
                 only after _reaskForTheToken forgot the token (create
                 answer, sheet close). No ask per plain focus toggle.
sheet:           _typed: empty field -> _matched null, draws all, asks
                 nothing; otherwise asks; _match applies only while the
                 field still holds that text (equality, so zur -> zuri
                 -> zur applies the zur answer correctly); ids reset on
                 a create; a failure keeps _matched and says
                 couldNotRead. Join by id against LabelsCarried rows
                 keeps each row's mark and place.
refusals:        picker: CoreRefused -> [] (no rows, Create kept),
                 other -> [] and _inTrouble (the lock, as labelsOnFile
                 did); sheet: any Object -> rows kept, couldNotRead
fakes:           the unscripted fakes answer by lower-cased containment
                 (the list one also ß -> ss), which is never kinder than
                 the core's fold; the accent cases are scripted per
                 query and the core's own tests prove the fold. No test
                 is green because a fake folds more than the core.
note_purged_elsewhere_test.dart:331  the Command_Labels arm is dead for
                 the editor now (no `#` is typed there); harmless, not
                 worth a change in this task
```

### Mutations (each reverted with git checkout)

| mutation | caught by |
| --- | --- |
| fold the name only (`fold_name(name).contains(query.to_lowercase())`) | core: a_search_ignores_case_accents_and_the_sharp_s, a_sharp_s_typed_finds_the_name_spelled_with_ss |
| fold the query only (`name.to_lowercase().contains(fold_name(query))`) | core: a_search_ignores_case_accents_and_the_sharp_s, a_label_in_the_label_trash_is_not_found |
| drop the `!trashed` filter | core: a_label_in_the_label_trash_is_not_found, an_empty_search_answers_every_active_label_in_the_lists_order |
| matches in another order (`.rev()`) | core: a_search_answers_in_the_lists_order_and_moves_nothing, an_empty_search_answers_... |
| draw every answer on arrival (`ask != _asks` dropped) | "an answer for a token typed past never replaces the rows ..." |
| clear the picker rows when an ask goes out | **nothing** |
| Create drawn after the rows | 4: "a token is asked ... under the create row", the stale-answer test, "a name a label has in another case ... first", "a hash under the caret offers to make the label first" |
| sheet applies an answer whatever the field now holds (`_stillTyped` = `mounted`) | **nothing** |
| sheet clears the rows while a match is out | "a match that fails keeps the rows drawn and says so" (indirectly) |
| `_bodyFocus.addListener(_redraw)` restored | "a label made in the sheet is offered by the # picker at once" |

### Defects

None in behaviour: every scenario derived above does what the plan,
editor.md and labels.md say.

Two claims the docs make have no test that can fail (both mutations
survived the whole suite):

1. `note_editor_screen.dart:367-372` (`_askAbout`): "while out: the
   rows last drawn stay" (V4; editor.md picker yaml). Scenario: rows
   for `#zu` drawn, `r` typed with the `zur` answer held; clearing the
   rows meanwhile passes every test. A two-line check in the
   stale-answer test (`_rows` after typing `zur`, before any answer,
   is `Create "zur"`, Zug, Zürich) pins it.
2. `label_sheet.dart:108` (`_stillTyped`): labels.md "an answer for
   text no longer in the field is dropped". Scenario: `zu` typed, its
   answer held, `zur` typed and answered, then `zu`'s answer lands;
   with the check removed the rows become `zu`'s under `zur`. No sheet
   test holds an answer, so nothing sees it. Needs a held-answer fake
   in label_sheet_test (the hashtag test's `_MatchingHeld` shape).

### Doc nits

- `core/doc/architecture/application-api.md:1724` is 89 characters
  (the reworded sentence was not reflowed).
- `labels.rs:11`: the module doc's reflow leaves a 39-column line
  mid-paragraph (`//! file decides only what it can decide`).
- The trap heading "A label name is folded by the document crate,
  never by `name_order`" is now qualified by its own last paragraph
  (name_order's fold answers a search). The body is true; the heading
  could say "sameness". Optional: the anchor is what cairn context
  links, so renaming it moves that link.
- `label_sheet.dart:101`: `couldNotRead` from a failed match stays
  after the next match succeeds (only `_send` clears the notice), so
  "Try again" is still shown after trying again worked. Small; fits
  here or as a follow-up.

### Verdict

**accept after fixes**, smallest first:

1. Reflow `application-api.md:1724` and `labels.rs` module doc.
2. Picker: assert the rows kept while the newer answer is out, in the
   stale-answer test.
3. Sheet: a held-answer test that an answer for text no longer in the
   field is not drawn.
4. (optional) Clear the sheet's `couldNotRead` when a later match
   answers.

### Findings to file

- None beyond B191 and B192.

## Round 2 (on 78a0a414)

Rebased onto b79caf1f with `git rebase b79caf1f`: **no conflicts**.
B152's changes to `open_note_editor.dart` and `note_editor_screen.dart`
did not touch the hunks this branch changes; both survive (the
per-token asks, `_bodyFocus.addListener(_bodyChanged)`,
`labelsMatching`, next to B152's refused-burst keeping). The generated
halves merged textually, and regenerating afterwards moved nothing, so
they already agreed with F144's command and this one.

To keep the one `Closes B084` footer on the last commit, the doc commit
was taken back with `git reset --soft HEAD~1` after the rebase and made
again after the round-2 fix commit.

Fixes:

1. `application-api.md` paragraph and the `labels.rs` module doc
   reflowed (no line over 80 among the branch's added lines).
2. Picker: new test "the rows drawn stay while the next token's answer
   is out, and its answer replaces them" (`zu` answered, `zur` typed
   and held: rows are Create "zur", Zug, Zürich; then Zürich only). A
   test of its own rather than an assertion in the stale-answer test,
   whose two answers are both held and so never drew `zu`'s rows.
3. Sheet: `label_sheet_test` gains a held-answer client
   (`_MatchingHeld`, the hashtag test's shape, through a new `over`
   parameter of `_open`) and "a match for text the field no longer
   holds is not drawn" (`zu`, `zur` typed; `zur` answered, then `zu`:
   rows stay Zürich, Zürichberg).
4. Sheet: a failed match's `couldNotRead` is taken back by the next
   match that answers (`_noticeIsFromAMatch`; a write's sentence is
   left alone, and a write clears the flag). Test "a match that answers
   after one failed takes the sentence away"; labels.md says so.

Red evidence (one run over the two test files, mutations reverted by
hand):

```yaml
clear the picker rows when an ask goes out:
  red: the rows drawn stay while the next token's answer is out ...
_stillTyped = mounted:
  red: a match for text the field no longer holds is not drawn
leave a failed match's notice after a match answers:
  red: a match that answers after one failed takes the sentence away
```

Gate (78a0a414, main-checkout target, every .rs touched):

```yaml
cargo fmt --check:                       clean
cargo clippy --all-targets -D warnings:  clean
cargo build -p keepclone-flutter:        ok
cargo test --no-fail-fast:               1461 passed, 0 failed, 54 ignored
regeneration:                            0 lines on both runs
collision check:                         prints nothing
fvm dart format .:                       0 changed
fvm flutter analyze:                     no issues
fvm flutter test:                        1736 passed
```

The emulator walk was not repeated: the round changes no Rust beyond a
doc comment, and in Dart only the sheet's notice.

Tip: 78a0a414.

## Review round 2 (on 78a0a414)

Same reviewer, worktree detached at 78a0a414, every .rs touched,
main-checkout target.

```yaml
cargo fmt --check:                       clean
cargo clippy --all-targets -D warnings:  clean
cargo test --no-fail-fast:               1461 passed, 0 failed, 54 ignored
regeneration:                            0 lines moved
collision check:                         prints nothing
fvm flutter analyze:                     no issues
fvm flutter test:                        1736 passed
lines over 80 added in core/doc, mobile/doc, labels.rs: none
```

Mutations repeated (one run, reverted with git checkout):

| mutation | caught by |
| --- | --- |
| clear the picker rows when an ask goes out | "the rows drawn stay while the next token's answer is out, and its answer replaces them" |
| sheet `_stillTyped` = `mounted` | "a match for text the field no longer holds is not drawn" |

Survives the rebase: the editor hunks of b79caf1f..78a0a414 are
line for line those of 44dc3fab..70f34118 (context aside), beside
B152's `_typedRefused` / `_bodyBurst` keeping. `labelsMatching` is an
account read outside the edit path: it never passes `_typedRefused`,
cannot be refused `ViewOutOfDate`/`NoteNotOpen`, and on a refusal
answers `[]` without touching the burst; only no answer calls
`_inTrouble`, as every read does. So a `#` token typed during a kept
burst asks without disturbing it.

`_noticeIsFromAMatch`: a write clears the flag when it starts, so a
write's sentence stays through later matches, and a failed match after
a write replaces it, as the latest word should. One interleaving slips:
text typed, then submitted before its match answers, and that match
fails while the write is out. The failure sets the flag again, the
write's answer puts its own sentence in (`label_sheet.dart:143-152`,
flag left true), and the next match that answers takes the write's
sentence away (e.g. `"work" already exists`). The window is one match
round trip, and needs a failing match. Nit, one line:
`_noticeIsFromAMatch = false` beside `_notice = answer.sentence`.

**accept.** The nit above may ride along or be left.


Accepted by the lead at 94c55019: the reviewer's one-line nit (a write's answer clears _noticeIsFromAMatch beside its sentence) folded into the round-2 commit; the label sheet tests green; nothing else changed since 78a0a414.
