# Plan — B068

## Analysis

```yaml
core path today:
  application.rs:343   Command::DeleteForever -> Application::delete_forever
  application/notes.rs:76  done(account.delete_record(note_id))
  account.rs:253       Account::delete_record -> engine.delete_record
  engine.rs:580        one transaction; a missing record is Ok(()), any
                       other is tombstoned. No note register is read.
serial handling:
  bindings/flutter/src/actor.rs:220  one thread, one mailbox; each
                       Envelope::Dispatch is block_on(session.dispatch)
                       to its reply before the next is received
  application.rs:137   dispatch(&mut self); a pull runs only inside
                       Command::SyncPass (Account::sync_pass)
  -> a read and a write inside one synchronous command cannot be
     interleaved by a pull. The wasm worker drives the same &mut
     dispatch; with no .await between check and write, no executor can
     interleave either.
reading the stamp:
  Account::note(note_id)  the open session's note, or the stored one;
                          a missing note is AccountError::NoSuchNote
  views.rs Standing::of(&note).trashed_at  the one reader of TrashedAt
refusal mapping:  notes.rs refused(): NoSuchNote | RecordDeleted ->
                  Failure::NoSuchNote
existing test whose premise is the bug:
  tests/application.rs deleting_a_note_for_good_leaves_nothing_for_a_
  later_pass_to_pull — deletes an untrashed note and expects Done
mobile callers of DeleteForever:
  trash_screen.dart _deleteForever (one card) -> _actOn switch
  trash_screen.dart _emptyTrash -> actOnEach -> _sentenceForRefused
  open_note_editor.dart:1105 deleteForever -> _asked swallows every
  CoreRefused and the screen pops
  refusal_text.dart, sync_words.dart switch over Failure with `_` arms,
  so a new variant compiles without them
```

## Implementation Strategy

`Application::delete_forever` reads the note through `Account::note`,
refuses with `Failure::NoteNotInTrash { note_id }` when
`Standing::of(&note).trashed_at` is `None`, and otherwise calls
`Account::delete_record` as today. A read error goes through the
existing `refused()`, so a missing note answers `NoSuchNote`.
`write_and_follow` already raises no event on a refusal.

Rejected on the way:

- **The check inside `SyncEngine::delete_record`'s transaction.** It
  buys nothing the serial dispatch does not already give, and puts a
  note register into the record-generic engine (core/sync slice), which
  `Account::delete_record`'s other callers (attachments tests, live
  sync) do not want.
- **A check in `Account::delete_record`.** Same reason one layer up:
  `Account` is the facade's record API; the trash is a list rule, and
  the list rules live in `application/`.
- **Keeping `Done` for a note not on the device.** It hides a real
  answer, and `Trash`/`Restore` already say `NoSuchNote` there.

Shell: `_actOn` maps `Failure_NoteNotInTrash` to "Restored on another
device — not deleted"; `_emptyTrash` drops `NoteNotInTrash` refusals
before it decides whether to say anything. The view re-read after the
answer stays (it answers a card that has left without a round trip);
the comments that justify it by the core's missing check are rewritten
to state the refusal.

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/messages.rs:
  Failure::NoteNotInTrash { note_id }, beside NoteNotOpen, documented
core/crates/keepclone-core/src/application/notes.rs:
  delete_forever reads the stamp and refuses; its doc says so
core/crates/keepclone-core/tests/application.rs:
  the new tests; the existing delete test trashes first
core/doc/architecture/application-api.md:
  the notes block (DeleteForever -> Done, or NoteNotInTrash) and the
  Failure paragraph
