# Execution Log

## 2026-08-11 — design, in review of `T015`

**Actor:** execution agent, with the user, over four rounds.
**Action:** settled where the bootstrap sequence belongs. No code was written
until it was settled.
**Reasoning:** the user opened `sync_engine.dart` during `T015`'s review and
asked what `_bootstrap()` was for, whether it ran on every flush, and why a
feature domain had to be represented in a private method in sync.

### What was corrected first

It does not run on every flush: `_bootstrapped` is an instance field and
`SyncEngine` is built once per session. It is *called* from `flush()` because
the flag is set only after it succeeds, which is what lets a device that
starts offline still get the prioritised fetch when the network returns. That
retry turned out to be the property every later proposal had to keep.

### Three proposals, two rejected

1. **A fixpoint** — collect every known address, fetch what is new, repeat
   until a round adds nothing. Agent-proposed. It removes the enumeration and
   the ordering from sync, gets device names for free, and costs a returning
   device one round trip instead of two.

   Rejected by the user: it discovers at runtime a dependency that is static
   and one level deep, hides in control flow the one fact a reader wants, and
   `while (true)` is a smell rather than a solution. Correct on all three.

2. **Two explicit phases, with the handler declaring which one it is in.**
   Agent-proposed as the fix for 1. Rejected: it still spreads a known fact
   across four files, and it grows the gateway with a startup concern.

3. **The sequence above sync; membership declared per domain.** The user's,
   and what was built. `AccountBootstrap` states the two steps in order; the
   handler answers `RecordFetch`; the gateway keeps only an address query it
   already had.

### The one thing the user proposed that was argued down

Putting the attribute on `RecordKind`, on the grounds that adding an enum
value is the moment a domain joins record-based sync and the compiler can
force the question there. The instinct is right and the location is not: the
enum is the wire's vocabulary and its values are serialised, whether a
domain's state is wanted early is that domain's property, and it would
reverse `T015`'s move of `keepsOnlyNewestVersion` off the same enum. The
handler is the same chokepoint one step later — an abstract member with no
default is a compile error too — and it is in the layer that has the answer.
The user accepted this.

`Module.bootstrap()` was raised twice and dropped on `NotesModule` owning two
kinds: a module-level answer cannot say "the label set yes, notes no".

### Implementation notes

- `knownAddress()` was made abstract in the same pass. It had a null default
  from `T015`; a handler declaring `afterEntryPoint` and inheriting that
  default would be silently left out of the fetch, which is precisely the
  hole this task exists to close.
- `RecordGateway.knownAddressOf` is gone, replaced by `addressesFor`. It had
  one caller, and that caller moved.
- The composition assert grew a third check: exactly one kind claims the
  entry point. Two would leave the order between the steps undefined; none
  would leave nothing to start from.
- Device names are now bootstrapped. They answer `afterEntryPoint` like the
  label set, which the old hard-coded pair omitted — an asymmetry of where
  the code happened to be written rather than a decision.

**Next planned step:** review.
