# Stop the sync screen counting a deleted picture as still to come

# Abstract

The sync screen's "N pictures are not on this device yet" also counts a
picture the account has deleted and this device never downloaded. That
picture will never arrive, so the line, which answers "can I go offline
now", says no when nothing is coming. It usually corrects itself within
one sync; whether a deleted picture can stay in a note and keep the
count wrong for good is not checked yet.

# Context

Found in `B171`'s execution (its `50-result.md`, Findings to file, 1).
`B171` made the card and the editor leave such a picture out
(`attachments_of`, `application/cards.rs`, reading
`deleted_not_held`); the status's picture count was a Boundary there
and was left alone on purpose. `B107`, which gave the sync screen this
sentence, is done, so this is a task of its own.

Read at main `77dfd0f6`:

```yaml
core/crates/keepclone-sync/src/blobs.rs:
  547-567 not_on_device: every address notes_naming(...).named()
          returns that holds_bytes() says no to; the row's state is
          never read, so a deleted_on_account row with no bytes counts
  299-312 deleted_not_held: the set B171 added, the same rows the
          card and the editor now leave out
core/crates/keepclone-sync/src/engine.rs:871-879
  attachments_not_on_device -> note_index::walked(.., not_on_device)
core/crates/keepclone-core/src/account/attachments.rs:482-483
core/crates/keepclone-core/src/application/status.rs:121-122
  Status.attachments_not_on_device
mobile/lib/sync/sync_screen.dart:122,137
mobile/lib/sync/sync_words.dart:116-125 picturesNotOnDevice:
  "The answer to 'can I go offline now'" - "1 picture is not on this
  device yet."
```

The count is the answer to "can I go offline now". A picture that is
never coming makes that answer "no" for as long as it is counted.

## How long it lies

```yaml
ordinary_path: >-
  Device A removes the picture; its pass deletes the blob and pushes
  the edit. Device C learns the deletion (a download answered 410)
  before it has pulled A's edit: C counts the picture until a pull
  brings the edit and the next transfer's free forgets the row. About
  one pass of C, and it corrects itself.
open_question_2: >-
  whether an address can stay named after the account deleted it:
  A queues the delete when no note A holds still names the address
  (blobs.rs queue_deletes_of_note), so a note only another device
  holds - a horizon copy (fork.rs) naming the same picture, say -
  would keep naming a deleted address there. Then the count on that
  device never falls. Not checked here.
```

## Open questions

1. Leave the deleted-not-held addresses out of the count (the rule
   the card follows since `B171`), or count them under a sentence of
   their own? The obvious default is to leave them out: nothing the
   person can do brings them.
2. Can an address stay named for good after the account deleted it
   (above)? If yes, the count is permanently wrong on that device.

## Placement: v2.1

In the ordinary path the miscount lasts about one pass of the device
that learnt the deletion and corrects itself; it misleads only the
sync screen's "can I go offline" line and loses nothing. If open
question 2 is answered yes, the sync screen lies for good on an
ordinary phone and this moves to v2.0.

# Goal

The sync screen's count of pictures not on this device counts only
pictures that can still arrive.

# Acceptance Criteria

- A device that learnt a picture was deleted on the account and holds
  no bytes for it does not count it in
  `Status.attachments_not_on_device`, from the answer that learnt it
  and after a restart.
- A device that holds the bytes of such a picture counts as before.
- A core test drives the window - the deletion learnt before the edit
  that made it, the count read in between - and is red at `77dfd0f6`.
- `core/doc/architecture/attachments.md` ("A picture the account
  deleted is drawn nowhere") says the count follows the card's rule.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `B171`'s `50-result.md`, Findings to file, 1
- `core/crates/keepclone-sync/src/blobs.rs:547-567` (`not_on_device`)
  against `:299-312` (`deleted_not_held`), main `77dfd0f6`
- `mobile/lib/sync/sync_words.dart:116-125` - what the count answers
