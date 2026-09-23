# Plan — B078

## Analysis (at 7b8e129)

```yaml
application/notes.rs:66-72   move_note -> done(account.move_note, note_id)
application/notes.rs:130-139 refused: NoSuchNote | RecordDeleted
                             -> Failure::NoSuchNote { note_id: <moved> }
account/notes.rs:523-535  rank_of(previous)?, rank_of(next)? before the
    moved note is touched; AccountError::NoSuchNote carries no id
mobile notes_list_screen.dart:288-303  any CoreRefused -> one sentence;
    the finally's resume redraws the core's order, the card slides back
```

## Implementation Strategy

**Carry the missing id in `NoSuchNote`; no variant, no message
change.** The shell reacts to a gone neighbour the way it already
does. The redraw shows the new neighbours, the person drops again, and
it never needs to know which neighbour it was. A shell that wants "your
note is gone" compares `note_id` with the note it moved.

**The id:** when `Account::move_note` answers
`NoSuchNote | RecordDeleted`, `Application::move_note` probes with
`Account::note` in this order: the moved note, `previous`, `next`
(skipping `None`). It names the first that does not read, and falls
back to the moved note's id. The probe runs on the refusal path only.
One command runs at a time and a pull runs only inside `SyncPass`
(B068's argument, on the API page), so nothing changes between the
refused write and the probe.

Rejected: `Failure::NoSuchNeighbour` (a message change for a
distinction the shell reacts to identically); an id on `AccountError`
(it widens a facade-wide error and edits B077's `Account::move_note`);
reading all three before every move (double reads on every drop).

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/notes.rs:  the probe; the doc
core/crates/keepclone-core/src/application/messages.rs:
  Command::MoveNote's doc says which id a refusal names (doc only)
core/crates/keepclone-core/tests/application.rs:  the tests below
core/doc/architecture/application-api.md:  MoveNote paragraph (:134)
```

## Task Checklist

- [ ] Baseline: the core gate is green before the first edit
- [ ] Write the tests below; see each one red against today's code
- [ ] `Application::move_note`: the probe, in the order above
- [ ] Doc: `Command::MoveNote`, `Application::move_note`, API page;
      then the done gate

## Load-bearing tests (seen red first; the mutation a reviewer repeats)

1. A gone previous (deleted forever: `RecordDeleted`) answers
   `NoSuchNote` with its id, and the manual view's order is unchanged.
   Mutation: name `note_id` again.
2. A gone next, likewise. Mutation: the probe skips `next`.
3. The moved note gone, neighbours present, names the moved note.
   Mutation: the probe leaves the moved note out and the fallback
   names `previous` (a probe that blames a neighbour). The fallback
   alone is unreachable here: the moved note is probed first.
4. The moved note and a neighbour both gone name the moved note.
   Mutation: probe the neighbours first.

## Boundaries

- Core only. No `Failure` variant, field or rename. `messages.rs`
  changes in doc comments alone, and nothing regenerates.
- `Account::move_note`, `rank_of`, `rank_between` and `rank.rs` are
  B077's. Do not touch them.
- `refused()`/`done()` keep their mapping for every other command;
  `mobile/` is untouched, so F119's drop keeps its one sentence.

## Open to veto

| Question | Default | Alternative |
| --- | --- | --- |
| Variant or id | id in `NoSuchNote` | `NoSuchNeighbour`: message change, runs alone after F131 |
| Where the id is found | a probe after the refusal, in `application/` | an id on `AccountError` (B077's seam) |
| Shell reaction | unchanged | "That note is no longer here." when `noteId` is the moved one, with a widget test and the Flutter gate |
| Both missing | the moved note wins | a neighbour wins |

## Definition of done

```sh
cd core && touch crates/keepclone-core/src/application/notes.rs \
  crates/keepclone-core/tests/application.rs && cargo fmt --check
cd core && CARGO_TARGET_DIR={keepclone}/agent2/core/target \
  cargo clippy --all-targets -- -D warnings       # clean
cd core && CARGO_TARGET_DIR={keepclone}/agent2/core/target \
  cargo test                                      # all green
git status --porcelain -- core/bindings mobile    # prints nothing
grep -rn "NoSuchNeighbour" core mobile/lib        # prints nothing
```

## Risks

- B077 edits `Account::move_note` and adds a non-`NoSuchNote` refusal
  there; the second to land rebases. No runs-alone slot applies.
