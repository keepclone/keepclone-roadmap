# Strip a label added concurrently with its purge

# Abstract

A purge strips the label's ids from the notes it sees, once. A key
added by a device that has not pulled the purge (`AddLabel`, or an
undo) survives the merge, and nothing strips it later.

# Context

```text
A: PurgeLabel L   purge_label strips every "L/<tag>" A holds
B: AddLabel L     purge not pulled: new key "L/t2", pushed
merge             add-wins, "L/t2" never observed: it stays
next passes       keep_labels repairs the labels record only
read              resolve(L) is None: no chip, the id on the wire
```

Found preparing `B082`, which strips after an undo on the device that
already knows the purge; this is the purge arriving after the key.
Keep never puts a deleted label back on a note. `T039` does not cover it.

Open, the shape: re-strip on pull (a pass-side sweep of notes carrying
a purged id, written as a synced edit), or resolve on read and drop on
the note's next write. No message change expected.

# Goal

No note keeps a purged label's id once both devices have synced.

# Acceptance Criteria

- Two devices through `Command`: a purge on one, `AddLabel` of it on
  the other before it pulls; after both pass, neither stores the id.
  Red at 43350c6. The same with an undo of `RemoveLabel`.
- A label made on another device and not yet pulled here stays.
- `document.md` says how a concurrent add is stripped; `cd core` gates
  in `CLAUDE.md` are clean.

# Evidence

`keepclone-core/src/account/labels.rs:115-160` (`purge_label`);
`keepclone-sync/src/account_records.rs:232-258` (`keep_labels`);
`keepclone-document/src/editor/text.rs:434` (`add_label`, any id);
`document.md:287` (the tagged-key set); `ADR-0018` "Deleting a label".
