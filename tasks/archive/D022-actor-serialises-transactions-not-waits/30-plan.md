# Plan: record that the actor serialises storage transactions, not network waits

Two files change in the repository, both documentation:
`doc/adr/0038-one-rust-core-and-a-shell-per-platform.md` (the revision)
and `core/doc/architecture/sync.md` (the trap under ADR-0040). No code,
no other record. The wording below is drafted so the executor writes and
checks rather than designs; a wording change that keeps every claim is
the executor's, a change of claim is not.

# Defaults taken in preparation, open to veto

```yaml
application_api_waits_for_F151:
  taken:  its three arguments and the code comments stay; F151 re-argues
          them with the code that makes "one transaction" literal
  veto:   re-found them now on "no await inside a command", which is
          true today but words the unit as a step, not a transaction
purge_label_named_beside_the_two:
  taken:  the section names DeleteForever, PurgeLabel and MoveNote,
          since PurgeLabel argues "on DeleteForever's argument"
  veto:   name only the two the design note names
seven_alternatives:
  taken:  the six the maintainer ruled out, plus "bound the hold
          alone" (the design note's candidate D)
  veto:   the six only; D lives in the design note
no_new_edge:
  taken:  ADR-0016, ADR-0039, ADR-0040 linked in prose only; one-writer
          stands on the browser's handle even with ADR-0016 reversed
  veto:   depends_on ADR-0016#r5
built_note_names_the_unbuilt_part:
  taken:  built_note gains the parked pass and the read inside the
          writing transaction, with no task id
  veto:   leave built_note alone and let F150/F151 edit it
open_question_names_no_task:
  taken:  "Not settled here" states the mechanism fork without naming
          F150, since a record carries no board status
  veto:   name F150 as the task that answers it
r9_empirical:
  taken:  "every write a pass makes is one transaction" is an
          observation of the code, with the design note as evidence
  veto:   fold it into r8 as one logical claim
trap_binds:
  taken:  pass.rs (both entry points) and push.rs (the echo)
  veto:   add core/crates/keepclone-core/src/application.rs, where
          SyncPass is dispatched and F151's coalescing will sit
```

# Analysis

```yaml
the_hold:
  core/bindings/flutter/src/actor.rs:213-249 serve: recv, then
    runtime.block_on(session.dispatch(..)) per envelope
  core/crates/keepclone-sync/src/pass.rs:94,142: sync_pass and
    flush_on_exit are async fns over &mut self; the borrow spans every
    await, so a pass holds the core across each network wait
  every write a pass makes is already one transaction: a pull page and
    its cursor, an ack and its cursor (push.rs:164-198 record_ack), the
    seal, the gate, compaction
arguments_from_the_hold (the reading the revision forbids):
  application-api.md:163-171   MoveNote's probe after a refusal
  application-api.md:186-195   DeleteForever's stamp read
  application-api.md:224-232   PurgeLabel, "on DeleteForever's argument"
  application-api.md:1196-1216 the activity trap (ADR-0032)
  notes.rs:114-117, 157-162    the same two arguments as doc comments
  labels.rs:189-191            PurgeLabel's, as a doc comment
  rows.rs:122-123              KeepCopyContent's, as a line comment
  status.rs:197-202            the activity trap's, as a doc comment
  code today: delete_forever reads the note and tombstones it in two
    facade calls (notes.rs:163-174), i.e. two transactions; literal
    "one transaction" is F151's code change (its Context, "invariants
    re-founded on one transaction", and its third criterion)
ADR-0038_today:
  no sentence names the actor, the one writer, or what messages
  serialise; r2 and r5 say "messages" and "a Web Worker"; the phone's
  actor is described only in core/doc/architecture/bindings.md
the_one_pass_guard:
  nothing in the engine refuses a second record pass: &mut self on
  sync_pass and flush_on_exit is the only thing keeping one out, and it
  does so only because the pass holds the engine across its waits
P001: says nothing of serialisation or the actor; read, not changed
  (the design note's Outcome)
cairn_adr_check_and_arch_check_at_base:
  adr check: "no findings"; arch check: 10 notices, all
  "may_depend_on ... no import goes through any of its via" (unused)
```

