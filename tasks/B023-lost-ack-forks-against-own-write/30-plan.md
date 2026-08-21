# Plan

## Analysis

### The two halves of "this is my own write"

A device recognises its own writes coming back on the pull in exactly one
way today, and it needs the ack to do it:

```
_pushQueued(cursor)                      ack arrives
  forgetDelivered(acked rows)              -> the row leaves the outbox
  _rememberVersion(...)                    -> record_heads moves
  firstSeq == cursor + 1 ?
      yes -> saveCursor(lastSeq)           -> the writes are never pulled
      no  -> _ownSequences.addAll(...)     -> they are pulled and dropped
```

**Every branch of that starts with an ack.** When it is lost, `_pushQueued`
throws out of `_deliver` before any of it runs (`sync_engine.dart:573`), so:
the row stays queued, the cursor does not move, and `_ownSequences` stays
empty. The next pull hands the device its own version back with nothing to
recognise it by, and `_applyAll` treats it as a sibling's: `_apply` ->
`_rememberVersion` -> `trackHead`, and `record_heads` now names the very
version the queued row produced.

The gate then reads that row against that head (`_isFork`, `:841`):

```dart
final parent = snapshot.parentChangeId;   // v1 — what the edit was based on
if (parent == null) return false;         // not a root
if (ownChangeIds.contains(parent)) return false;  // v1 is not queued any more
final head = await _syncRepository.headOf(snapshot.recordId);
return head.clientChangeId != parent;     // head is v2 — its own write. true.
```

Neither of ADR-0027 §2's two exemptions applies: the row is not a root, and
its parent is not one of this device's own *queued* change ids — v1 was
acked and forgotten long ago. So it is a fork, and the notes domain does
what it is told: the pulled version stays the note, the queued row becomes a
`Conflicted copy:`.

### What the docs currently promise

