# Plan — F128

## Analysis

```yaml
the alias rule today (application.rs):
  resolve_carried  every id in play -> its surviving id (resolve_label)
  names_of         a carried id counts only if it resolves to an Active
                   entry; two ids of one label count once
  views.rs carries the label filter: any carried id resolving to target
the read path:     Account::note(id) — the open session's, or the
                   stored one; a missing note is NoSuchNote/RecordDeleted
the label list:    application/labels.rs labels() — Active and Trashed,
                   sorted by compare_names; Merged/Purged dropped
routing:           session.rs out_of_phase — Phase::Open passes any
                   account command; application.rs dispatch sends a read
                   through the second match, whose `_` arm is
                   not_a_write -> Failure::Internal
shell:             label_sheet.dart declares `enum LabelCoverage {all,
                   some, none}`; label_sheet_test.dart imports it and
                   core_bindings.dart, so a generated LabelCoverage beside
                   it is an ambiguous import
docs that say "nothing answers it":
  mobile/doc/architecture/notes-list.md "The label sheet has nothing to
  seed it from"; mobile/doc/slices/list/list.md, "What is not here"
```

## Implementation Strategy

A read in `application/labels.rs`: for the set of named ids (deduped),
read each note through `Account::note`, skipping `NoSuchNote` and
`RecordDeleted`; any other error refuses the whole read through
`refusal()`. Per note, the set of *active surviving* label ids it
carries — the rule `names_of` applies, factored so the card strip and
this read call one function rather than two copies of it. Then walk the
active labels in `labels()`'s order and count, per label, the notes
whose set holds it: `All` / `Some` / `None` against the notes read.

Rejected: `label_ids` on `Card`, and a per-note read — see
`10-description.md`, "Decided here". Also rejected: returning only the
coverage map and leaving names to `Labels` (two snapshots, and the shell
drops trashed labels itself).

Rebase notes. `B068` adds `Failure::NoteNotInTrash { note_id }` beside
`NoteNotOpen`; `F125` adds `enum Delivery`, `CardAttachment.delivery`,
`CoreEvent::AttachmentsArrived { hashes }` and
`Status.notes_with_pictures_too_large`. None touches the lines this adds
(`Command`/`Reply` beside `Labels`, the new types after `Label`);
`application-api.md`'s vocabulary block is shared with `B068`'s notes
lines, so keep both. Never merge `frb_generated.rs` or
`lib/src/rust/**`: take either side and regenerate.

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/messages.rs:
  Command::LabelsCarried { note_ids }, Reply::LabelsCarried { labels },
  struct CarriedLabel { id, name, coverage }, enum LabelCoverage
  { All, Some, None } — each documented
core/crates/keepclone-core/src/application/labels.rs: the read
core/crates/keepclone-core/src/application.rs:
  the dispatch arm; the active-surviving-ids rule factored out of
  names_of so both callers share it
core/crates/keepclone-core/tests/application.rs: the core tests
core/crates/keepclone-core/tests/session.rs: account_commands() gains it
core/doc/architecture/application-api.md:
  the vocabulary's labels lines and "Labels, and the names ..."