# Implementation Strategy

**What changes with the record, and what waits.** The revision states
the target: every guarantee stands on one transaction, and a command
that reads before it writes reads in the transaction that writes. That
is not what the code does yet (`delete_forever` is two facade calls),
so the paragraphs in `application-api.md` and the code comments that
argue from the hold cannot be re-founded on one transaction by this
task without a code change. They stay, true of the code as it stands,
and F151 rewrites them with the code (its criteria already say so). The
ADR-0032 trap stays for the same reason and goes with events per step
(F151). The ADR-0042 request-timeout trap is B144's.

**The revision's shape.** One new body section, two new claims, seven
alternatives, a `Cost accepted` and a `To change` sentence, a
`Relations` sentence, `revised` and `built_note` extended, a Revisions
entry. No new edge: ADR-0016, ADR-0039 and ADR-0040 are linked in prose
only (see the defaults).

Rejected on the way:

```yaml
a new ADR instead of a revision:
  the rule is what ADR-0038's "one core reached by messages" means;
  a second record would split one decision (the design note's Outcome
  and the maintainer's decision 5 say revision)
re-founding application-api.md now on "no await in a command":
  true of the code today, but it words the rule as "one step" where the
  maintainer settled "one transaction", and F151 re-founds them with
  the code that makes the literal wording true
editing the code comments now:
  same reason; and the boundary is no code
touching the README index row for 0038:
  that table is hand-kept and already disagrees with
  `cairn adr list --table` on this row; a finding, not this task
```

## The ADR-0038 edits, exact

### Frontmatter

```yaml
revised: [2026-09-16, 2026-09-17, 2026-09-20, 2026-09-21, 2026-09-22, 2026-09-26]
```

`built_note`: replace only line 20
(`  search, the DOM shell, the re-plumbed Flutter shell, and the deletion`)
with the three lines below; line 21 (`  of the Dart underside.`) and every
other line stay byte for byte:

```text
  search, a pass that waits at the network without holding the core,
  a command's read before it writes inside the transaction that
  writes, the DOM shell, the re-plumbed Flutter shell, and the deletion
```

Two claims appended after r7:

```yaml
  - id: r8
    kind: logical
    claim: >-
      The core has one database writer on every platform and one owner
      of it, the phone's actor or the browser's worker, and what the
      owner serialises is storage transactions, not network waits. So
      every guarantee a command or a pass relies on stands on one
      transaction; none may be argued from "one command at a time, a
      pull only inside a pass", which holds only while a pass holds
      the core across its waits.
  - id: r9
    kind: empirical
    claim: >-
      Every write a pass makes is already one short transaction — a
      pull page and its cursor, an ack and its cursor, the seal, the
      gate, compaction — and its awaits sit between transactions, never
      inside one. The store is consistent at every network wait; what
      spans the waits is the borrow, not a unit of work.
    evidence: ../design-notes/2026-09-26-sync-off-the-command-path.md
```

Seven alternatives appended after `Svelte for the DOM shell`:

