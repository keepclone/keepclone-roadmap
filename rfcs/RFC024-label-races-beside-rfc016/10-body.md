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
