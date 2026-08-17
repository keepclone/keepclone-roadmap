# Execution Log

## 2026-08-11 — raised in review, built the same session

**Actor:** execution agent, at the user's request.
**Action:** moved detection of a moved address from `SettingsRecordHandler`
into `RecordGateway`.
**Reasoning:** the user selected `SettingsRecordHandler.applyRecord` during
review and named the fault: it uses the kinds of other domains, which is
brittle. They asked whether `RecordFetch` could be reused for it. It can, and
not by analogy — `accountEntryPoint` is *defined* as the record every other
address lives inside, so guarding on it is the same fact rather than a second
one.

### Two things the change is not

- **Not a widening of the gateway.** ADR-0023 already assigns this reaction
  to it; what was split is that routing lived there and detection did not.
- **Not the fixpoint again.** The user rejected re-deriving a static fact at
  runtime in `T017`, and this is the other case: the rule is one statement in
  one place, and what is discovered at runtime is only whether an address
  actually changed — genuine runtime data that cannot be written down.

### Found while implementing

- `SettingsService` fell out of `SettingsRecordHandler` entirely. It was held
  for the comparison and nothing else; addressing uses `RecordIds`.
- `RecordHandler.gateway` had one remaining caller, `markDirty`, so the
  public getter went and the null check moved inside it. A handler's whole
  reach back into the gateway is now one method.
- The handler class was extracted into `record_handler.dart` by the user
  mid-change, which needed `setGateway` to be public. It now refuses a second
  registration with a different gateway, so the wider visibility cannot be
  used to re-point a registered handler. Its imports were normalised to the
  relative form the rest of `lib/` uses.

### Evidence it is a move

The five republish tests were not touched and pass. The suite went 324 → 325,
the one addition being the guard: a note record arriving cannot move an
address.

**Next planned step:** review.
