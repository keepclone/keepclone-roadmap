# Result

## Summary

The question is answered by two records; nothing was implemented here,
and none was meant to be.

```yaml
the decision: >-
  ADR-0032, revision 2026-09-14 (task F077): a picture too large for the
  server stays off the health axis altogether. Its note synced, so it is
  said on the picture, in its viewer and on the sync screen. Health,
  severity and the badge do not move.
the shape: >-
  F125's 10-description.md, "Decided here (2026-09-23)", and its plan's
  V7: each CardAttachment carries `delivery: Delivery { Delivered, Owed,
  TooLarge }`, and Status names the notes holding a refused picture as
  `notes_with_pictures_too_large`, empty when there are none. The words
  stay the shell's.
```

## Where F115 and F116 read it

- `F116` draws the tile and viewer marks from `F125`'s `delivery`.
- `F115` is done and drew the sync screen without the card; the card is
  `F135`, drawing `Status.notesWithPicturesTooLarge`.
- `T048`, the retry that clears the mark, stays a task of its own.

## Follow-up

None beyond the tasks named above.
