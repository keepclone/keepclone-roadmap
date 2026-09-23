# Plan — B076

## Analysis (main 870cd9f)

```yaml
inline_label_picker.dart:31-34  named: a toLowerCase fold decides Create
note_editor_screen.dart:208-213 _create then _attach, both unawaited
  (312-313): a CoreRefused from either reaches nobody
document labels.rs:157  Labels::create -> None for an active holder;
  find_by_name (339) knows the holder's id and drops it
application/labels.rs:52,78  LabelNameInUse { name }, create and rename;
  labels_screen.dart:193-201 has the shell's sentences (labels.md)
```

## Implementation Strategy

Core: `LabelNameInUse { name, label_id }`, the label answering to the
name as `find_by_name` finds it (create: the active holder; rename:
whichever holds it). The fold stays in `keepclone-document`; how the id
reaches the application is the executor's, provided it folds nothing.

Mobile: the picker offers Create for any non-empty token and compares no
name. One handler runs every picker tap: a Create refused as in use
attaches `labelId` (token off, as a pick); any other refusal or a
missing answer says one sentence and leaves the token; any create
answer drops the labels cache.

Rejected: shape A (a per-keystroke read racing the caret); a sentence
alone (`#work` over "Work" becomes a refused tap, a regression from
today and Keep); folded keys on `Labels` (Dart would still compare).

## Files to Modify

```yaml
core: both account/labels.rs, application/{labels,messages}.rs,
  tests/application_account.rs (261, 318 + new); the generated halves
docs: application-api.md's Labels table (and the trap's prose if the
  facade's answer changes shape); editor.md a picker section, and
  "Where the rules are not" gains a name's sameness; labels.md: the id
  is carried, never rendered
mobile: inline_label_picker.dart (no `named`), note_editor_screen.dart
  (the handler, the sentences), note_editor_screen_test.dart
```

## Task Checklist

- [ ] P0 Rebase onto F128 (and B075 if landed); baseline both gates
- [ ] P1 Core: the id on both refusals, tests red first; regenerate
- [ ] P2 Picker: drop `named`; editor: one handler for create and pick
- [ ] P3 Docs; the gate; every mutation below repeated and seen red

## Load-bearing tests (each seen red first; the mutation to repeat)

| claim | mutation |
| --- | --- |
| core: `CreateLabel("strasse")` over active "Straße" is `LabelNameInUse` with Straße's id | answer the minted id |
| core: a rename onto a held name carries the holder's id | carry the renamed id |
| "Work" listed, `#work` typed: `Create "work"` offered, first | restore the lowercase `named` |
| no `toLowerCase` fold decides the offer | the greps below |
| "Straße" listed, `#strasse`: Create sends `CreateLabel("strasse")`; in use → `AddLabel(Straße's id)`, token off, one `CreateLabel` | drop the in-use branch |
| refused otherwise (`SignedOut`): its sentence; body keeps `#strasse`; no `AddLabel` | token off before creating |
| no answer: the no-answer sentence, never silent | catch `CoreRefused` only |
| a pick refused `NoSuchLabel` says so; the token stays | leave `onPick` unhandled |
| no sentence renders a `Failure`'s fields (fake's `name` ≠ typed) | render `failure.name` |

## Boundaries

- No fold, trim or name comparison outside `keepclone-document`;
  `name_order.rs` untouched.
- `_matches`' substring filter unchanged (a search, not sameness; V3).
- `mobile/lib/notes/list/**`, `mobile/lib/notes/labels/**`: `F129`'s
  and `F136`'s; only analyzer-driven edits. No editor → labels edge
  (`F136` adds it): the sentences are the editor's, in labels.md's words.
- `test/support/fake_core_client.dart` unchanged; `frontend/` read-only;
  `mobile/packages/keepclone_core/**` only by the generator.

## Definition of done

```sh
cd core && cargo fmt --check                   # clean
cd core && cargo clippy --all-targets -- -D warnings   # clean
cd core && cargo test                          # all green
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
                                               # nothing further moves
cd mobile && fvm dart format .                 # no changes
cd mobile && fvm flutter analyze               # no issues
cd mobile && fvm flutter test                  # green, count > P0's
grep -rn "toLowerCase() ==" mobile/lib         # nothing, and the next
grep -n "named" mobile/lib/notes/editor/widgets/inline_label_picker.dart
```

## Open to veto

| # | default taken | the other way |
| --- | --- | --- |
| V1 | `LabelNameInUse` carries `label_id`; a refused Create attaches it | no message change: `"<typed>" already exists`, text kept (`#work` over "Work" then refuses); or the id as v4 polish |
| V2 | Create for any non-empty token, no comparison | hide it on exact `label.name == token` (identity; cannot contradict the core), as Keep hides it |
| V3 | `_matches` keeps its lower-cased substring search | a core search read |
| V4 | one task, runs alone after `F128` (and `B075`) | split: mobile now, the core half later |

## Seams and risks

- `F129`: shared wording `"<typed>" already exists` for its sheet's
  create row (its V3); once this lands the sheet can attach the holder
  with no core change. `F136`: drops `_labelsOnFile` on the sheet's
  close, this task after a create answer; keep both. `F116` edits the
  same screen; `B075` (ready) adds a `Failure`: the later regenerates.
- A rename refusal's id may be a trashed label: nothing attaches from
  it. A token the core trims to blank gets `LabelNameEmpty`'s sentence.
