# Stop a copy showing a removed picture on one device only

# Abstract

When a device comes back after a very long time offline with an
unsent edit, it keeps that edit as a separate copy of the note; if
another device removed a picture from the note meanwhile, the copy
shows that picture on the returning device for good and on no other
device. Example: phone B is offline for months with an unsent edit of
a note holding photo P; laptop A removes P; when B comes back, B's
copy shows P on B, while A and every other device show the same copy
without P, and nobody can ever get P back onto them. The person sees
two different versions of one note depending on the device, which
Google Keep never shows: a picture removed on one device is gone on
all of them.

# Context

Found while preparing `B172` (its `30-plan.md`, "Finding to file").
`B172` fixes only the sync screen's count for such a picture and
leaves the copy alone.

**The horizon** (ADR-0040): the account keeps about 100 days of a
note's history. A device that holds nothing newer than that and still
owes an edit cannot merge it, so it keeps what it had as a new note,
a *copy*, and resets the note to the account's state (ADR-0027's
keep-both). This is `behind_horizon` in
`core/crates/keepclone-sync/src/fork.rs`.

**What the copy does with each picture** (ADR-0014 §4, built in
`reseal_shared_pictures`, `fork.rs:236-261`):

```yaml
named by the arriving checkpoint: >-
  sealed again under a new address, so the copy and the note that
  stays never share one (removing it from one would delete it from
  both)
not named by the arriving checkpoint: >-
  the copy keeps the address as it is. The code reads this as "only
  this device's unsent edit added it" (fork.rs:76 passes
  reset.attachment_hashes(); fork.rs:251 keeps every other address)
```

**The gap.** A picture another device removed is also not named by
the checkpoint. Its delete went to the account (ADR-0014 §5), which
keeps a marker at the address and answers a download with 410
"deleted". The copy keeps that address unchanged.

What each device then shows, read in the code at main `2c8dc2aa`
(not run):

```yaml
device B (the one that forked):
  - holds P's bytes from before it went offline, and its row for P
    is already confirmed, so nothing uploads it and no 410 arrives
  - draws P: a device holding the bytes draws the picture
    (ADR-0014 "What a device draws", first row)
  - keeps the bytes for good: the free (blobs.rs:497, free_unnamed)
    only frees an address no note names, and the copy names P
every other device:
  - pulls the copy, tries to download P, gets 410, marks P deleted
  - draws no P: attachments_of (application/cards.rs:53) leaves out a
    deleted address it holds no bytes for
  - can never get P: the account refuses an upload to a deleted
    address (ADR-0014 §5), and B never tries one
```

The order of A's delete and B's fork does not matter: A's delete is
queued by A's own removal and goes out whatever B does.

The case of a note deleted for good elsewhere (`deleted_elsewhere`,
`fork.rs:113`) does not have this gap: it seals every picture the
copy shows again (`fork.rs:132`), so the copy gets new addresses with
bytes behind them, and every device can fetch them.

**Reproducible on the fake server.** The fixture
`a_laptop_behind_the_horizon` in
`core/crates/keepclone-sync/tests/attachments.rs` (about line 1325)
already builds a laptop behind the horizon, a phone that checkpoints
past it, a picture on both (`shared`) and one only the laptop's edit
named (`only_local`). Adding "the phone removes `shared` (the test's
`unname` helper) and its delete goes out" before the checkpoint, then
a third device that pulls the copy (as
`a_picture_the_copy_shared_with_its_original_survives_the_originals_purge`
does with `stranger`), shows both sides: the laptop's copy names
`shared` unchanged with bytes, and the third device's blob state for
it is `DeletedOnAccount`.

# Open questions

1. **What should the copy show?** The copy is B's version, and B's
   version had P; A's removal is the account's version. Options:
   - *Seal P again for the copy*, like a picture the note that stays
     names. Every device shows P on the copy. Keeps B's version
     whole, as ADR-0027 asks of a copy. Costs one re-seal (about
     87 ms per picture at the cap, `attachments.md`) and one upload.
   - *Leave P off the copy.* Every device shows the copy without P.
     Matches A's removal and Keep, where a removed picture is gone
     everywhere. But the copy then differs from what B had, and
     ADR-0014 §4 has no row that drops a picture B still holds.
   - *Seal every picture the copy shows again*, as `deleted_elsewhere`
     does. Simplest rule, no need to tell the two cases apart. A
     picture only B's edit added gets a new address it did not need.
2. **How does the core tell "B's edit added it" from "another device
   removed it"?** Candidates: the addresses the note named at the
   version the account last acknowledged from B (`delivered_version`)
   against the copy's; or the blob row's state (pending means B's
   own, but B's own may already be confirmed). Only matters if
   question 1 does not pick "seal every picture".
3. **Does ADR-0014 §4's table need a row** for "a picture the account
   removed while this device was behind"? Any answer to question 1
   other than "seal every picture" adds one.

# Goal

A copy made behind the horizon shows the same pictures on every
device, including the device that made it, and every picture it shows
can be fetched by a device that lacks its bytes.

# Acceptance Criteria

- [ ] A core test on the fake server: device B behind the horizon
      with an unsent edit of a note naming picture P, another device
      removes P and its delete reaches the account; after B forks and
      a third device pulls the copy, B and the third device draw the
      same set of pictures on the copy.
- [ ] Every address the copy names is either fetchable from the
      account or left off the copy; none is a deleted address.
- [ ] The existing horizon copy tests in
      `core/crates/keepclone-sync/tests/attachments.rs` still pass: no
      address is on both notes, and the copy keeps the draw order.
- [ ] ADR-0014 §4's table, `core/doc/architecture/attachments.md` ("A
      horizon copy's pictures are sealed again") and the doc comment
      on `reseal_shared_pictures` say the rule the fix builds.

# Evidence

- Mechanism read in `fork.rs` at main `2c8dc2aa` by `B172`'s preparer
  and again for this task (lines cited above). Not run.
- No test covers a picture removed elsewhere before a horizon fork:
  the three horizon copy tests in `tests/attachments.rs` remove
  nothing on the device ahead.
- How often: needs a device offline past the horizon (about 100 days)
  with an unsent edit of a note, and another device removing a picture
  from that same note meanwhile. Rare.

# Placement

Proposed: `v4`, filed with `--milestone none` for the maintainer.

v2.1's goal admits a found task only if it loses data or blocks a
task already there. Nothing is lost here: P is gone because a person
removed it on A, and that removal reached the account. What goes wrong
is that one device keeps showing a picture every other device has
lost, so devices disagree about one note. It blocks no v2.1 task:
`B172` already leaves such a picture out of the count. If the
maintainer reads "nothing stuck for good" in v2.1's goal as covering
two devices that disagree for good, it belongs in v2.1 under `E01`;
otherwise v4.

# Related

- `B172` — found this; fixes only the sync screen's count for the
  same picture, and names this copy as out of its scope.
- ADR-0027 — a device behind keeps its edit as a copy, never lost.
- ADR-0013 — deletes converge on every device; here a picture's
  removal reaches every device but the one that made the copy.
- ADR-0014 §4 and §5 — the copy's picture table, and the delete
  marker that makes P unfetchable.
