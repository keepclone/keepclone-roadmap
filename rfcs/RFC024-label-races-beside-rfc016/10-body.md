# Settle the label races beside RFC016 the same way, with the trash and the restore cutting the labels record

# Background

Two phones hold the label "errands". Before either syncs, one phone
does one thing to it and the other phone another. Today the outcome
of some pairs depends on which phone syncs first and on two peer
numbers nobody sees (T039 measured it). RFC016 decided one pair:
rename on one phone, Delete on the other ends trashed, named "chores",
on both phones, every order.

The merge happens on a rebuild: when a phone's labels record is cut
(today only a rename cuts), the other phone rebuilds its record on the
cut and replays what it changed. The replay has two values: this
phone's own entry (O) and the entry the cut carries (C). B235's
preparation found that two values cannot tell "this phone renamed"
from "the other phone renamed": a rule that writes trashed(C's name)
undoes a rename this phone made before trashing. The entry this phone
started from (S) is needed too.

With S, one rule covers every pair (option a). `state` and `name` each
keep this phone's value where it differs from S, else take C's:

| Race (S = active "errands") | O | C | Written |
| --- | --- | --- | --- |
| rename here, trash there | active chores | trashed errands | trashed chores |
| trash here, rename there | trashed errands | active chores | trashed chores |
| rename against rename | active chores | active tasks | active chores (as today) |
| rename+trash here, rename there | trashed chores | active tasks | trashed chores |
| trash+restore here, trash there | active errands | trashed errands | trashed errands |
| rename+trash here, unrelated cut | trashed chores | active errands | trashed chores |
| restore here (S trashed), unrelated cut | active errands | trashed errands | active errands |
| restore here, rename there (S trashed) | active errands | active tasks | active tasks |

For the rule to see every pair in both sync orders, the trash and the
restore must cut the labels record as a rename does (else the pair
goes through the rebuild in one order and through the peer numbers in
the other). That is what ADR-0040 records as "the writes that cut",
and ADR-0018's "The labels record" paragraph would say how an entry
merges.

Option b builds the same three-value merge but applies it to RFC016's
pair only; the other pairs keep today's outcome, and only the trash
becomes a cutting write.

# Discussion

The criterion that decides it: does the maintainer want one rule for
every label race (a), or exactly the one race they judged (b), with the
others left to the peer numbers until someone meets them. The lead
recommends a: the rationale RFC016 gave ("both actions the person took
survive, and no outcome depends on sync order or on a hidden number")
holds for every pair in the table, and b leaves two rules side by side
in one merge.

Not in question: RFC016's outcome itself; what the person is told (out
of scope, as RFC016 says); the core's messages and the Flutter binding
(untouched under both options).

Execution risk under both options: whether Loro's `fork_at` can hand
back S on a record that was cut before is not shown. If it cannot, the
executor stops and reports; the plan says so.

# Reviews

### engineering (agent) 2026-10-18

1. Neither option changes a slice boundary or a wire or schema
   contract: a trash or restore push becomes one more `cuts_history`
   checkpoint, which the wire already carries. Both change
   `keepclone-document` (`MapRecord::rebuild` gains the starting
   values, `Labels::replay` the rule), `keepclone-sync`
   (`records::replay` passes them on, `merge_into` passes none, the
   V6 rename) and `keepclone-core` (the write kinds). Records: under
   both, ADR-0040's list of the writes that cut, `history.md`,
   `account-records.md`, `security.md` and a new trap in
   `core/doc/architecture/document.md` (a rebuild needs the value this
   device started from). ADR-0018 changes under both, because RFC016's
   answer already revises it; a writes the per-field rule as the
   general merge, b as a special case. a adds the restore and the
   create-that-restores to ADR-0040's list; b does not.
2. Yes, under a. The rule sits in `Labels::replay` in the core, the
   starting value in `MapRecord::rebuild`, and the sync crate carries
   plain map values without naming the label model (ADR-0023). The
   shell, the binding and the core's messages do not change.
3. a holds the rule in one function, `Labels::replay`, and the
   starting value in one, `MapRecord::rebuild`; one new field and one
   new parameter connect them through `records::replay`. No new
   dependency and no large file. b needs the same mechanism plus a
   condition narrowing it to one race, so it is the more complex of
   the two, as the RFC says. The claim that two values cannot settle
   RFC016's race holds: "trash here, rename there" (own trashed
   errands, cut active chores, wants trashed chores) and "rename and
   trash here, unrelated cut" (own trashed chores, cut active errands,
   wants trashed chores) have the same shape (own trashed, cut active,
   names differ) and need opposite names, so no rule over two values
   gets both right; the starting value is what tells them apart. Every
   row of the table follows from the rule, and convergence holds: a
   combined entry changes the version, so `rebuild_on_cut` sets
   `wrote` and the device owes a cut; the first device then holds no
   key beyond that cut and takes it. One claim overreaches: "nothing
   depends on sync order" is true of the state, not of the name. The
   table shows one order only. Row 4 in the other order (the phone
   that renamed to "tasks" syncs second) ends trashed "tasks"; row 3
   ends on the second syncer's name, as today. That matches RFC016's
   "the later rename wins", but the RFC should say it rather than
   claim full order independence. The cost of the trash and the
   restore cutting is small: a label record is about 1 KB, and each
   costs every other device one rebuild and one more pass; tests that
   count passes after a pulled trash may move, which the plan already
   treats as a finding. The `fork_at` risk is real but narrow: `from`
   is never older than the record's shallow root (`keys_beyond`
   clamps to it), and Loro keeps the state at that root, so the
   question is only whether Loro 1.16 forks at a version equal to or
   just above the root. If `fork_at` refuses, `checkout` on a forked
   copy or a state-only export at that version are the next APIs to
   try before stopping.
4. D1 fails first if the starting value is wrong on a record cut
   before; D2 to D5 fail if the rule is wrong; D3 is the two-value
   trap; A1 and A2 in `application_label_race.rs` run both sync orders
   and both peer orders, 20 times, through the application API. All
   run on the host with `cargo test`, without a device. A test that
   pins the name in row 4 in both orders would make the order-dependent
   name explicit rather than accidental.
5. ADR-0018 says how a label entry merges on a rebuild and why (two
   values cannot tell this phone's change from the other's). ADR-0040
   says the trash, the restore and a create that restores cut in order
   to route their races through the rebuild, not to remove a name.
   The trap says why the starting value is needed. These are reasons,
   not mechanism. Going back undoes code and two ADR revisions only:
   a cut leaves no different shape in stored data or on the wire.

Verdict: accept, option a. The two-value argument holds and the table
follows from the rule; a is one rule in one function where b is the
same mechanism with a narrowing condition. The RFC should say the name
still follows the later sync in rename races.