`frontend/doc/architecture/outbox.md` (the "What this device owes the
server" section) states it plainly, and it is no longer true:

> Deleting *after* the ack rather than before is what makes that safe: a
> lost ack leaves the row queued, and the resend is deduplicated
> server-side on `client_change_id`.

The resend never happens. `B010` put the gate in front of it, and the row is
resolved as a fork before it can be sent. `U002` reasoned from the same
property when it decided the outbox deletes on ack; the server still holds
up its half (`SyncService.store` finds the replay and returns its sequence
unchanged), and nothing reaches it.

### Reproduction

Confirmed against the real engine, using the existing fakes — a sibling's
first version, a linear edit on top of it, and a push that stores and then
throws:

```text
PROBE head before: sibling-change-1
PROBE head after:  local-change-1 seq=2
PROBE rows left:   0
PROBE hold:        null
PROBE notes:       [1b4e28ba:typed here, f355dca6:Conflicted copy: typed here]
```

`sync_engine_test.dart`'s `a push whose ack was lost is replayed, not
duplicated` (`:345`) passes today because `queueLocalSnapshot` (`:296`)
inserts rows with **no parent**. A root cannot fork. That is the whole
reason this has never been seen in the suite.

## Implementation Strategy

**Recognise the echo by change id and retire the row the ack would have
retired.**

A `client_change_id` is minted on this device and is unique per account. If
one comes back from the server, this device pushed it and the server stored
it — that is not an inference, it is the same proof the ack carries,
arriving by a different route. So the answer is not to teach the gate a new
exemption but to remove the thing it is reasoning about: the row is
delivered, so it leaves the outbox, exactly as `forgetDelivered` would have
done.

```
for each arriving snapshot, before anything is applied:
    row = outbox row with this client_change_id
    if row != null:
        forgetDelivered([row.localId])            # the ack's job, done late
        _rememberVersion(...)                     # the head moves as it would
        discardSuperseded(recordId, upTo: row.localId)
        drop it from what gets applied            # an echo is not news
```

Three properties follow, and they are why this shape and not another:

- **It works for a chain of any depth.** A batch of `[v2, v3]` whose ack was
  lost leaves both rows queued and both versions on the server; both change
  ids come back and both rows retire. A rule written on the *head* alone
  cannot do this — only `v3` is the head, and `v2` would still name `v1` as
  its parent and still trip the gate.
- **It covers `records:fetch`, not only `pull`.** Bootstrap fetches records
  by id through the same `_applyAll`, and a device that pushed and then
  restarted can meet its own write there first.
- **It mirrors the ack path exactly**, so there is one description of what
  "delivered" does to a row rather than two that can drift.

**Placement: a step of its own, called from both read paths**, rather than a
branch inside `_applyAll`. `_pullAll` reports `SyncActivity.downloading`
when a page has anything left after the `_ownSequences` filter (`:212`), and
the comment there is the rule — *"This device's own writes coming back are
not news arriving, so an echo alone leaves the icon settled."* A lost-ack
echo is the same kind of non-news, so it has to be filtered before that
check, not after it.

```
_pullAll   -> filter _ownSequences -> retire delivered -> report activity
_fetchAndApply -> retire delivered -> report activity -> _applyAll
```

`_rememberDelivered` keeps reading `result.snapshots` unfiltered, so a
rejoin re-read still counts an echoed record as one the account holds.

### Shapes rejected on the way

- **A third exemption in `_isFork`** (a row whose own change id is the head
  cannot fork against itself). One line, and incomplete: `_holdFor` tests
  every row in the branch, so the two-deep chain above still forks. It also
  needs an ADR-0027 §2 revision, since that section names exactly two
  exemptions and this would be a third.
- **Marking rows in flight before the push.** Durable across a process death
  mid-push, but it adds a row state ADR-0028 §2 would have to name and a
  write before every push, and it arrives at the same answer this reaches
  with no new state.
- **Persisting `_ownSequences`.** It is keyed by sequence, which is exactly
  what a lost ack does not tell the device. The change id is what it has.

## Files to Modify

| file | why |
| --- | --- |
| `sync/data/sync_repository.dart` | a read that finds outbox rows by `clientChangeId` — the ids of one page, one query, not a full outbox scan per page |
| `sync/domain/sync_engine.dart` | the retire step, called from `_pullAll` before the activity report and from `_fetchAndApply`; it reuses `_rememberVersion` and mirrors `_pushQueued`'s post-ack bookkeeping |
| `test/sync/sync_engine_test.dart` | `queueLocalSnapshot` gains an optional `parentChangeId`; the new cases sit beside the existing lost-ack test, where the gap is |
| `test/sync/outbox_gate_test.dart` | the fake gains a "store, then fail" flag if the gate-side assertion lives here |
| `frontend/doc/architecture/outbox.md` | the paragraph quoted above is wrong; correct it and add the trap |
| `doc/architecture/sync-loop.md` | "Echo suppression, and convergence": a device recognises its own write two ways, and the second is for the ack it never heard |

No ADR changes. ADR-0027 §2's fork rule is untouched — this removes the row
before the rule is applied, rather than adding a case to it. ADR-0012's
contiguity claims are about the acked path and stay exactly true.

**The trap**, on `frontend/doc/architecture/outbox.md` beside the existing
one, binding `frontend/lib/sync/**`: *an ack you never heard still has to
retire the row.* The obvious reading of "the outbox deletes on ack" is that
a lost ack costs one extra push — and it did, until a gate was put in front
of the resend and the device started forking against itself instead. Name
the two things that have to stay true together.

## Task Checklist

1. **Promote the reproduction to a failing test** — a linear edit, a push
   that stores and then throws, and an assertion that no second note
   exists. Watch it fail before touching `lib/`.
2. **The repository read**: outbox rows by change id.
3. **The retire step** in `SyncEngine`, with `forgetDelivered`,
   `_rememberVersion` and `discardSuperseded` in the order `_pushQueued`
   does them.
4. **Wire it into `_pullAll`** before the activity report, and into
   `_fetchAndApply`.
5. **The rest of the tests**:
   - a chain of two whose ack was lost retires whole, one record, no copy
   - a push that failed *before* storing still leaves its row queued
     (`U002`'s guarantee, the case this must not break)
   - a genuine fork is still resolved to keep-both
   - a lost-ack echo leaves the sync icon settled — extend the existing
     activity assertion rather than writing a second one
   - a delivered row is retired when the version arrives by
     `records:fetch` rather than by pull
6. **Docs and the trap.**
7. **The gate below.**

## Boundaries

- **Do not touch `_isFork`, `_holdFor` or `OutboxHold`.** The fork rule is
  correct; it was being handed a row that should not have been there. A fix
  inside the gate is the shape this task rejected, and taking it silently
  would leave the chain case broken.
- **Do not delete a row before it is known delivered.** `U002`'s reason for
  deleting on ack stands: the only new way a row dies here is a change id
  coming back *from the server*, which is proof, not optimism.
- **Do not touch `_ownSequences` or the contiguity skip.** The acked path
  works; this adds the path for when there was no ack.
- **Do not apply an echoed version.** It is what the domain tables already
  hold, and applying it would clobber anything typed since the push — the
  reason `_ownSequences` drops rather than applies.
- **Do not change what `_rememberDelivered` reads.** The rejoin re-read
  counts every snapshot a page carried, echoes included; filtering them out
  would make a record the account still holds look deleted.
- **Do not touch `RecordGateway.resolveFork` or the conflict-copy path.**
  This task stops a copy being minted; it does not change how one is made.
- **No ADR edits.** If the work turns out to need one, stop and say so —
  that is a sign the fix moved into the fork rule after all.

## Definition of done

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze            # no issues
cd frontend && fvm flutter test               # green
```

By hand, against a running stack:

```sh
cd frontend && fvm flutter test test/integration/live_backend_sync_test.dart \
    --dart-define=KEEPCLONE_SERVER_URL=http://localhost:8080
```

Read-back check — the doc that is wrong today must no longer say it:

```sh
grep -n "the resend is deduplicated server-side" frontend/doc/architecture/outbox.md
```

It should return the corrected sentence, not the current one.

## Risks

| risk | what would show it | what to do |
| --- | --- | --- |
| Retiring a row on a change id that was never ours | an edit disappears | change ids are minted on this device and unique per account; a match is proof the server stored *our* row. Assert it in the test that a sibling's version never retires anything |
| The echo is retired but the head does not move, so the next edit forks | the same conflict copy, one flush later | `_rememberVersion` is part of the step, in the same order `_pushQueued` uses it |
| The activity indicator blinks on a pure echo | the existing `[SyncActivity.idle]` assertion fails | the retire step runs before the activity report in `_pullAll`; that ordering is the fix, not an accident |
| A rejoin re-read retires a row it should have left for the reconciler | a returning device loses an edit | a row whose change id came back **was** delivered, so the reconciler has nothing to rescue from it. `_leftToTheRejoinPass` reads `hasUndeliveredRows`, which becomes more accurate, not less |
| `B022` lands first and touches the same file | a merge conflict in `sync_engine.dart` | the two changes are in different methods — `_holdRejected`/`_pushQueued` there, the read paths here. Whichever lands second rebases |

## Written against

`298cb50`, with every anchor re-checked against `main` at `7d91616` — the
`F013` merge, which landed during this preparation and did not touch
`frontend/doc/architecture/outbox.md`, `SyncEngine`'s read paths or the
outbox repository. The reproduction was run on `298cb50`; the sentence to
correct is `outbox.md:63` on both.
