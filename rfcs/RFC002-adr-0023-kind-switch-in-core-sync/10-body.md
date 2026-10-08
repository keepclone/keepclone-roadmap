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

### engineering (agent) 2026-10-08

1. A changes three records and no code: an ADR-0023 revision, the
   `doc/architecture/records.md` sentence at lines 74-76, and the
   ADR-0013 clause through D030. No slice, wire field or schema
   changes. B changes the `sync` slice in five files and needs a new
   per-kind seam. The core has no notes, labels, settings or pictures
   crate: `core/doc/slices/README.md` lists crypto, document, storage,
   sync, application and three tools. The `document` crate depends on
   nothing, so it cannot hold a handler that sync calls back into.
   B's handlers would therefore live inside `keepclone-sync` itself,
   or need a new crate and a new edge. B changes no wire or schema.
   C changes only ADR-0013 and leaves ADR-0023 and records.md false.
   ADR-0023's `binds` names `apply.rs` and `records.rs`, so under C
   `cairn context` keeps handing a false rule to the next reader of
   those files.
2. Yes, for A. The rule stays in the core under every option, and no
   option touches a shell. A records that the kind is resolved inside
   `keepclone-sync`, and that what each kind means stays in the
   `document` crate's views (`core/doc/slices/sync/sync.md`, "nothing
   of what a record holds").
3. A holds everything in one slice and adds no dependency or file.
   Two points the A revision must get right. First, ADR-0023's own
   2026-09-16 revision already says its seam, "one handler per domain,
   in both directions, behind one gateway", is unchanged in the Rust
   core. A's premise that ADR-0023 "was decided for the old client's
   layering" contradicts that revision, so the new revision has to
   replace that claim, not only add a reading; the RFC background does
   not mention it. Second, A calls a `match` spread over five files
   "the gateway". In ADR-0023, "gateway" names one registry in one
   place, and its "Cost accepted" says more than one place is not the
   mitigation. To keep one name for one concept, the revision should
   say the core has no gateway and why it needs none, rather than
   give "gateway" a second meaning.
4. Under A no code changes, so no test can fail; only a wrong word in
   the revision can be wrong, and nothing on the host checks the
   meaning of a record. The format checks (`cairn` on the ADR schema)
   run on the host. Under B the sync engine's tests against
   `FakeServer` run on the host and would catch a broken apply or
   fork; they are the right net for that refactor.
5. Under A: the ADR-0023 revision, stating why a kind match inside the
   sync crate is not the rejected design (the crate is the only code
   that reads records, and it imports no feature module); `revised:`
   updated; the records.md sentence; the ADR-0013 clause. All say why,
   not how. Going back is two text reverts and costs nothing, and
   ADR-0023's "To change" already calls the code side mechanical.

### vision (agent) 2026-10-08

1. Yes. A changes only records. The server sees a record's wire `kind`
   beside its id today, because it compacts by it
   (`core/doc/architecture/sync.md`); the content and the `type` in the
   sealed header stay inside the ciphertext. Where the core branches on
   the kind changes neither, and no key leaves the device. B and C keep
   the same property, because none of the three options touches the
   wire, the envelope or the keys.
2. No option departs from Google Keep. The question is where the core's
   code decides which part handles a record, which a person never
   sees. The RFC says so in its first line ("Nothing a person sees
   depends on the answer").
3. No. A, B and C change no export, import, wire format or server
   contract, so arriving with notes and leaving with them stay as hard
   or as easy as today. A record kind added later, for sharing between
   accounts for example, needs a branch in the sync crate under A and a
   new handler under B; either is a code change inside the open-source
   core and ties the person to nothing.
4. No. The server reads nothing new and links nothing new under any
   option, so a hosted operator and a self-hosted one stay in the same
   position.

The vision row's comment in `00-meta.yml` says the kind is read after a
record is opened. That is wrong for the wire `kind`, which the server
sees, as answer 1 now says. The verdict does not change, because no
option changes what the server sees.

### cost (agent) 2026-10-08

1. A costs one docs task: an ADR-0023 revision and the records.md
   sentence, plus D030's one clause; a few agent hours and one
   maintainer reading at the accept. B costs a refactor across five
   files of the sync crate with its tests, plus the design of a seam
   the core has no domain crates to hold, plus D030's rewording and a
   placement decision by the maintainer. It is the most expensive by
   far. C costs only D030's clause and is the cheapest to build.
2. A: the next reader must hold that ADR-0023's rule forbids a feature
   module branching on the kind, not the sync crate, and that a new
   kind adds a branch in up to five files of that one crate. B: the
   reader pays the indirection ADR-0023 already accepts, a lookup where
   a `match` was. C: the reader pays most, because `cairn context` on
   `apply.rs` or `records.rs` hands them ADR-0023, which says the code
   they are reading is a rejected design.
3. A: no code changes, so no person is lost and nothing leaks. The only
   failure is a revision worded so it reads as a rule moved to fit the
   code; it is unlikely if the revision says why, and reverting it is a
   text edit. B: a mistake in `apply.rs` or `fork.rs` could lose an edit
   or bring back a deleted note on a second device. The host tests make
   it unlikely, but a lost note on a device is not undone by reverting
   the commit. C: a later agent that trusts ADR-0023 may "fix" the code
   toward B inside some other task, or reject correct code in a review;
   likely over time, because the false record is handed out with every
   change to those files.
4. A takes the cheaper risk as well as the cheaper build. It is cheaper
   to build than B and carries none of B's data risk. C is cheaper to
   build than A but keeps a false record in circulation, which is the
   larger risk of the two.
5. One task waits: D030, a v2.1 docs task (ease 9, impact 2). A week of
   waiting keeps one false clause in ADR-0013 for that week and holds
   nothing else on the board; the cost of waiting is small.

### lead's note 2026-10-08

The engineering review is right that the Background leaves out
ADR-0023's revision of 2026-09-16, which says the seam (one handler
per domain, behind one gateway) is unchanged by the move into the Rust
core. Option A's premise that the ADR was written for the old client's
layering is therefore only half true: the ADR was re-affirmed for the
core. If A is chosen, its revision must replace that 2026-09-16 claim,
as the engineering answer says, not add to it. The vision comment in
00-meta.yml is corrected in the vision answers above: the server reads
the wire kind to compact by it; it stays blind to content.

### lead's note 2026-10-09

The maintainer's concern, in their words: the old rule was "to
prevent scope creep. the sync scope started to know details about
other domains (slices)", and in the core "the sync scope should not
know too much about the actual models in the domains". The lead read
the sites at main f9a6ec26: six "is this a note?" checks that split
records into two classes (note, singleton account record), three
places that open a note's document (index entry, picture addresses,
the copy), and, found by the engineering reviewer, a match by name of
the labels and devices records in account_records.rs. There are no
per-domain handlers to put behind a gateway.

Asked again, the engineering perspective holds its accept on A only
with a fold: the class questions as methods on RecordType in one
place, the note reads behind functions of the document crate, so sync
names no model; engine policy stays in sync. It rejected a trait the
kinds implement (option D, the lead's) because it would move engine
policy into the document crate, and B because the models already live
there. User, vision and cost accept A with the fold: user on the
condition that the sync engine's tests pass with no assertion changed;
cost finds the carrying cost lower than A alone and notes that a v2.1
placement needs the maintainer's explicit word, which they gave.

The maintainer left the shape to the reviewers and accepted A with the
fold. T115 is the work, with the ADR-0023 revision in the same commit.
D030 goes on under A's reading of ADR-0013.
