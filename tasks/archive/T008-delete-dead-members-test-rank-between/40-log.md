# Execution Log

## 2026-08-11 - agent - task updated before execution

The user pointed out that `DeviceNameRepository.watchNames` is not dead.
Checked: `DeviceNameService.watchNames` (device_name_service.dart:29) calls
it, and `devices_screen.dart:53` already reads the one-shot `names()` into
`setState`. So the uncalled member is the service method, and it is the
stream form of something a screen already uses - what T013's cubit and an
account UI listing devices would subscribe to.

Kept it, on the same grounds as trash/restore/watchTrash and the vault's
passphrase methods. Rewrote the description, prompt and plan; corrected the
abstract; raised `evidence_confidence` to 10 because the remaining findings
were verified against the code today; set `ai_confidence: 4`.

Scope after the update: delete `SyncRepository.deviceId` and its feeders,
add the `rankBetween` property test.

Next: delete the field and follow the compiler upwards.

## 2026-08-11 - agent - traced what feeds the dead field

`App.deviceId` exists only to reach `SyncRepository`, so it goes too.
`AuthService` takes the device id straight from main.dart for enrolment, so
`_loadOrCreateDeviceId` and the `device_id` key-value row stay.

Next: apply the deletion, then write the test.

## 2026-08-11 - agent - deletion applied

`SyncRepository.deviceId`, `App.deviceId`, main.dart's argument and the
five test call sites. `live_backend_sync_test.dart` keeps its own
`deviceId`: that one is what enrolment sends.

Next: the property test.

## 2026-08-11 - agent - property test written and checked

`test/core/rank_between_test.dart`. Generated rather than enumerated: the
tests build a list by repeated insertion and assert the invariants after
each one. That also keeps the corpus inside the documented precondition,
because a rank produced by `rankBetween` never ends in `a` - asserted in
the first test rather than assumed, since the whole generator rests on it.

Mutating `ceil()` to `floor()` in `rankBetween` fails five of the six
tests, so they bite. Source reverted with `git checkout`; the file is
clean.

The documented examples in the doc comment all hold, including
`rankBetween('a', 'aa')`, which reads as a precondition violation but is
the documented behaviour. Left as is - the function is total on those
inputs and the doc is what ADR-0015 points at.

## 2026-08-11 - agent - validated

`fvm flutter analyze` clean. `fvm flutter test`: 341 passed, 8 skipped
(integration, no backend running). No documentation change needed - see
`50-result.md`.

Status to review.

## 2026-08-11 - agent - the precondition, checked rather than trusted

The user asked why no rank may end in 'a', and whether the constraint is
really about 'z'. Brute-forced it: every string over {a,b,m,n,y,z} up to
length 3, all 33670 ordered pairs including the null bounds, asserting the
result sorts strictly between them.

51 pairs fail, and every one of them has a `nextRank` ending in 'a'. None
involves 'z' on either side - a trailing 'z' in `prevRank` is explicitly
handled by the loop that copies the run of z's. A `prevRank` ending in 'a'
never fails on its own.

Two kinds of failure. 42 are pairs with nothing between them at all: 'aa'
extends 'a', so a rank in between would have to extend 'a' and then
continue below 'a', the lowest character there is. The other 9 have an
answer the function misses - `rankBetween('n', 'naa')` returns 'naan' when
'na' fits - because walking off the end of `nextRank` is read as "no upper
bound".

So the doc comment's own example, `rankBetween('a', 'aa') // ==> 'aan'`,
is the broken case: 'aan' sorts after 'aa'. My first version of the test
pinned it as correct. Replaced it with `rankBetween('a', 'ab')`, which
returns the same 'aan' legally, rewrote the precondition paragraph to give
the reason, and added a test that characterises the empty gap instead of
enshrining it.

Analyze clean, 7 tests in the file pass. Task was already at review when
this came in; it goes back there.

Left open for the user: whether `rankBetween` should police its own
precondition rather than answering out of order. Recorded under Follow-up.

## 2026-08-11 - agent - the precondition is now enforced

The user asked for the `ArgumentError`, and for the examples to stop using
'a' as a `prevRank`.

Both bounds are checked, not only `nextRank`. A `prevRank` ending in 'a' is
harmless for that one call, but it means a rank nothing here produced was
stored, and it breaks on the next insertion that lands above it rather than
below. Refusing it catches the same corruption a drag earlier. Nothing has
stored a rank yet - the function still has no caller - so there is no data
this can newly reject.

Examples reworked to hold the invariant they document: `('a', 'b')` and
`('a', 'ab')` became `('m', 'n')` and `('n', 'nb')`, which return 'mn' and
'nan'. The second keeps what the old prefix example showed, an 'a' appearing
inside a generated rank rather than at its end.

Swept all 33670 pairs again, this time against the real function: 10234
refused, 23436 strictly between, zero out of order, and nothing refused
whose bounds were both legal. The guard covers exactly the broken set.

Three tests added for the refusal, including one that checks the error names
the parameter and the offending rank. Analyze clean, 9 tests in the file,
full suite green.

## 2026-08-11 - agent - the guard reads the alphabet instead of the letter

The user asked for the check to go through `startAlphabet` / `endAlphabet`
rather than a literal 'a'. It is the truer statement of the invariant: a
rank may not end in the alphabet's *lowest character*, whatever that is.

Naming `endAlphabet` also pointed at the half that was missing. A rank
written outside 'a' to 'z' does not fail either - code units compare fine,
so an upper-case rank sorts below every lower-case one and the list is
quietly wrong. `_requireAlphabet` refuses that too, and the messages name
the characters they derive from the constants.

Split into `_requireAlphabet` and `_requireRoomBeneath` behind
`_requireInsertableBound`, one check each. An empty rank is allowed and
documented: the algorithm already reads `''` as `null`, and the guard would
otherwise crash reaching for its last character.

Two tests added, 11 in the file. Sweep re-run against the new guard: same
10234 refused, 23436 strictly between, zero out of order. `dart format`
reflowed both files; `test/sync/sync_codec_test.dart` is also unformatted
but was left alone, being nothing to do with this task. Full suite 346
passed, 8 skipped.