core/bindings/flutter/src/frb_generated.rs, mobile/packages/
keepclone_core/lib/src/rust/**:  regenerated, never hand-edited
mobile/lib/notes/list/trash_screen.dart:  the two mappings, the comments
mobile/test/notes/list/trash_screen_test.dart:  the fake refuses a
  DeleteForever of an untrashed note as the core does; the new tests
mobile/doc/architecture/notes-list.md:  the "does not check" paragraph
  and the Empty trash row state the refusal
F126's 10-description.md (in the store): one Context line naming the
  refusal (task-update's edit; the lead commits the store)
```

## Task Checklist

- [ ] Baseline: the core gate and the mobile gate, before any edit
- [ ] Core test: restore a trashed note, `DeleteForever` it — `Refused`
      `NoteNotInTrash`, the note reads with its content. Run it red
      (it fails to compile until the variant exists; add the variant
      first, then see the assertion fail against today's
      `delete_forever`)
- [ ] The check in `Application::delete_forever`; the test goes green
- [ ] Core tests: never-trashed note refused, no view event; a note not
      on the device answers `NoSuchNote`; the existing delete test
      trashes first and still proves nothing is left to pull
- [ ] Document the variant on `Failure` and in application-api.md
- [ ] Regenerate the bindings; run the collision check
- [ ] Shell: the fake mirrors the core; the two mappings; their widget
      tests, each seen red; rewrite the trash screen's comments
- [ ] notes-list.md; F126's description line
- [ ] Both gates, and grep the diff for leftovers of "does not check"

## Load-bearing tests (name the claim; the mechanism is the executor's)

| claim | mutation that must turn it red |
| --- | --- |
| a restored note refuses `DeleteForever`, and survives | drop the stamp check in `delete_forever` |
| a never-trashed note refuses, and no view event is raised | same; and route the refusal through `Done` |
| a trashed note is still deleted and a later pass pulls nothing | invert the check (refuse trashed notes) |
| one card refused `NoteNotInTrash` says the one sentence | map `Failure_NoteNotInTrash` to the `_` arm |
| Empty trash with one such note deletes the rest, says nothing | stop filtering `NoteNotInTrash` from the outcome |

## Boundaries

- No other `Command`, `Reply` or `Failure` change; no field rename (the
  bindings trap: a renamed field is an analyzer error at every site).
- `SyncEngine::delete_record` and `Account::delete_record` do not
  change; no new storage transaction.
- `Restore`, `Trash`, `PurgeLabel` and the views do not change.
- Mobile: no behaviour change beyond mapping the new variant — keep the
  after-the-answer view re-read, the busy guard and `actOnEach`'s
  every-note-attempted rule; `open_note_editor.dart` is not touched.
- No command over a set of ids — that is T061.
- Generated files only by the generator; never commit, never push.

## Definition of done

```sh
export CARGO_TARGET_DIR={keepclone}/agent2/core/target
cd core && cargo fmt --check                              # clean
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # all green
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  2>&1 | grep 'randomly pick one' \
  | perl -ne 'my ($k) = /\(key="([^"]+)"/; my %n; $n{$1} = 1 while /"name":"([^"]+)"/g; print "$k\n" if keys %n > 1'
                                                          # prints nothing
cd mobile/packages/keepclone_core && fvm flutter analyze  # no issues
cd mobile && fvm dart format .                            # diff unchanged
cd mobile && fvm flutter analyze                          # no issues
cd mobile && fvm flutter test                             # all green
grep -rn "NoteNotInTrash" mobile/packages/keepclone_core/lib/src/rust \
  | wc -l                                                 # > 0
grep -rn "does not check that" mobile/lib mobile/doc core/doc  # nothing
```

The generator runs `cargo expand`, so it inherits `CARGO_TARGET_DIR`
from the shell; a run without it builds a fresh target in the worktree.

## Open to veto

| # | default taken | the other way |
| --- | --- | --- |
| V1 | the name `NoteNotInTrash { note_id }`, beside `NoteNotOpen` | `NotInTrash` (the working name); `NoteNotTrashed` |
| V2 | the check in `Application::delete_forever`, no shared transaction | inside `engine.delete_record`'s transaction |
| V3 | a note not on the device answers `NoSuchNote` (was `Done`) | keep `Done`, idempotent |
| V4 | the shell mapping is in scope here | a mobile follow-up (the shell still compiles: `_` arms) |
| V5 | the editor's Delete forever stays silent on the refusal (the note survives; `_asked` swallows every refusal and pops) | say the sentence there too |
| V6 | the trash screen keeps its after-the-answer view re-read | drop it now that the core refuses |
| V7 | a restore not yet pulled is ADR-0013 r4's copy-and-tell, not B068's | a server-side conditional purge (wire change) |

## Risks

- The regeneration moves more than the new variant (a generator drift):
  the diff of `mobile/packages` names only `NoteNotInTrash` additions.
- A shell test fake that keeps deleting untrashed notes hides a mapping
  that is never reached: the fake has to refuse as the core does.
