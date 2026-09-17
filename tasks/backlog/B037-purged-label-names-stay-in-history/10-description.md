# Let deleting a label for good remove its name from the account's history

# Abstract

An account record keeps its whole CRDT history, so a purged or renamed
label's old name stays readable to the account forever.

# Context

F098 made every record a CRDT document. A note's checkpoint and local
history are cut at the ninety-day horizon; an account record's are not,
so it never forks. Found at the end of F098: purging a label writes a
`purged` marker, but the label's name stays in the labels record's
history, encrypted on the server and readable to anyone holding the
account's keys. `doc/security.md` states that residual now ("A deleted
label leaves a marker, and its name stays in the record's history").

"Delete for good" promises the name is gone. The same holds for an old
name after a rename, and for a device name.

## Open questions

- Cut the labels record's history at a purge, the way a note's is cut at
  the horizon, and what a device holding local edits behind that cut does:
  the adopt-and-republish path F098 built for a losing labels record is
  the likely answer.
- Whether a rename cuts too, or only a purge.
- Whether older checkpoints the server retains are deleted with the cut.

# Goal

After a label is deleted for good, no copy of its name remains in any
record the account stores, on the server or on a device.

# Acceptance Criteria

- A purged label's name is absent from every stored checkpoint and delta
  of the labels record, on the server and on each device, after the next
  sync.
- A device with unsynced label edits behind the cut keeps them.
- `doc/security.md` no longer lists the residual.

# Evidence

- F098's 50-result.md, Follow-up
- `doc/security.md`, "A deleted label leaves a marker"
