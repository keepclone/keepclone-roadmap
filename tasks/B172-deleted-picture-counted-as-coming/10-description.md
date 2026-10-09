# Stop the sync screen counting a deleted picture as still to come

# Abstract

The sync screen's "N pictures are not on this device yet" also counts a
picture the account has deleted and this device never downloaded. That
picture will never arrive, so the line, which answers "can I go offline
now", says no when nothing is coming. Usually it corrects itself within
one sync; after a note is copied behind the horizon it stays wrong for
good on every device that never held the picture.

# Context

Found in `B171`'s execution (its `50-result.md`, Findings to file, 1).
`B171` made the card and the editor leave such a picture out
(`attachments_of`, `application/cards.rs`, reading
`deleted_not_held`); the status's picture count was a Boundary there
and was left alone on purpose. `T092` made the count a query over the
note index and kept its meaning, deleted pictures included, for this
task to decide.

Read at main `2c8dc2aa`:

```yaml
core/crates/keepclone-sync/src/blobs.rs:
  663-702 not_on_device: every address a held note names that has no
          row in blob_contents; the blobs row's state is never read,
          so a deleted_on_account row with no bytes counts
  307-322 deleted_not_held: the set B171 added, the same rows the
          card and the editor leave out
core/crates/keepclone-sync/src/engine.rs:986-995
  attachments_not_on_device -> note_index::walked(.., not_on_device)
core/crates/keepclone-core/src/account/attachments.rs:499-501
core/crates/keepclone-core/src/application/status.rs:121-123
  Status.attachments_not_on_device
core/crates/keepclone-core/src/application/calls.rs:326-345
  a drawing's download answered: deletion_learnt redraws the cards
  and the open note; nothing restates the status
mobile/lib/sync/sync_words.dart:116-125 picturesNotOnDevice:
  "The answer to 'can I go offline now'" - "1 picture is not on this
  device yet."
```

The count is the answer to "can I go offline now". A picture that is
never coming makes that answer "no" for as long as it is counted.
`F153` makes the same question move the sync screen's headline off
"synced" (ADR-0032 r2026-10-06), so a picture counted for good would
keep the headline off for good.

Google Keep has no such count. A picture removed on one device simply
disappears from the note on the others, and nothing presents it as
pending.

## How long it lies

```yaml
ordinary_path: >-
  Device A removes the picture; its pass deletes the blob and pushes
  the edit. Device C learns the deletion (a download answered 410)
  before it has pulled A's edit: C counts the picture until a pull
  brings the edit and the next transfer's free forgets the row. About
  one pass of C, and it corrects itself.
for_good: >-
  B owes an edit of a note naming the picture and is behind the
  horizon when A removes it. B's fork (keepclone-sync/src/fork.rs,
  behind_horizon and reseal_shared_pictures) keeps B's version as a
  copy, and the copy takes as it is every address the arriving
  checkpoint does not name - the deleted picture among them. The copy
  names a deleted address for good, so on every device without the
  bytes the count never falls. Read in the code, not run.
```

Decided (preparation, open to veto in `30-plan.md`):

- **The count leaves out what the card leaves out**: an address the
  account answered deleted that this device holds no bytes for. It
  gets no sentence of its own: nothing the person can do brings it,
  and ADR-0032 r2026-10-06 says a picture that can never arrive is the
  tile's to say, and ADR-0014 draws no tile for a deleted one.
- **The copy that names a deleted address is not this task's.** The
  count is right for it once the device learns the deletion, which
  its full copy's download does. What the copy itself shows is a
  separate finding.

## Placement: v2.1

Misleads only the sync screen's "can I go offline" line and loses
nothing. It must land before `F153`, whose headline reads this count.

# Goal

The sync screen's count of pictures not on this device counts only
pictures that can still arrive.

# Acceptance Criteria

- A device that learnt a picture was deleted on the account and holds
  no bytes for it does not count it in
  `Status.attachments_not_on_device`: from the answer that learnt it,
  by a transfer's download or by a drawing's request, with a
  `StatusChanged` in that answer's events, and after a restart.
- A picture the account has not answered deleted and that this device
  holds no bytes for is still counted, one whose download answered
  "not stored yet" included.
- The count leaves the deleted picture out however the note naming it
  is read: from the index, as a note the index misses, and as the note
  a shell holds open.
- A core test drives the window - the deletion learnt before the edit
  that made it, the count read in between - and is red on main
  `2c8dc2aa`.
- `core/doc/architecture/attachments.md` ("A picture the account
  deleted is drawn nowhere") says the count follows the card's rule.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `B171`'s `50-result.md`, Findings to file, 1
- `core/crates/keepclone-sync/src/blobs.rs:663-702` (`not_on_device`)
  against `:307-322` (`deleted_not_held`), main `2c8dc2aa`
- `core/crates/keepclone-sync/src/fork.rs`, `reseal_shared_pictures`'s
  table: "only this device's edit named it - the copy takes it as it
  is"
- `mobile/lib/sync/sync_words.dart:116-125` - what the count answers
- ADR-0032, Revisions, 2026-10-06: "A picture that can never arrive
  stays the tile's to say"
