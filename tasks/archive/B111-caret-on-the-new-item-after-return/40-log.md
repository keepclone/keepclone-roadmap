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

Lead, review round 1: exit back, 3 findings (a 103-column comment in editor.rs; application-api.md vocabulary list misses anchor_id; no test for the V5 fallback on a missing or refused token), no RFC; the reviewer ran its own probes and mutations.

## Review round 1

- **Rebase.** Rebased onto main `484bc7cb` (D012, B148, B156, D013)
  with no conflicts. B156 changed `open_note_editor.dart` and
  `mobile/doc/architecture/editor.md`; both merged on their own. In
  `_reconcileNow`, B156's `_writeRefusal` check now stands after
  `_answeredNow` and `_resolvedCaret`. Main changed no Rust and no
  message, so the bindings were not regenerated.
- **Finding 1, the 103-column comment in `editor.rs`:** rewrapped, same
  words. `awk 'length > 80'` over the changed files now prints only
  `messages.rs` line 991. That line is also 98 columns on the base (line
  980), is not this task's, and is a doc comment on a message, so
  changing it means regenerating the bindings (D040). Left as it is.
- **Finding 2, the vocabulary list in `application-api.md`:** `Edit`
  now answers `Edited { changed, automatic, caret, anchor_id, can_undo,
  can_redo }`, as the session drawing has it. The other list of these
  fields is in `doc/design-notes/2026-09-20-working-over-the-bridge.md`,
  a dated note, so it was left alone.
- **Finding 3, no test for V5:** two widget tests, one for each case. A
  return answered at 11 with no remote edit, and the held anchor forced
  into `milk`. In one, the fake refuses the answered token
  (`refusesAnswered`); in the other, the answer carries no token
  (`holdsAnswered = false`). Both claim the new row has the focus with
  the caret at 0, and `milk` does not. Under the reviewer's mutation
  (`_answeredNow` returns null on `CoreRefused`), the refused case
  fails: `Expected: true, Actual: <false>`, 1 failed of 90. The
  no-token case cannot reach that line. The mutation was reverted.
- Gates on `dce8d540`: core fmt and clippy clean; `cargo test
  --no-fail-fast` 1466 passed, 0 failed, 54 ignored. Mobile format 0
  changed, analyze clean, `fvm flutter test` 1766 passed.

Lead, review round 2: exit accept, 0 findings, no RFC; the reviewer ran its own probes and mutations (counts core 1466/0/54, mobile 1766). Rebase onto main e0c09c62 (docs only) ordered before the accept; the executor re-runs both gates on the rebased tip.

- Rebased onto `e0c09c62` with no conflicts; the tip is `9b6f86b7`. Core:
  fmt and clippy clean; `cargo test --no-fail-fast` 1465 passed,
  1 failed, 54 ignored. The failure was the timing check
  `a_tick_costs_the_same_late_in_a_session` (late tick 2.77 times the
  first; the mobile suite was running at the same time), and it passed
  run again alone (2 passed). Mobile: format 0 changed, analyze clean,
  `fvm flutter test` 1766 passed. `cairn adr check`: no findings.
Lead: rebased tip 9b6f86b7 on main e0c09c62, no conflicts; gates re-run by the executor: core 1465 passed, 1 failed (a_tick_costs_the_same_late_in_a_session, a timing check under load with the mobile suite running at the same time; passed when re-run alone; T088 covers that class), mobile 1766 passed, adr check clean.
