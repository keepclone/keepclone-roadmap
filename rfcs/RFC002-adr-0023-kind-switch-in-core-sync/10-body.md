# Does the core's sync crate break the rule against switching on a record's kind in the sync layer?

# Background

Nothing a person sees depends on the answer. It is about two records
and whether the core's code matches them.

ADR-0023, "Features reach the wire through one record gateway", is
accepted and marked `built: full`. Its alternatives table rejects "a
switch on the kind inside the sync layer" with the reason "it is what
existed: the sync layer importing four feature repositories, and every
new kind adding a branch nobody owns". That reason describes the old
client (`frontend/`, now a frozen reference).

The core (ADR-0038) has one sync crate, `keepclone-sync`. D030's
preparer found that it matches on a record's kind in `fork.rs`,
`apply.rs`, `checked.rs`, `blobs.rs` and `store.rs`. `doc/architecture/
records.md` lines 74-76 say the kind "selects the feature that owns the
record, in both directions, through one gateway, rather than a branch
in the sync layer", and "Both are built".

D030 asks to drop a clause of ADR-0013 ("which the client expresses by
asking the domain rather than by naming notes in the sync layer")
because the core does not work that way. Whether that clause is stale
wording or a rule the core breaks is the same question as ADR-0023's,
so D030 waits for this answer. ADR-0013 holds preference claims and
ADR-0023 is a settled rule, so under `doc/adr/00-RULES.md` the change
is the maintainer's.

# Discussion

The criterion that decides it: what "the sync layer" names in the
core. In the old client it was a layer beside four feature
repositories, and a kind switch there meant the sync layer knowing
every feature. In the core, the sync crate is the only code that
reads records off the wire, and the "features" are modules of the same
core; a match on the kind is where a record is handed to its owner.
Read that way, the match is the gateway and the rule is kept (A). Read
literally, the rule is broken (B).

A is recommended because the rejection's reason no longer applies and
the code has been reviewed this way since F100 without a finding; B is
a refactor with no user-visible gain, outside v2.1's goal. C leaves a
record false, which the project's doc rule forbids.

Under A, the lead would have D030 drop the clause as its plan drafts
and would file one docs task for the ADR-0023 revision (a Revisions
entry naming the core's reading; `revised:` updated) and the
records.md sentence, both drafted for the maintainer's reading at the
accept. Under B, the lead files the refactor with `--milestone none`
and the maintainer places it.

# Reviews

No agent review was recorded on 2026-10-07: `roady rfc perspective`
needs `doc/perspectives/<name>.md` in the repository, and keepclone
has none (RFC001 hit the same). The agent row stays pending; the
question goes to the maintainer as the required reviewer.

### user (agent) 2026-10-08

1. Under A, B and C the person sees and does nothing different. A and
   C change only records. B changes how the sync crate hands a record
   to its owner, and its result on the wire and on screen is meant to
   stay the same. The app has nothing new to tell the person under any
   option.
2. Under A and C nothing can be lost or come back, because no code
   changes. Under B the refactor rewrites the code that applies and
   forks records (`apply.rs`, `fork.rs`). A mistake there could lose an
   edit or bring back a deleted note on a second device. The sync
   engine's tests and the `live_sync` checks would have to catch it.
   B is the only option with this risk, and it buys the person nothing.
3. Under A the sync state and the failure messages stay exactly as
   built today. The option changes no state the person sees and no
   message. Not relevant beyond that, because A touches only text in
   two records.
4. No option asks the person to learn or decide anything. No option
   does anything behind their back. The question is internal to the
   code and its records.
5. Not relevant: Google Keep has no equivalent of this choice. It is
   about how this project's records describe its own code, and Keep's
   behaviour is the same reference under A, B and C.
