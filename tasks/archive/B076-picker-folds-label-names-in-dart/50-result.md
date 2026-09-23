# Result — B076

## Commit

```text
fix(labels): end a # create on the label that already has the name

The editor's # picker hid Create by lower-casing names in Dart, a
second fold beside the document crate's. With "Straße" on file,
#strasse offered Create, the core refused it as in use, and nothing
caught the refusal: the tap did nothing and said nothing.

LabelNameInUse now carries the id of the label answering to the name,
found by the document crate's fold. The picker offers Create for any
token and compares no names; a create refused as in use puts the
holder on the note, as the old client's idForName did. The token
leaves the body only once the label is on, and only where it still
stands; every other refusal of a pick or a create, or no answer at
all, is said in one sentence. A note trashed elsewhere while a create
is out takes no label, as the lock takes no other write.

Closes B076
```

Final: `fcc6aa4` on `314f82c`, branch `review/B076`, the reviewed
squash of the executor's `311f4c8` (which was on `b35575d`). What the
review added is in `40-log.md`, under "Review".

## Summary

The core now names the label holding a refused name: `LabelNameInUse`
gains `label_id`, for both a create and a rename, and the id comes from
the document crate's fold, which is the only fold anywhere. The shell
compares no names now. The picker offers `Create "<typed>"` for every
token. A create refused as in use attaches that id, so `#work` over
"Work" and `#strasse` over "Straße" both end on the existing label.
Every tap on the picker goes through one handler: a pick or a create
either ends with the label on the note and the `#token` off the body,
or with one sentence and the token where it was typed.

## Changes

```yaml
core/crates/keepclone-document/src/account/labels.rs:
  Labels::answering_to: the id find_by_name finds for a trimmed name
core/crates/keepclone-core/src/account/labels.rs:
  Account::label_answering_to over it
core/crates/keepclone-core/src/application/labels.rs:
  name_refused: after create's None / rename's false, LabelNameInUse
  with the holder's id; nobody holding the name means LabelNameEmpty
  (create) or NoSuchLabel (rename), unreachable behind the blank and
  resolve checks already there
core/crates/keepclone-core/src/application/messages.rs:
  LabelNameInUse { name, label_id }
core/bindings/flutter/src/frb_generated.rs, mobile/packages/keepclone_core:
  regenerated, both halves
mobile/lib/notes/editor/widgets/inline_label_picker.dart:
  the lower-cased `named` check is gone; Create for any non-empty token
mobile/lib/notes/editor/note_editor_screen.dart:
  _create / _pick -> _label: AddLabel first, the token off only once it
  is taken (_takeOff, only if the body still spells it); an in-use
  create attaches the holder; sentences in labels.md's words; any
  create answer re-reads the picker's labels
mobile/lib/notes/editor/open_note_editor.dart:
  addLabel (and _changed) answer the refusal they reconcile
```

## Tests

```yaml
cargo fmt --check:             clean
cargo clippy -D warnings:      clean
cargo test:                    998 passed (baseline 997), 39 ignored;
                               1000 on 314f82c after the review
regenerate again:              nothing moved (the diff before and after
                               regenerating is identical)
collision check:               prints nothing
fvm dart format .:             0 changed
fvm flutter analyze:           No issues found
fvm flutter test:              1186 passed (baseline 1179);
                               1216 on 314f82c after the review
grep "toLowerCase() ==" mobile/lib:            nothing
grep named inline_label_picker.dart:           nothing
```

New or changed tests, each seen failing against the mutation in
`40-log.md`:

- core `a_refused_create_names_the_label_the_document_crate_folds_it_onto`
  (new), and `a_name_an_active_label_answers_to_...` plus
  `a_rename_onto_a_name_another_label_holds_is_refused_naming_the_holder`,
  which now check the holder's id
- `mobile/test/notes/editor/note_editor_hashtag_test.dart` (new, 7
  tests): Create offered first over "Work"; the Straße create ending on
  Straße's id with the token off and one CreateLabel; a SignedOut
  create said with the token kept and no AddLabel; no answer said; a
  NoSuchLabel pick said with the token kept; a pick taken; no sentence
  renders a Failure's fields. The review added two (9 in all): a create
  answered after another device trashed the note sends no AddLabel and
  keeps the token; a token another device moved while a create was out
  is left where it stands, and nothing else is deleted
- three label tests gained the new `labelId` field, a change the
  analyzer forced and nothing more

Nothing was checked by hand or on a device.

## Documentation

- `core/doc/architecture/application-api.md`: the Labels rows say what
  `LabelNameInUse` carries; a paragraph says why it names the holder;
  the fold trap now covers `label_answering_to` and the shell.
- `mobile/doc/architecture/editor.md`: a new section, "The `#` picker
  decides no name's sameness", with its outcomes, and a `not compared`
  entry under "Where the rules are not".
- `mobile/doc/architecture/labels.md`: the id is carried and never
  rendered.
- Left alone: the label sheet's and labels screen's sections. Neither
  acts on the id yet.

## Follow-up

- F129/F136's label sheet could attach the holder on an in-use create
  in the same way, with no core change. Today it says
  `"<typed>" already exists`.
- B084: the picker's search still lower-cases, so it does not fold
  accents or `ß`. That is a search, not a sameness rule.
