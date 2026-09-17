# Give a device one peer id per account, not a fresh one per edit session

# Abstract

Every load that writes mints a new CRDT peer, so each record's version
vector grows by one entry per edit session and nothing ever reclaims it

# Context

Loro gives each `LoroDoc` instance a random peer id. Production never sets
one: `set_peer` on both document types
(`core/crates/keepclone-document/src/loro/map_record.rs`,
`core/crates/keepclone-document/src/loro/document.rs`) is documented as a
test affordance and has no production caller. A device therefore appears
as a different peer every time it loads a record and writes to it.

A probe on the real engine path measured exactly linear growth per record,
one version-vector entry per **edit session**, never reclaimed:

| N edit-sessions | VV entries | local bytes | after a `B037` cut | VV after cut |
| --- | --- | --- | --- | --- |
| 10 | 10 | 779 | 434 | 10 |
| 100 | 100 | 6 077 | 1 575 | 100 |
| 1000 | 1000 | 62 350 | 21 325 | 1000 |

About 62 B per peer locally, about 21 B per peer surviving a cut, and
about 29.5 B per peer inside a note's pushed checkpoint. A read-only load
mints nothing, and neither does a `set` writing the value a key already
holds.

**No existing mechanism reclaims a peer.** `B037`'s cut drops the ops and
carries the whole peer set through — N in, N out — and a note's horizon
compaction does the same (`doc/architecture/history.md`). The version
vector rides inside the sealed blob, so every dead peer is bytes on the
wire and bytes the server stores forever.

## The decision, already settled

Set a **stable peer id**. The maintainer's reasons, in order:

1. it is the only option that bounds the growth for notes as well as for
   account records;
2. it is the smallest fix;
3. it restores the semantics the word "peer" claims, which any future
   feature reasoning per device needs;
4. it makes a tie-break attributable to a device, so the UI can say that
   *this* device won instead of showing nothing. Only that far: with a
   device-local secret a device identifies itself and no other, and naming
   another device would mean publishing the peer-to-device link, which is
   the attribution the shape exists to withhold. A later task decides
   whether that trade is worth making.

**Shape: a required constructor parameter** on the document types, not a
setter. `set_peer` commits first and then sets, so anything written before
a setter call is stamped with the random id; a required parameter makes
that state unrepresentable. The test affordance then stops being special —
a test passes the id it wants, like every other caller.

**The value is per account, and derived from nothing.** A random `u64`,
minted once per account per device and kept only on that device, with the
top bit cleared so `PeerID::MAX` — the one value loro 1.16.0 refuses — is
unrepresentable.

Deriving it was considered and is **wrong**: the reader this is measured
against holds the account's keys and its data, so anything keyed on
`id_key` is computable by them, and the device id they would combine it
with is an entry key in the devices record, which maps it to the device's
*name*. A derivable peer would let them attribute every operation in every
note to a named device — strictly more than the cost accepted below. The
token is known to the server and the keyring is identical on every device,
so nothing that already exists qualifies. The peer id must not be derivable
from anything that travels.

## The cost accepted, and what it obliges

A stable peer id is a durable per-device pseudonym inside every operation,
forever. The server never sees it — it is inside the ciphertext
(`doc/adr/0001-server-never-reads-note-content.md`) — so a server breach
does not expose it. It matters only where an attacker holds both the data
and the account's keys, and there it reveals historic device count and
usage, including devices the user deleted and believes are gone.

Keeping the value device-local raises the cost of attribution; it does not
prevent it. What it removes is the trivial, computable link from a peer to
a named device. Evidence from outside the account — other devices the
attacker holds, a backup, the timing and content of what a peer writes,
knowing the person — attributes a peer anyway, and that class is already
inside the risk a user takes on by keeping and syncing notes digitally at
all. A cost raised, not a defence.

The maintainer weighed that against the storage cost and against the
maintenance cost of the alternative, and accepted it: key-or-device loss is
already inside the risk a user opts into by syncing, and once the exposure
is accepted on any record there is nothing left to buy by avoiding it on a
subset.

