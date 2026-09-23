# Log — B078

## Baseline (870cd9f, before the first edit)

`cargo fmt --check` clean, `cargo clippy --all-targets -- -D warnings`
clean, `cargo test` every binary `ok`. Run with
`CARGO_TARGET_DIR={keepclone}/keepclone/core/target`
(the main checkout's target), not agent2's as the plan's gate spells
it: the dispatching session reserved agent2's target for F128's
executor. Sources touched before every run, since the target is shared.

## The tests, and the mutation each was seen red under

All four in `keepclone-core/tests/application.rs`; each asserts the
manual view's ids before and after the refused move are equal.

```yaml
1 a_move_after_a_neighbour_deleted_for_good_names_that_neighbour:
    red against 870cd9f itself, which is the mutation "name note_id
    again"; repeated on the finished code by replacing
    `return done(written, &missing)` with `return done(written, note_id)`
    -> tests 1 and 2 red
2 a_move_before_a_neighbour_this_device_does_not_hold_names_that_neighbour:
    red against 870cd9f; mutation "the probe skips next":
    `self.first_missing(note_id, [previous, next])` ->
    `[previous, None]` -> test 2 red alone
3 a_move_of_a_note_deleted_for_good_names_the_moved_note:
    green against 870cd9f (it names the moved note already).
    Mutation: `std::iter::once(note_id).chain(..)` ->
    `std::iter::empty().chain(..)` and
    `missing.unwrap_or(note_id)` -> `missing.or(neighbours[0])
    .unwrap_or(note_id)` -> tests 3 and 4 red
4 a_move_with_the_note_and_a_neighbour_both_gone_names_the_moved_note:
    green against 870cd9f. Mutation "neighbours first":
    `std::iter::once(note_id).chain(neighbours..flatten())` ->
    `neighbours.into_iter().flatten().chain(std::iter::once(note_id))`
    -> test 4 red alone
```

## Plan corrected: test 3's mutation

The plan's mutation for test 3, "the fallback names `previous`", was
applied alone and left all four tests green. With the moved note
probed first, the fallback is reached only when all three notes read,
which a NoSuchNote/RecordDeleted refusal does not leave. The mutation
that pins test 3 is the probe that blames a neighbour: the moved note
left out of the probe and `previous` as the fallback. `30-plan.md`
says so now.

## Review: the probe names only a note that is not there

The review's one item: `first_missing` tested `is_err()`, so a read
failing for a storage or decode reason named that note missing. The
probe and `move_note`'s own check both go through `is_missing`
(`NoSuchNote | RecordDeleted`); any other read error names nothing,
and the fallback leaves the original refusal's id, the moved note's.

Not pinned: no fake in reach makes `Account::note` fail for another
reason. `TwoDevices::device()` opens the account over an in-memory
`Storage` it owns, so no test can corrupt a stored record there. The
remaining route is a corrupt record pulled from the fake server, which
the engine may hold back before `read_note` ever sees it. Either way,
pinning it would widen the test support past this task.

Rebased onto 5b6e62a (T065, T066: Dart tests only); the gate reran
green there.

## refused() stays one per file

The id is chosen in `Application::move_note` and handed to the
unchanged `done`/`refused`, so `application/notes.rs`'s `refused` and
`application/editor.rs`'s are not made to differ and nothing was
shared.

## Doc comments do not reach the bindings

`Failure::NoSuchNote` gained a doc comment and `Command::MoveNote` a
paragraph. No doc text from `messages.rs` appears under `mobile/lib`
or `core/bindings`, so nothing regenerates; `git status` on both is
empty.
