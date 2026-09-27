# Result — B084

## Commit

Four commits on `fix/B084-picker-search-ignores-accents` (base 44dc3fab,
tip 70f34118); the last carries the footer:

```text
43d42361 feat(labels): let the core answer which labels a typed text finds
ded9d75f fix(editor): let the # picker find labels whatever their accents
04db905c fix(labels): let the label sheet's field find labels whatever their accents
70f34118 doc(labels): say that a typed text finds labels by the core's fold

         Closes B084
```

## Summary

`#zurich` now lists "Zürich", and so does the label sheet's field. The
search moved into the core as one new read,
`Command::LabelsMatching { query }` → `Reply::Labels`: the active labels
whose name contains the query by `name_order`'s fold (`fold_name`,
unchanged), in the order `Labels` lists them, the query untrimmed, an
empty one answering every active label. No Dart code folds or contains
a label name any more; sameness (the document crate's fold, B076's
handler) is untouched.

Where to look hardest:

- **Token/answer ordering in the picker** (`note_editor_screen.dart`,
  `_bodyChanged`/`_askAbout`/`_reaskForTheToken`): an ask per token
  change, drawn only if no later ask went out (`ask != _asks`); rows
  stay while an answer is out; Create is drawn from the token alone.
  The body regaining focus now counts as a token change (the sheet's
  close re-ask depended on it; see the log).
- **The sheet joined by id** (`label_sheet.dart`): `LabelsCarried` rows
  filtered by the ids of the latest match for the text still in the
  field; empty field draws all and asks nothing.
- **A refusal in the picker vs the sheet**: the picker draws no rows
  (Create stays), no answer locks the editor as before; the sheet keeps
  its rows and says `couldNotRead`.
- **What changed in the fakes**: the editor/list/no-secret fakes answer
  `LabelsMatching` instead of (or beside) `Labels`; unaccented names by
  lower-cased containment, accented cases scripted per query.
  `fake_core_client.dart` unchanged.

## Changes

```yaml
core/crates/keepclone-core/src/application/name_order.rs:
  name_contains (fold_name on both, no trim); module doc: the fold also
  answers a search
core/crates/keepclone-core/src/application/labels.rs:
  labels_matching over listed(); module doc: no fold decides sameness
core/crates/keepclone-core/src/application/messages.rs:
  Command::LabelsMatching { query }, documented
core/crates/keepclone-core/src/application.rs:  dispatch arm
core/crates/keepclone-core/tests/application_account.rs:
  five search tests (accents/ß, ß typed, trash, empty query, order and
  no event)
core/crates/keepclone-core/tests/application.rs:
  merged label found once, purged not at all
core/crates/keepclone-core/tests/session.rs:  LabelsMatching in the
  no-account routing list
core/bindings/flutter/src/frb_generated.rs,
mobile/packages/keepclone_core/lib/src/rust/**:  regenerated only
mobile/lib/core/core_notes.dart:  labelsMatching(query)
mobile/lib/notes/editor/open_note_editor.dart:  labelsMatching replaces
  labelsOnFile, same refusal and lock handling
mobile/lib/notes/editor/note_editor_screen.dart:  per-token ask, rows
  kept per ask, re-ask on create, sheet close and focus return
mobile/lib/notes/editor/widgets/inline_label_picker.dart:  draws the
  rows given; no trashed check, no containment
mobile/lib/notes/labels/label_sheet_actions.dart:  matching(query) -> ids
mobile/lib/notes/labels/widgets/label_sheet.dart:  _drawn joined by id
mobile/test/...: core_client_test (+2), note_editor_hashtag_test (+6,
  fake answers LabelsMatching), label_sheet_actions_test (+2),
  label_sheet_test (+3), open_note_editor_test, note_editor_screen_test,
  notes_list_label_test, no_secret_is_rendered_test (fakes)
```

## Tests

```yaml
core:    1445 -> 1451 passed, 53 ignored; fmt, clippy clean
binding: cargo build -p keepclone-flutter ok; regeneration second run
         0 lines; collision check prints nothing
mobile:  1666 -> 1679 passed; format 0 changed; analyze no issues
greps:   toLowerCase under lib/notes: none; trashed in the picker: none;
         fn name_contains: one line
mutations: all 13 load-bearing claims seen red (40-log.md)
```

Emulator walk (debug x86_64 APK of 70f34118 on emulator-5554, frames in
`screenshots/B084-70f34118/`):

```yaml
1 labels made:  Zürich, Straße, Work; Zurzach trashed  02-labels-made
2 #zur:         Create "zur", Zürich; no Zurzach        03-hash-zur
  #strasse:     Straße                                  04-hash-strasse
  #ZÜ:          Create "ZÜ", Zürich                     05-hash-ZUE
  (#Z alone also listed only Zürich: Zurzach stays hidden)
3 #zurich, pick Zürich: the chip shows, the token left  06-hash-zurich,
                                                        07-picked-zurich
4 two notes, bar's label sheet, zurich: the Zürich row, dashed (Some)
                                                        08-sheet-zurich
end: test note and labels deleted forever; dcb097b APK reinstalled,
     reverse tcp:8080 in place, golden-path account synced
                                                        09-restored-dcb097b
```

Deviation from the plan's walk: a debug APK over the golden-path
account on the shared stack, as the lead directed, instead of a release
APK enrolled on a stack of the branch's own.

## Documentation

- `core/doc/architecture/application-api.md`: the command list and the
  Labels yaml gain `LabelsMatching`; the trap "A label name is folded by
  the document crate, never by name_order" says name_order's fold also
  answers a search, which draws and never decides sameness.
- `mobile/doc/architecture/editor.md`: the picker section says the rows
  are the core's answer per token (when asked, drawn, while out,
  refused); "Where the rules are not" gains which labels a typed token
  finds; the lock list names `labelsMatching`.
- `mobile/doc/architecture/labels.md`: the field section says the rows
  are the core's match joined by id; the "case ignored" claim is gone.
- No ADR (none needed by the plan).

## Findings

- None new beyond those already filed: B191 (fold_name's gap to the old
  client's diacritic table, e.g. "Hà Nội") and B192 (the picker does not
  follow `LabelsChanged`; a label renamed elsewhere shows on the next
  keystroke's answer).

## Follow-up

- Nothing else uncovered.
