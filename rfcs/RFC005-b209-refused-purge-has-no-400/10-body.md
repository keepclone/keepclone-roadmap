# Does the note-is-back notice need a reason, when only one refusal brings a note back?

# Background

What the person sees. They tap Delete forever on a note, or the trash
empties it after its seven days. Another device had changed that note
in the meantime, so the server refuses the delete and the note comes
back on this device. RFC001 decided (option B, 2026-10-08) that this
device then shows a short notice with a link to the note, and that
B209 builds it.

What RFC001's answer says about the mechanism: "the event carries the
reason, the 409 gets a wording, and the 400 is re-queued by default."
The 409 is the server's answer when the record changed under the
delete. The 400 is its answer when the delete names no valid sequence
number (`applied_seq_invalid`).

What the code does, read by B209's preparer at f9a6ec26:

```yaml
store.rs delete_names:   the sequence a delete names is
                         applied.min(unapplied - 1).max(0)
                         never missing, never below 0
store.rs delete_here:    a note that owes a fork's refetch gets
                         unapplied_seq 1, so its delete names 0
SyncController (backend) answers 400 only when the value is missing,
                         not a number, or below 0
pass.rs record_delete_answered:
                         a 400 (any refusal but record_changed)
                         forgets the record as taken
```

So the case the answer had in mind (a note deleted while it still owes
a fork's refetch) is answered 409 like any other refused delete, and
the note is fetched back. No delete this client sends is answered 400.

Why the re-send is not built under any option. Example: the phone was
offline long enough that the laptop's checkpoint cut the note's
history past it (a fork). The phone resets the note and owes a fetch
of its rows. Before that fetch lands, the person deletes the note
forever. The delete names 0, the server answers 409, and the note
comes back. Sending the delete again after the fetch would purge
whatever the fetch brought, including a restore the laptop made that
the phone never showed. That is the loss B182 closed.

Why it is an RFC. The maintainer's own row on RFC001 reads "re-queue
by default, with a second wording as the fallback if that is not
safe", so dropping the re-send follows that fallback; the second
wording would be for the 400, which never comes, so there is nothing
for it to say. What departs from the accepted answer is "the event
carries the reason", and that is not the lead's to drop. B209 is prepared
for option A and held at backlog until this is answered.

# Discussion

The criterion that decides it: whether a field should exist for a
distinction the system cannot produce today.

Under A the event names the notes and nothing else. The one wording
is true in the fork case too: a fork only happens because another
device wrote past this one. A second cause, if one appears, adds a
reason field then, as a message change in the message slot.

Under B the field exists with one value. It costs little to build but
names a distinction that is not there, and the shell's switch has one
arm.

Under C the 400 is made to bring the note back as well. It needs the
reason stored across a stop (migration step 0011) for a path this
client never takes.

Under every option a temporary failure (the server unreachable, a
retry) says nothing, as RFC001 decided.

Not in this RFC: ADR-0013's wording. RFC001's answer already says
B209 "rewords ADR-0013's 2026-10-07 revision"; the words are drafted
in B209's plan (its H2) and the maintainer reads them at B209's
accept.

# Reviews

### engineering (agent) 2026-10-09

The RFC's code claims hold at `c26b89cd` (the files it names are as at
`f9a6ec26`): `store.rs:119-125` `delete_names`, `store.rs:372-374`
`delete_here` (`refetch_due` gives `unapplied_seq` 1, so the delete
names 0), `SyncController.kt:83-85` `appliedSeqOf`, and `pass.rs:521-538`
`record_delete_answered`. One precision: the formula quoted is
`delete_names`'s `Some` arm; its `None` arm is `applied` with no
`.max(0)`. It is still never below 0, because `applied_seq` only rises
from a server seq through `max(coalesce(applied_seq, 0), seq)`
(`store.rs:415`). The path always carries the parameter
(`wire.rs:102-103`). So no `DELETE` this core sends is answered 400.

