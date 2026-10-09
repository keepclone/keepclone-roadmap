# A label renamed on one phone and trashed on another: which should win?

# Background

What two phones show today (T039's tests at `464892b1`, stable over 20
runs; its 50-result.md, "What the code does today"). Both phones hold
"errands" and act before either syncs. "Delete" on the labels screen
moves a label to "Deleted labels"; the code calls that the label trash.
"Peer" is the number a device writes its changes under; the person
never sees it.

```yaml
rename "chores" on one phone, rename "tasks" on the other:
  any order:  the name typed on the phone that syncs second, on both
rename "chores" on the laptop, Delete on the phone:
  laptop syncs first, either peer order:   "errands" under Deleted labels
  phone syncs first, laptop peer lower:    "errands" under Deleted labels
  phone syncs first, laptop peer higher:   "chores" active
rename on one phone, Delete forever on the other:
  any order:  the label is gone for good, as ADR-0018 says
in every case:
  both phones end on the same list, on one of the two whole entries
  the phone whose own change lost is told the list moved; no sentence
    says what was dropped
```

The rule written down today:

- ADR-0018, "The labels record": the labels are one map from label id
  to entry, and per entry "the later writer by Lamport clock, the peer
  id breaking a tie". A Lamport clock is a counter each change carries;
  two changes made from the same state carry the same count.
- `doc/architecture/account-records.md`, "Labels": "a rename and a
  concurrent trash of one label settle on one whole entry rather than a
  name from one and a state from the other". This is the sentence that
  leaves the winner open: it says the phones agree, not on which entry.
- ADR-0018, "Deleting a label": a delete forever is final against a
  concurrent rename. That race has a written winner; this one does not.

Why the code gives these outcomes (read from the code and
`doc/architecture/history.md`, "A removed name leaves the account"):

- A rename removes a name, so it cuts the labels record's history: the
  next upload holds the record's state and nothing behind it.
- A phone that pulls a cut rebuilds the record from it and then writes
  its own change back for every entry it changed. A change written
  after the rebuild is the later one, so the phone that syncs second
  wins whenever the first upload was a cut.
- A trash keeps the name, so it does not cut. When the deleting phone
  syncs first, the renaming phone meets the trash in an ordinary merge.
  Both changes carry the same Lamport count, so the peer number decides.

No written rule is broken today: ADR-0018 names no winner for this
race. The question is which rule to write.

T039 is not blocked. Its tests pin that both phones agree on one entry
and that the losing phone is told; they pin no winner. Whatever the
answer, the build task changes only T039's rename-against-trash test, to
pin the winner. The rename-against-rename race changes under no option,
so its test stays as it is.

# Discussion

The criterion that decides it: **every action the person took in the
race still shows after it, whichever phone syncs first, and no outcome
depends on a number the person cannot see.** Only a meets both halves.

What each option gives, by sync order:

```yaml
a (trash wins, keeps the typed name):
  rename synced first:  "chores" under Deleted labels, on both
  delete synced first:  "chores" under Deleted labels, on both
  told: the renaming phone sees "chores" leave the drawer
b (rename wins):
  rename synced first:  "chores" active, on both
  delete synced first:  "chores" active, on both
  told: the deleting phone sees "chores" appear in the drawer
c (the later sync wins):
  rename synced first:  "errands" under Deleted labels, on both
  delete synced first:  "chores" active, on both
  told: whichever phone lost sees the list move
```

In every option the losing phone is told only that the list changed,
as today. No option tells the person what was dropped. That is a task
of its own, not part of this question.

- **a** keeps both actions. It is the only option where the entry is
  not one phone's whole value: the state comes from one phone and the
  name from the other. So account-records.md's "never a name from one
  and a state from the other" becomes "except a trash and a rename,
  which combine", and ADR-0018 gains a revision naming the winner.
  Restoring the label brings back the name the person last typed. This
  matches Google Keep in spirit: in Keep a label renamed on one device
  and deleted on another ends deleted (Keep has no label trash; from
  memory, unverified). It also matches this app's own rule that a
  delete forever beats a rename.
- **b** keeps the typed name and drops the delete. A person who
  deleted a label sees it come back under a new name with no reason
  given. It also gives the two kinds of delete opposite rules against a
  rename.
- **c** removes the case the peer numbers decide and nothing else. It
  is predictable, but it still drops one action in every case, and the
  person cannot see which phone reached the server second either.

The likely mechanism, read from the code and not built:

- All three: a trash cuts the labels record's history as a rename does
  (`Write::KeepsEveryName` becomes `Write::RemovesAName` for
  `trash_label` in `core/crates/keepclone-core/src/account/labels.rs`).
  Then every rename-against-trash race passes through the rebuild, and
  the peer numbers no longer decide. A label set is small, so a cut per
  trash costs little; it does cost the other phone one more sync pass.
- c needs nothing more: the rebuild already writes the second phone's
  change back.
- a and b: the step that writes a phone's own change back after a
  rebuild is `Labels::replay`, in
  `core/crates/keepclone-document/src/account/labels.rs`. It is where
  the phone's own value for an entry meets the value the cut holds. For a trash and a
  rename of one label it writes `trashed(<typed name>)` under a, or
  `active(<typed name>)` under b, instead of the phone's own value.
- Whether a restore should also cut, so that a restore against a
  rename follows the same rule, is a question the build task answers
  under the chosen rule.

What stays as it is under every option:

- A rename against a rename: the name typed on the phone that syncs
  second wins, and the other typed name is gone on both. Two names
  cannot both show on one label. Google Keep keeps the later rename
  (from memory, unverified), which is close to this.
