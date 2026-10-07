# Log: B111

Executed 2026-10-07 under the v2.1 lead, on branch
`fix/B111-caret-on-the-new-item-after-return` cut from main `37bf1931`.

## The plan's assumptions, checked against `37bf1931`

- **`Edited.caret` is the document's, passed through `edited()`
  untouched**: held (`editor.rs`, `edited()` maps `edit.caret` with
  `count` and nothing else).
- **`_answered` sets `_answeredCaret` by B103's rule, `_reconcileNow`
  draws `answered ?? caret`, the notOpen path drops `_anchorId`**: held.
- **`edited()` is shared by edit, undo and redo**: held (`rewind` calls
  it).
- **B084 has landed; no other message change is in flight here**: held
  for this branch.
- **Every `Reply.edited(` construction under `mobile/test/` gains the
  field**: broken, in the cheap direction. The generator makes a
  `Option<u32>` field an optional named parameter (`int? anchorId`), so
  the existing constructions compile unchanged. Only the golden-path
  decoder (`golden_path.dart`) and the fixture changed.
- **The full `Reply::Edited` literals in `core/.../tests/*.rs`**: all
  use `..`; none needed the field.
- **The gate line `git diff --stat 44dc3fab -- …`**: pinned to the
  preparation commit; run against this branch's base `37bf1931`
  instead.

## What happened

- The first core baseline ran while the first core edits were being
  written, so it compiled a mix (the golden path read the edited
  fixture against the old binary and failed). Thrown away; the core
  baseline was run again on a clean detached checkout of `37bf1931`
  after the commit: 1461 passed, 0 failed, 54 ignored. The mobile
  baseline ran before any Dart edit: 1736 passed.
- Red before green for the shell: the new widget tests were run with
  the regenerated bindings and the fake answering tokens, but the
  unchanged `open_note_editor.dart`. The three race tests failed on
  their focus check (`Expected: true, Actual: <false>`), the "landed
  before" test passed. After the shell change all 88 in the file passed.
- An edit that answers no caret also drops the note's previous answered
  marker. The plan says "the next answer's replacing it"; dropping it
  on every answer, caret or not, keeps the bound at one per note and is
  what the shell expects (it sets the token to null on such an answer).
- The ADR-0043 `built: full` flip and its `README.md` row (plan step 6)
  were left undone: the lead's brief says edit no ADR. Reported to the
  lead as a signal.
- `tool/measure` needed `KEEPCLONE_CORE_LIB` and
  `KEEPCLONE_SECOND_DEVICE` into the shared target and a release build
  of the examples there; with them, 5 of 5 passed.

Lead, 2026-10-07: the executor reported one signal: "ADR-0043 still says built: partial, and its built_note names the gap this branch closes. The plan says to set built: full and update its row in doc/adr/README.md." Not an RFC: doc/adr/00-RULES.md makes built: a build-state field orthogonal to the decision, and the plan the maintainer took on 2026-10-03 says to set it; the executor was sent back to do so before review. One reading the executor chose, seen by the lead: an edit that answers no caret drops the previous answered marker, one marker per note.

- The lead answered the ADR-0043 signal from `doc/adr/00-RULES.md`
  (`built:` is orthogonal to the decision; the maintainer's plan sets
  it). ADR-0043 now says `built: full` with no `built_note` (the schema
  asks for one only where a part is missing), its README row says
  "Accepted, built"; `cairn adr check`: no findings. The commit was
  amended; the tip is `121798e0`.