So the task owes **transparency, not silence**, and that is part of the
work rather than a follow-up.

## Not in this task: replay-built checkpoints

Re-issuing state as fresh operations, so a checkpoint's version vector is
size 1, was considered and **rejected**. It beats a stable id on privacy
and loses on maintenance: it is a second sync mechanism every future reader
has to learn, and the privacy win it buys has already been spent by
accepting the exposure elsewhere. It belongs beside the rest of the
causal-graph reasoning in
`doc/design-notes/2026-09-17-account-records-and-the-causal-graph.md`,
which as written weighs a different alternative — per-key registers with
no causal graph — and does not yet name this one. Do not re-propose it
here.

Also ruled out: **measuring how often each record is written**. Nothing is
released, there are no users, and the decision does not depend on the
number.

## Ideas this hands on, to be built elsewhere

- Surface removed devices in the devices list showing the **actual id**
  rather than a bare "a device was removed". The id is what carries the
  information, so showing it is what makes the transparency real. `B037`'s
  removal of the device *name* still does its job: it strips the semantic
  context ("mobile", "S23", "mom") and leaves an arbitrary identifier.
- Further, show which records or notes are relatable to that id, so a user
  could unlink them by deleting those notes.

# Goal

A device writes every record of an account under one peer id, minted per
account and passed in at construction — so a record's version vector grows
with the devices that touched it and not with the times they were opened —
and the docs say plainly what that pseudonym reveals and what deleting a
device cannot take back.

# Acceptance Criteria

- The document types take their peer id as a **required constructor
  parameter**; no production path can build one on a random peer, and
  `set_peer` as a separate mutator is gone.
- The id is **per account and derived from nothing that travels**, so two
  accounts on one device are not correlatable by it and nobody holding the
  account's keys can compute it; and it lies inside Loro's accepted
  peer-id range — confirmed against the version in use, not assumed.
- A device that loads, writes, closes and repeats adds **one**
  version-vector entry across all those sessions, for a note and for a map
  record alike; a test drives that through the real engine path rather
  than the primitive.
- `doc/security.md` states what a stable peer id reveals, that it survives
  deleting a device, and that the only complete escape is manual: export,
  delete the account, wipe the devices, re-import into a fresh account.
- A `trap:` block (`doc/architecture/traps/schema.yml`) on the page whose
  subject this is, so a later tidy-up neither re-randomises the peer as an
  apparent oversight nor "fixes" it into something derived, which would
  hand a holder of the account's keys the device names as well.
- The limit is named honestly where it is claimed: deleting a device can
  never remove its traces from notes, because a note's horizon compaction
  leaves the version vector intact. No UI may suggest otherwise.
- `core/doc/architecture/document.md` describes what a peer id now is,
  rather than a fresh random one fixed by a test affordance.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` are clean in `core`.

# Evidence

- `core/crates/keepclone-document/src/loro/map_record.rs` —
  `MapRecord::new` ("an empty record on a fresh random peer id"),
  `set_peer` ("fixes the peer id, so a test can run both orders of a
  tie"), and `cut`/`rebuild`, which carry the peer through.
- `core/crates/keepclone-document/src/loro/document.rs` —
  `LoroDocument::new` ("a new note created at `at`, on a fresh random peer
  id") and `set_peer`; `reopened_as_self` carries the peer over
  compaction.
- Production construction sites that would take the parameter:
  `core/crates/keepclone-sync/src/records.rs`,
  `core/crates/keepclone-sync/src/account_records.rs`,
  `core/crates/keepclone-core/src/account/labels.rs`,
  `core/crates/keepclone-core/src/account/notes.rs`,
  `core/playground/src/lib.rs`.
- The measurement table above, taken on the real engine path per record.
- `doc/architecture/history.md` — the cut and the horizon, neither of
  which drops a peer.
- `doc/design-notes/2026-09-17-account-records-and-the-causal-graph.md` —
  what the causal graph costs the account records, and the neighbourhood
  the rejected replay alternative belongs to.
- `doc/adr/0001-server-never-reads-note-content.md` — why the server never
  sees the peer id.
