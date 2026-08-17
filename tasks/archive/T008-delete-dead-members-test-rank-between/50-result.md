# Commit

Two commits: a deletion that changes nothing, and a primitive that now
refuses input it used to answer wrongly.

```text
refactor(frontend): drop the device id sync never read

SyncRepository kept a device id in a field no query read, threaded in
from main.dart through App - the last leftover from the log carrying one
before ADR-0012 removed it. The value itself stays: AuthService still
sends it at enrolment and the key_value row still holds it.
```

```text
fix(frontend): refuse a rank that leaves nowhere to insert

Nothing sorts strictly between a string and that string plus an 'a', so
rankBetween's documented precondition is not a style rule: handed such a
pair it returned a rank above its own upper bound, which would reorder
the list on every device it synced to. Both bounds are now checked.

Gives ADR-0015's ordering primitive the property test it never had,
ahead of the v4 UI that will call it, and corrects a doc example that
demonstrated the broken case.
```

# Summary

Two independent pieces.

`SyncRepository.deviceId` was stored and never read. Everything that existed
only to carry it there went with it: `App.deviceId` and the argument
main.dart passed. The device id itself is untouched - still loaded or minted
at startup, still handed to `AuthService` for enrolment, still in
`key_value`. Nothing about this half changes behaviour.

`rankBetween` now has a property test, and enforces the precondition that
test exposed. Neither bound may end in the alphabet's lowest character,
because nothing sorts strictly between a string and that same string plus an
`a`: a value in between would have to extend it and then continue below `a`.
Handed such a pair the function used to answer anyway, above its own upper
bound. It now throws `ArgumentError`.

The guard is written against `startAlphabet` and `endAlphabet` rather than
the literal `a`, which is the truer statement of the invariant and brought
the other half with it: a rank written outside the alphabet does not fail
either - code units compare fine, so an upper-case rank sorts below every
lower-case one - so that is refused too. An empty rank is allowed and
documented, because the algorithm already reads `''` as `null`.

Both bounds are checked, not only `nextRank`, which is the only one that can
strand an insertion. A `prevRank` ending in `a` is harmless for that one
call but means a rank nothing here produced was stored, and it breaks on the
next insertion that lands above it rather than below. Refusing it catches
the same corruption a drag earlier. No stored data can be newly rejected:
the function still has no caller, so no rank exists anywhere yet.

`DeviceNameRepository.watchNames`, which the task originally called dead,
was kept. `DeviceNameService.watchNames` calls it, and that service method
is the stream form of the `names()` `devices_screen.dart` already reads once
into `setState` - what T013's cubit and an account UI listing the account's
devices will subscribe to. `40-log.md` records the correction;
`10-description.md` carries the reasoning.

# Changes

| File | Change |
| --- | --- |
| `frontend/lib/sync/data/sync_repository.dart` | dropped the `deviceId` parameter and field |
| `frontend/lib/app.dart` | dropped `App.deviceId`; `SyncRepository(widget.database)` |
| `frontend/lib/main.dart` | dropped the `deviceId:` argument to `App` |
| `frontend/lib/core/util/rank_between.dart` | throws `ArgumentError` for a bound ending in the alphabet's lowest character or written outside the alphabet; the precondition now gives its reason; the examples no longer break it |
| `frontend/test/core/rank_between_test.dart` | new: the property test and the refusals |
| `frontend/test/app_test.dart` | dropped the `deviceId:` argument to `App` |
| `frontend/test/support/test_harness.dart` | `SyncRepository(database)` |
| `frontend/test/sync/sync_module_test.dart` | `SyncRepository(database)` |
| `frontend/test/sync/sync_engine_test.dart` | `SyncRepository(database)` |
| `frontend/test/integration/live_backend_sync_test.dart` | `SyncRepository(database)`; the device's own id stays, enrolment sends it |

# Tests

`fvm flutter analyze`: no issues.

`fvm flutter test`: 346 passed, 8 skipped - the integration tests, which
skip themselves with "no backend at http://localhost:8080".

Eleven new tests in `test/core/rank_between_test.dart`, all passing:

- a new rank sorts strictly between the two it was given (200 insertions at
  random positions, seeded; also asserts no generated rank ends in `a`,
  which is what keeps the corpus legal)
- inserting at one position over and over keeps the ranks apart (200
  insertions between the same two neighbours, all distinct and ordered)
- a missing previous rank means the front of the list
- a missing next rank means the end of the list
- the first rank of an empty list sits mid-alphabet
- the documented examples hold
- an upper bound ending in `a` is refused, not answered
- a lower bound ending in `a` is refused as well
- a rank written outside the alphabet is refused
- an empty rank means the same as no rank at all
- the refusal names the parameter and the rank

Checked that the property test bites: replacing `ceil()` with `floor()` in
`rankBetween` fails five of six. Source reverted immediately.

Checked that the guard covers exactly the broken set, by sweeping every
ordered pair over `{a,b,m,n,y,z}` up to length 3 including the `null`
bounds - 33670 pairs - against the real function: 10234 refused, 23436
strictly between, **zero out of order**, and nothing refused whose bounds
were both legal. Before the guard, 51 of those pairs answered out of order,
every one of them with a `nextRank` ending in `a`; none involved `z`.

# Documentation

`rank_between.dart`'s doc comment. It stated the precondition without its
reason and then broke it in its own examples: `rankBetween('a', 'aa') ==>
'aan'` is not a valid call, since `'aan'` sorts after `'aa'`. The comment
now gives the reason, says which bound it bites on and why both are checked,
names the constraint against the alphabet rather than the letter, and
documents the `ArgumentError`. The examples were reworked to hold the
invariant they document - `('a', 'b')` and `('a', 'aa')` became `('m', 'n')`
and `('n', 'nb')`, the second keeping what the prefix example showed: an `a`
inside a generated rank rather than at its end.

No ADR change. ADR-0015 points at this file as the implementation of
ordering and says nothing this contradicts; refusing input that has no
answer is the primitive keeping the promise the ADR makes for it.

Nothing else. `frontend/doc/architecture.md` describes the device id as
living in `key_value`, which is still where it lives, and says
`rank_between.dart` is in place ahead of the UI that will use it, which is
still true. ADR-0012 already states the log carries no device id; this only
removes the last field that outlived it.

# Follow-up

- `DeviceNameService.watchNames` stays uncalled until a screen subscribes to
  it. T013 is where the devices screen gets a cubit.
- `rankBetween` still has no caller. F026 (manual note ordering) is the task
  that gives it one.
- Nine of the 33670 swept pairs had an answer the function missed rather
  than no answer at all - `rankBetween('n', 'naa')` could return `'na'`.
  They are refused now, correctly: their `nextRank` ends in `a`, so they
  cannot arise from ranks this function produced. Only a rebalance that
  rewrites ranks could create one, which makes it F026's problem when it
  builds one.