```yaml
  - name: Two connections, a command task and a sync task (the outbox as usually built)
    rejected_because: >-
      The browser's storage holds its file through one exclusive
      handle, so a second connection is refused there; the open note's
      kept copy would sit with the commands and the seal with sync, so
      a pass decodes the row again; the engine would have to be Send;
      and there would be two writers to reason about.
  - name: A sync thread with its own connection, on the phone
    rejected_because: >-
      The two connections' costs plus a thread, and keeping the seal on
      the kept copy sends it back to the owner's thread, which is a
      parked pass with its futures kept elsewhere.
  - name: Two database files, sync's tables in one of their own
    rejected_because: >-
      A note's document, its due date and its outbox row are one row
      set, and ADR-0016 writes an edit and its dirty mark in one
      transaction; across two files that is two commits with a window
      between them, which is the durability the split would lose.
  - name: A persistent command queue
    rejected_because: >-
      It makes a command waiting behind a network wait survive a kill,
      but the command still waits; the edit is durable in its own
      transaction already, and a second durable copy of intent is a
      second store to keep in step with the first.
  - name: Batching edits in the shell
    rejected_because: >-
      It hides the wait from the field and not from what is drawn from
      an answer — a checklist line's row, undo, a pin — and an unsent
      batch is shell memory that a killed process takes with it.
  - name: Handing sync to the operating system's background scheduler
    rejected_because: >-
      ADR-0021 stands: sync runs in the foreground. The wait leaves the
      command path, not the app.
  - name: Bounding the hold alone, with request timeouts and a transfer budget
    rejected_because: >-
      It bounds the wait and cannot remove it: a picture upload still
      holds every command for its own length. The bounds are kept
      beside the parked pass, which without them holds its one-pass
      guard for as long as a silent server likes.
```

### Body: a new section between `## The phones` and `## Toolchains`

````markdown
## One writer, and what it serialises

The core has one database writer on every platform, and one owner of
it: the phone's actor thread, the browser's worker. What the owner
serialises is storage transactions, not network waits. A network wait
is not a step and holds nothing: while a pass waits for the server the
owner serves the next command, and the pass takes its next step when
the answer arrives.

```text
SD  a keystroke while a pass waits at the network

 shell            owner (actor or worker)                 server
   | Edit ------->| merge the edit (one transaction)        |
   |<----- Edited |                                         |
   | SyncPass --->| Accepted; the pass sends its request -->|
   | Edit ------->| merge the edit (one transaction)        |
   |<----- Edited |                                         |
   |              |<------------------------------ a page --|
   |              | apply the page and its cursor (one tx)  |
   |              |   ... each step one transaction ...     |
   |<- PassFinished (an event; the status read is the truth)|
```

Commands are answered in the order they were sent. A command whose
work is the network — a sync pass, a transfer pass, the device list, a
revocation, a picture's bytes — answers that it was accepted and
reports its end as an event, so nothing in the ordered lane waits
behind it. The contract is the same for both bindings.

**Every guarantee stands on one transaction.** None may be argued from
"one command at a time, a pull only inside a pass": that holds only
while a pass holds the core across its waits, which is what this record
refuses. A command that reads before it writes — `DeleteForever`'s
trash stamp, `PurgeLabel`'s label, `MoveNote`'s neighbours after a
refusal — reads in the transaction that writes. A pass's steps are one
transaction each, so the store is consistent at every wait, and a
keystroke landing between a pull and the open note's refresh is the
document's to merge
([ADR-0039](0039-a-note-is-a-crdt-document-of-our-own.md)). One record
pass in flight per device is a guard the pass keeps, not a side effect
of the owner: the ack's echo and a checkpoint's pulled position
([ADR-0040](0040-notes-sync-as-encrypted-deltas-and-checkpoints.md))
rest on it.

**Why one writer.** The browser's storage holds its file through an
exclusive handle, and a second connection is refused; the drivers that
admit one cost a keystroke's commit speed, one browser's support, or a
second path into storage. And
[ADR-0016](0016-snapshot-cadence-and-retention.md) writes an edit and
its dirty mark in one transaction, which is why a killed process loses
nothing it committed; sync's tables are the same rows, so they cannot
move to a writer of their own without two commits and a window between
them. A sync beside the commands shares their writer and takes turns
with them, one transaction at a time.

**Not settled here:** how a pass keeps its borrow of the state off each
await — released before every wait, where a missed release is a panic
at run time, or the pass as a state machine with re-entry points, which
the compiler checks at the price of a rewrite of the pass.
````

### `## Cost accepted`: one paragraph appended

```markdown
A pass is written as steps between waits rather than as one call that
holds the core, and every guarantee a command or a pass relies on is
shown on one transaction rather than on the order commands arrive in.
```

### `## To change`: one sentence appended