core/bindings/flutter/src/frb_generated.rs,
mobile/packages/keepclone_core/lib/src/rust/**: regenerated only
mobile/lib/notes/list/widgets/label_sheet.dart:
  the hand-written enum goes; its doc names the core's answer
mobile/doc/architecture/notes-list.md, mobile/doc/slices/list/list.md:
  the "nothing answers it" passages say the core answers it and the
  wiring is F129's
```

## Task Checklist

- [ ] Baseline: the core gate and the mobile gate, before any edit
- [ ] The four types in `messages.rs`, with no handler: the tests below
      compile and fail (`Internal` from `not_a_write`) — seen red
- [ ] Factor the active-surviving-ids rule out of `names_of`; the
      existing card and label-view tests stay green
- [ ] The read and its dispatch arm; the tests go green one by one
- [ ] `session.rs`'s `account_commands()` lists it
- [ ] `application-api.md`: the vocabulary line and a paragraph saying
      the sheet's marks are the core's answer, and why a read over a set
      is not `T061`'s batch
- [ ] Regenerate; run the collision check; swap the shell's enum for
      the generated one; the two mobile docs
- [ ] Both gates; the grep lines below

## Load-bearing tests (name the claim; the mechanism is the executor's)

| claim | mutation that must turn it red |
| --- | --- |
| over two notes, a label both carry is `All`, one carries `Some`, neither `None`, listed in `Labels`' order | compare with `any` for `All`; or count over every note of the account |
| two notes carrying the two ids of a merged label read `All` under the survivor, and the losing id is in no entry | compare raw ids without resolving |
| a note carrying both ids of a merge, beside one carrying neither, reads `Some` | count ids rather than notes |
| a trashed label is not listed, and a note carrying only it counts toward nothing | drop the `Active` filter in the shared rule |
| a named note the device does not hold is left out: [carrier, missing] reads `All` | refuse on `NoSuchNote`, or count it as carrying nothing |
| with no account, it answers `NoAccount`; with one open, it reaches its handler | drop the dispatch arm (answers `Internal`) |
| the list's label strip still draws the same names | break the factored rule's dedupe (the existing card tests catch it) |

The merge fixture is `TwoDevices`, as in
`a_note_carrying_an_alias_of_the_label_is_in_its_view`.

## Boundaries

- No change to `Card`, `Note`, `Label` or any existing variant; no field
  renamed (the bindings trap).
- `AddLabel`/`RemoveLabel` do not change: resolving on removal is
  `B051`; a set-of-ids write is `T061`.
- The read is not added to `moves_the_account`; it writes nothing and
  raises no event.
- No shell UI and no `CoreClient` method: the batch bar, the wiring and
  the seam method are `F129`'s. The shell's only code edit is removing
  the hand-written enum so it compiles against the generated one.
- `api.rs` gains no line (a message costs none, `bindings.md`).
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
grep -rln "LabelsCarried" mobile/packages/keepclone_core/lib/src/rust
                                                          # >= 1 file
grep -n "^enum LabelCoverage" mobile/lib/notes/list/widgets/label_sheet.dart
                                                          # nothing
grep -rn "nothing the core\|nothing to seed it from" mobile/doc
                                                          # nothing
```

The generator runs `cargo expand`, so it inherits `CARGO_TARGET_DIR`
from the shell; a run without it builds a fresh target in the worktree.

## Open to veto

| # | default taken | the other way |
| --- | --- | --- |
| V1 | option C: a read over a set answering the tri-state | A: ids on `Card`; B: a per-note read |
| V2 | names: `LabelsCarried { note_ids }`, `CarriedLabel`, `LabelCoverage { All, Some, None }` — the shell's existing enum name and spellings | `LabelCoverage` for the command; variants `Every/Part/No` |
| V3 | the reply carries the names too, active labels only, in `Labels`' order | coverage only, names from `Labels` |
| V4 | a named note not on the device is skipped | refuse the read with `NoSuchNote` |
| V5 | an empty set answers every label `None` | refuse it |
| V6 | the shell's enum is swapped for the generated one here | name the core's differently; leave the shell alone (two names, one concept) |
| V7 | the `CoreClient` method is `F129`'s | add it here with its client test |
| V8 | no `depends_on` on `B068`/`F125`; the runs-alone slot orders them | add both as dependencies |

## Risks

- The regeneration moves more than the new types: the diff of
  `mobile/packages` names only the four additions and index shifts.
- A Dart `switch` over `Command` or `Reply` without a `_` arm breaks on
  the new variant: the analyzer names it; add the arm, nothing more.
- Factoring the rule out of `names_of` changes the strip: the existing
  card and label-view tests are the check.