1. A changes the core's sync slice (`engine.rs`, `fetch.rs`: a set of
   returned records), the core facade's message vocabulary (one
   `CoreEvent` variant), the generated bindings, the mobile notes list,
   and ADR-0013 (B209's H2). No wire or schema contract changes; B182's
   refusal mapping stays. B changes the same, plus a one-value enum in
   `messages.rs` and the bindings. C also changes `pass.rs`
   `record_delete_answered` (a 400 owes a fetch, not "taken"), adds
   migration step 0011 to store the reason across a stop, and a second
   wording in the shell. None of A, B, C breaks a trap or principle.
   Under A and B the re-send is not built; that matches the
   maintainer's own row on RFC001 ("with a second wording as the
   fallback if that is not safe"), which the RFC does not quote. The
   answer's `rationale` drops that clause, so the departure on the
   re-send is smaller than "two words" suggests: only "carries the
   reason" departs from what the maintainer said.
2. Yes for A. The core decides which notes came back, in `fetched`,
   where the stored `refetch_due` state is; the shell only shows the
   toast and opens the editor. B and C keep the decision in the core
   too.
3. A holds its complexity in the sync engine (one set beside
   `received_records`, filled where `fetched` already computes it) and
   one event variant; the shell adds one arm. No dependency, no large
   file. B adds a second name for one concept: a reason
   `ChangedElsewhere` that is always true of `DeletedNotesReturned`,
   so the event's name and its field say the same thing. C ripples into
   the store's schema, the refusal mapping, the fetch and the shell,
   for an answer the core never causes.
4. B209's C1-C9 in `application_delete_race.rs` and `deletes.rs`, run
   by `cargo test` on the host, and S1-S3 as widget tests with the
   fake core. C6 fails if a re-send is built (it asserts no second
   `DELETE` after the fork case's refetch). Under A no test covers a
   400, and none is needed: the mapping is B182's, unchanged.
5. The variant's doc says when it is raised and that nothing is
   stored; it should also say why it has no reason (one cause: the
   record changed on another device), so a later reader does not add
   one by symmetry with `Failure`. Going back from A, a reason is a
   message change: an enum, regenerated bindings, a shell arm, no data.
   Going back from C means a stored column a forward-only migration
   cannot take back.

### user (agent) 2026-10-09

1. Under A and B the person sees the same: after a refused Delete
   forever or a refused sweep, a toast "A deleted note was changed on
   another device, so it is back." with **Open** (B209's V7), or a
   count sentence for several. The fork case shows the same sentence,
   and it is true there: the fork exists because another device wrote
   past this one. B's reason field is never shown. Under C the person
   sees the same in every case this app reaches; the 400's second
   wording would never appear. RFC001's literal re-send, built under
   no option, would show the note back and then gone again after the
   fetch, with no word for the second step.
2. Under A, B and C nothing is lost: the refused note is fetched back
   with the other device's change, and no delete is sent over it. Each
   return is told by the toast, so none is unasked and unexplained.
   The re-send RFC001 asked for would lose a restore made on the
   laptop that the phone never showed; every option drops it. A 400,
   which this core never causes, stays as B182 left it under A and B:
   the note leaves this device and stays on the server. Reaching it
   needs a fault outside the app, so it does not bear on the choice.
3. Under A the toast says what happened (changed elsewhere, so it is
   back) and offers **Open**, which shows the note and where it sits.
   Nothing failed from the person's side, so there is no error to
   act on. If they still want it gone, they delete it again, and that
   is taken because the device now holds the newest change. The
   sentence does not say which device; the app cannot know that
   without reading another device's content, so it says no more.
4. None of A, B, C asks the person to learn or decide anything; there
   is one sentence for one cause. Keep shows no message in this race
   (RFC001's reasoning); the toast is RFC001's decision, not this
   RFC's. The silent re-send was the one thing that would act behind
   the person's back, and no option builds it.
5. Keep, by RFC001's reasoning and not observed: the service holds
   one copy, decides, and no phone says anything; its short message
   about a note is the bottom snackbar with one action, the form B209
   uses. A differs from Keep only by the toast the maintainer chose in
   RFC001, and within that choice A gives the person the one true
   sentence. A second wording for a case that never happens (C) would
   add nothing they could see.