```markdown
A second writer — a connection, a thread or a file of its own — is this
record's one-writer rule over again, and in the browser a different
storage driver first.
```

### `## Relations`: one sentence appended to the ADR-0021 sentence's paragraph

```markdown
Its foreground rule stands where sync leaves the command path: the wait
leaves the commands, not the app.
```

### `## Revisions`: a new first entry, above 2026-09-22

```markdown
- **2026-09-26** — The owner of the core serialises storage
  transactions, not network waits (r8, r9, "One writer, and what it
  serialises"). r2, r4 and r5 stand as written; what changes is what
  "reached by messages" was taken to guarantee. A pass ran as one
  command, awaited inside the actor's `block_on`, so it held the core
  across every network wait: one `async fn` over `&mut self` did that,
  and no decision chose it. Guarantees were then argued from the hold —
  `DeleteForever`'s stamp read, `MoveNote`'s neighbour read, and an
  activity reported only after the pass as the price of a serialised
  API. A hold nobody chose is no foundation: each stands on one
  transaction, and none may be argued from "one command at a time, a
  pull only inside a pass". The structures weighed and the one chosen
  are in
  [`2026-09-26-sync-off-the-command-path.md`](../design-notes/2026-09-26-sync-off-the-command-path.md).
```

## The trap, exact heading and binds; prose to verify

In `core/doc/architecture/sync.md`, a new `##` section immediately
before `## A checkpoint is sealed only in a sync that pulled`:

````markdown
## One record pass is in flight per device, and the engine does not refuse a second

```yaml
trap:
  binds:
    - core/crates/keepclone-sync/src/pass.rs
    - core/crates/keepclone-sync/src/push.rs
```

