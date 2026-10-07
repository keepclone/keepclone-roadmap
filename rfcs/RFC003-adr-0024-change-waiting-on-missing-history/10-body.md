# What should the app do with a downloaded change whose history never arrives?

# Background

What the person sees. A note on their phone misses a change made
elsewhere, or a note never appears on a new phone at all. Delete
forever on it is refused and the note comes back every time. The sync
screen says everything is synced. Nothing explains it.

The mechanism, in one sentence. A change pulled from the server names
the history it builds on (ADR-0027); when that history never comes, the
row waits (ADR-0040 r7 calls it quarantined) and ADR-0024's outbound
freeze stops this device's edits to that note from leaving.

How it happens. B147's preparer traced the code at 80e25787: this app's
own client cannot produce it. Another client can, the server's purge
call can, and a server restored from an older backup can (B163). Two
existing core tests already build the state with the fake server.

Why it is an RFC. The remedy is a product call that touches ADR-0024's
written rule: whether the freeze on outbound work applies to a note
whose waiting row will never apply. B147 is prepared for B and held at
backlog until this is answered.

# Discussion

The criterion that decides it: what the freeze protects. ADR-0024 r3
froze outbound work so a checkpoint (a note's full copy) could not let
the server drop history a waiting delta still needs. A delta drops
nothing on the server, so sending deltas while the row waits costs the
server nothing and keeps the person's typing from being held on one
phone. That argues for B. A keeps the rule as written at the price of
edits that never leave; C keeps the silence.

Under every option the sync screen's "synced" is false while such a
row waits; B147 (under A or B) adds the sentence and the "report it"
offer.

If the maintainer chooses A, B147's plan drops its two narrowed reads
and the ADR-0024 revision; under C, B147 is cancelled and the trap in
the sync docs names the three producers.

# Reviews

No agent review was recorded on 2026-10-07: `roady rfc perspective`
needs `doc/perspectives/<name>.md` in the repository, and keepclone has
none (RFC001 and RFC002 hit the same). The agent row stays pending;
the question goes to the maintainer as the required reviewer.
