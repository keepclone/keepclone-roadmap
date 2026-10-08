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

Why it is an RFC. The maintainer accepted RFC001's answer with those
words in it. Dropping the reason field and the re-send is a change to
an accepted answer, so it is not the lead's to make. B209 is prepared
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