A record pass — `sync_pass` or `flush_on_exit` — assumes it is the only
thing moving the cursor between its pull and its push
([ADR-0040](../../../doc/adr/0040-notes-sync-as-encrypted-deltas-and-checkpoints.md)).
<the reasons, from the design note, each verified against the code:
  the ack's echo (push.rs record_ack: first_seq == cursor + 1 steps the
  cursor over this device's own rows), and a checkpoint's
  pulled_through_seq (seal.rs seal_as, self.cursor; ADR-0040 r12; the
  wire contract's trap "A checkpoint holds only what its writer had
  pulled")>

Nothing in the engine keeps a second one out: `&mut self` on both entry
points is the whole guard, and it holds only while a pass holds the
engine across its waits. A caller that lets a pass wait at the network
while commands are served (ADR-0038, "One writer, and what it
serialises") keeps its own one-pass guard, and a second request while
one is out is coalesced rather than started.
````

The middle paragraph is the one piece left to the executor: write each
reason the design note gives in one sentence **only after reading the
code it names shows it**. A reason the code does not bear out (for
example, a cursor read inside the same step as the export it stamps,
which no interleaving pull can split) is left out of the trap and named
in `50-result.md`. The heading, the binds, the first sentence and the
last paragraph are not conditional.

# Files to Modify

```yaml
doc/adr/0038-one-rust-core-and-a-shell-per-platform.md:
  the revision: frontmatter (revised, built_note line 20, r8, r9, seven
  alternatives), the new section, Cost accepted, To change, Relations,
  the Revisions entry
core/doc/architecture/sync.md:
  the trap "One record pass is in flight per device, and the engine
  does not refuse a second", under ADR-0040
```

Nothing else. `doc/principles/P001-*.md`: read, unchanged.

# Task Checklist

1. Baseline: `cairn adr check` (no findings), `cairn arch check` (the 10
   unused-notice lines), `cairn context core/crates/keepclone-sync/src/pass.rs`
   (six traps listed).
2. Write the ADR-0038 frontmatter edits as drafted.
3. Write the new body section between `## The phones` and `## Toolchains`.
4. Append the Cost accepted paragraph, the To change sentence and the
   Relations sentence.
5. Write the Revisions entry at the top of `## Revisions`.
6. Read the echo in `push.rs` and the stamp in `seal.rs`; write the
   trap in `sync.md` with the reasons the code bears out.
7. Run the done gate; report every line of its output that differs from
   the baseline.
8. Proposed commit message in `50-result.md`, with `Closes D022`.

# Boundaries

```yaml
no_code: nothing under core/crates, core/bindings, mobile/lib changes,
  comments included. notes.rs, labels.rs, rows.rs and status.rs keep
  their arguments from the hold until F151 changes the code under them
no_change_to_the_actor: actor.rs, the loop, the reply shape
application-api.md: untouched. "Why each shape is the shape it is"
  (MoveNote, DeleteForever, PurgeLabel) is re-argued by F151 with the
  code that puts each read in the transaction that writes; the trap
  "The activity is reported after the pass, not during it" is deleted
  by F151 when events per step land, never reworded here
ADR-0032, ADR-0040, ADR-0042 records: untouched. ADR-0040's part is the
  trap in sync.md, which cites it; ADR-0042's timeout trap is B144's
ADR-0038, lines not named above: untouched, and in particular every
  sentence about frontend/ or the Dart client (F117's): r1-r7, the
  existing alternatives, binds, detail, the built_note's other lines,
  and every existing Revisions entry
no_new_edge: no refines/depends_on/derives_from added to ADR-0038;
  ADR-0016, ADR-0039, ADR-0040 appear in prose only
no_status_narration: no "now", "used to", "no longer", "anymore", no
  task id in the new section or the claims; task ids appear nowhere in
  the added lines
doc/adr/README.md: untouched (its 0038 row is a separate finding)
mobile/doc, core/doc/architecture/bindings.md: untouched; their "queued
  behind the pass" sentences describe the code as it stands, and F150
  and F151 change them with it
the design note: dated, never edited
```

# Definition of done

```sh
cairn adr check
# no findings

cairn arch check
# the same 10 unused notices as the baseline, and nothing else

cairn context core/crates/keepclone-sync/src/pass.rs core/crates/keepclone-sync/src/push.rs
# both list "One record pass is in flight per device, and the engine
# does not refuse a second"

cairn context core/crates/keepclone-core/src/application/sync.rs
# still lists "The activity is reported after the pass, not during it"

cairn adr graph ADR-0038
# the refines, supersedes and derives_from rows are the baseline's

git diff --stat b4eb290
# exactly two files: doc/adr/0038-one-rust-core-and-a-shell-per-platform.md
# and core/doc/architecture/sync.md

git diff -U0 b4eb290 -- doc/adr/0038-one-rust-core-and-a-shell-per-platform.md | grep -E '^\+' | grep -i -w -E 'now|used to|no longer|anymore'
# returns nothing

git diff -U0 b4eb290 -- doc/adr/0038-one-rust-core-and-a-shell-per-platform.md | grep -E '^-' | grep -v -E '^---|^-revised:|^-  search, the DOM shell'
# returns nothing: the only removed lines are `revised:` and built_note's line 20

git diff -U0 b4eb290 -- doc/adr/0038-one-rust-core-and-a-shell-per-platform.md | grep -E '^\+' | grep -E '\b[BDFTU][0-9]{3}\b'
# returns nothing: no task id enters the record

grep -c '"one command at a time, a pull only inside a pass"' doc/adr/0038-one-rust-core-and-a-shell-per-platform.md
# at least 1: the new section says the rule in so many words, on one line
```

# Risks

```yaml
the_trap_reasons_do_not_hold:
  the design note says the echo and r12 rest on one pass in flight; the
  code may show one of them safe under an interleaving pull (the echo
  falls back to own_sequences; the seal reads the cursor in its own
  step). Shown by step 6's reading; the trap then keeps the rule and
  drops the reason, and the result names it for F151
the_revision_reads_as_built:
  the section states the target; built_note is what says it is not
  built. Shown by a reviewer reading the section as a description of
  actor.rs; the built_note line is the answer
the_executor_rewraps_built_note:
  a rewrap of line 21 moves "the Dart underside" into the diff and the
  removed-lines gate fails, which is the gate doing its job
```
