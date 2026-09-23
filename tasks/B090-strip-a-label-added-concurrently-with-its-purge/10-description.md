# Strip a label added concurrently with its purge

# Abstract

A purge strips the label's ids from the notes it sees, once. A key
added by a device that has not pulled the purge (`AddLabel`, or an
undo) survives the merge, and nothing strips it later. Whichever
device holds both the purge and the key takes the key off after its
pull, as the purge would have.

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
B082's result names the same hole ("no strip on import"). Keep never
puts a deleted label back on a note. `T039` does not cover it.

A merged alias is the same hole one step removed. The laptop aliases X
into S. The phone purges S before that write reaches it, so the phone's
strip never saw X. Once the alias write lands, X's chain ends at the
purge, so every note carrying X is covered by the same rule. B082's
executor saw X `Active` only before that write arrived. X stays live
only if a device writes X again after that, and then it is a label
somebody chose to keep.

The shape, settled here (open to veto in the plan): **re-strip after a
pull**, keyed on `Labels::purged_among`, through the session for an
open note, as `purge_label` does. It is not ADR-0018's rejected
cleanup-on-write hook. It normalises nothing on a user's write; it
finishes a deletion the user asked for. It writes only where a note
carries an id ending at a purge, so it settles in one round, as the
labels record's own repairs do. An add of an id this device already
knows is purged writes nothing: a label sheet drawn before the pull can
still send one, and no pull follows to catch it.

# Goal

No note keeps an id whose label, or alias chain, ends at a purge once
the devices have synced.

# Acceptance Criteria

- Two devices through `Command`: a purge on one, `AddLabel` of it on
  the other before it pulls; after both pass until quiet, neither
  stores an id of the label on the note. Red at c8a1578. The same with
  an undo of `RemoveLabel` on an open note.
- The same for an alias whose survivor was purged by a device that had
  not received the alias write.
- Once converged, a further pass on either device sends nothing.
- A label made on another device and not yet pulled here stays.
- `AddLabel` of an id this device knows is purged writes nothing.
- `document.md` says how a concurrent add is stripped; ADR-0018 says
  the strip reaches it; `cd core` gates in `CLAUDE.md` are clean.

# Evidence

`keepclone-core/src/account/labels.rs:115-160` (`purge_label`);
`keepclone-sync/src/account_records.rs:232-258` (`keep_labels`);
`keepclone-document/src/editor/text.rs:434` (`add_label`, any id);
`keepclone-core/src/account/notes.rs:528` (`set_note_label`, any id);
`document.md:287` (the tagged-key set); `ADR-0018` "Deleting a label";
B082 `50-result.md` Follow-up (both findings).