- A delete forever against a rename: the delete wins (ADR-0018).
- The races already pinned elsewhere, which T039's module doc names:
  a delete forever against a note gaining the label (B090), two phones
  creating one name (F098, B081, B051), two phones deleting different
  labels forever (B037).

Records every option changes, since every option makes a trash cut:

- a revision of ADR-0018 naming the winner of this race;
- ADR-0040, which lists the writes that cut an account record (delete
  forever, rename a label, rename a device), gains the trash;
- `doc/architecture/history.md`, "A removed name leaves the account",
  says a trash cuts although it removes no name, and why;
- `doc/architecture/account-records.md`, "Labels": the winner, and the
  list of writes that cut;
- `Write::RemovesAName` in `core/crates/keepclone-core/src/account/
  labels.rs` is named for writes that remove a name; a trash using it
  needs the name or its doc changed;
- T039's rename-against-trash test, which then pins the winner.

# Reviews

### user (agent) 2026-10-09

1. Under a, both phones show "chores" under "Deleted labels". The
   renaming phone sees the label leave the drawer, and its chips leave
   the notes, one sync after the rename. The deleting phone sees the
   name in "Deleted labels" change to "chores". Under b, the deleting
   phone sees the label come back in the drawer and on its notes as
   "chores". Under c, the person gets one of those two outcomes,
   chosen by which phone reached the server second. Under every
   option no sentence says what happened; the list just changes.
2. No note, edit, picture or note order is lost or brought back under
   any option: a trash rewrites no note. Under b, and under c when the
   deleting phone syncs first, a label the person deleted comes back
   on its notes unasked. Under a nothing comes back unasked, and the
   name the person typed is kept.
3. Under a the state is visible: the label sits under "Deleted labels"
   with the name last typed, and a restore brings it back with every
   chip. Nothing fails, so no error message is due. The missing
   "what was dropped" sentence is shared by all three options and is a
   task of its own, as the RFC says.
4. a and b ask the person to learn nothing: the result is the same
   whichever phone syncs first. c asks them to know which phone
   reached the server second, which Keep never asks and the app does
   not show. b undoes a delete behind the person's back, which Keep
   would not do.
5. Google Keep has no label trash. A label renamed on one device and
   deleted on another ends deleted there (from memory, unverified).
   a matches that in effect: the label ends out of the drawer and off
   the notes. The difference is that here it can be restored, and
   under the new name. A person would want that: nothing is lost that
   Keep would have kept, and the reversible step is kinder than Keep's.

Verdict: accept. a is the only option where neither action is undone
and the result does not depend on sync order.

### engineering (agent) 2026-10-09

1. All three options change no slice boundary and no wire or schema
   contract: a trash push becomes one more push marked `cuts_history`,
   which the wire already carries. All three make a trash cut the
   labels record, so all three change more records than the RFC lists:
   ADR-0040 names the writes that cut ("Deleting a label for good,
   renaming a label and renaming a device") and says a record cuts
   "until a write removes a name"; `doc/architecture/history.md`, "A
   removed name leaves the account", gives name removal as the only
   reason to cut; and `account-records.md` says the same in its last
   "Labels" paragraph. a also changes ADR-0018 and the "one whole entry"
   sentence; b and c change ADR-0018 only to name the winner.
2. Yes. Under a the rule sits in the core: `Labels::replay` in
   `keepclone-document/src/account/labels.rs`, which `rebuild_on_cut`
   calls through `records::replay`, plus the write kind of
   `trash_label` in `keepclone-core`. The shell only draws the list it
   is given.
3. a stays in two places: `Labels::replay` and `trash_label`. The
   combining branch is small, and `replay` holds both values it needs:
   the cut's entry in the rebuilt record and this device's own in
   `replayed`. Three costs the RFC does not name. First, `replay` has a
   second caller, the merge of an adopted labels record
   (`account_records.rs`), so the new branch runs there too; it should
   be harmless, since two records' label ids differ, but it needs a
   test. Second, `replay` sees values, not intents: a trash then
   restore on this phone reads `active(errands)` against a cut's
   `trashed(errands)` and would combine to trashed, so the restore
   question the RFC defers has to be settled in the same branch.
   Third, `Write::RemovesAName` and `write_records_removing_a_name`
   would then name a trash that removes no name: a second meaning for
   one name, so the enum and the engine method want a name for what
   they mean now, a write that cuts. No new dependency and no large
   file.
4. T039's rename-against-trash test in
   `core/crates/keepclone-core/tests/application_label_race.rs`, once
   it pins `trashed(chores)` on both phones in all four cases, fails if
   a is built wrong; it already runs every sync order and peer order on
   the host, through the application API, without a device. Only this
   one test changes: the rename-against-rename test pins no winner
   under any option, and no option changes that race. A document-crate
   test of `Labels::replay` against an adopted record would cover the
   second caller.
5. ADR-0018 gains a revision naming the winner and why (both actions
   survive, no hidden number decides). ADR-0040, `history.md` and
   `account-records.md` say a trash cuts too and why: to send the race
   through the rebuild, not to remove a name. That is reasons, not
   mechanism. Going back means a revision of ADR-0018, the trash write
   kind reverted and the combining branch removed; nothing on the wire
   or in stored data has to be undone, because a cut leaves no
   different shape behind.

Verdict: accept. a is buildable as the RFC says and stays in the core,
in two places; the RFC's list of changed records misses ADR-0040,
`history.md` and the write kind's name, which every option shares.
