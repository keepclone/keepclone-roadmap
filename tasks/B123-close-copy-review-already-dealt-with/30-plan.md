# Plan

## Open to veto (defaults taken)

| # | Default | Why | Alternative |
| --- | --- | --- | --- |
| V1 | On `NoSuchNotice` the review closes and "This copy has already been dealt with." is said on the page beneath | The choice the person pressed did not happen (after a purge, "Both notes kept" would be false; *Keep the copy* wrote nothing); a silent close lets them think it did (root rule: never fail silently) | Close with nothing said |
| V2 | `SyncPresence.acknowledge` and `keepCopyContent` read the notices again whatever the command answered (`try`/`finally`) | The presence owns the banner's list and no event says a notice ended; one place serves every outcome; a failed read is already swallowed by `readNotices` | Re-read only on `NoSuchNotice`, or in the screen |
| V3 | *Keep the note* whose `Trash` landed and whose acknowledgement then answers `NoSuchNotice` counts as done: close, "Copy moved to trash" with Undo | The copy is in the trash and the notice is gone, which is exactly what was asked; "already dealt with" would hide a trash the person may want to undo | Treat it like the other outcomes (V1's sentence, no Undo) |
| V4 | The arm also covers *Got it* and *Dismiss this notice* | Same command, same dead end; *Dismiss* over a purged copy is the most likely path in practice (a purge forgets the notice: `keepclone-sync/src/store.rs` `forget_record`) | — |

## Analysis

Read at `484bc7cb`. The problem is still real.

```yaml
mobile/lib/sync/copy_review_screen.dart:
  220-222  _acknowledge (Got it, Dismiss) -> presence.acknowledge
  227-230  _keepBoth -> presence.acknowledge
  235-238  _deleteTheCopy -> core.trash(copy), then presence.acknowledge
  244-248  _keepTheCopy -> presence.keepCopyContent (refuses
           NoSuchNotice before writing anything)
  285-312  _finish: CoreRefused -> `if (!mounted) return`, reread arm
           or sentence + stay
mobile/lib/sync/sync_presence.dart:118-130  acknowledge / keepCopyContent:
  the command throws, readNotices is never reached
mobile/lib/sync/sync_words.dart:243  NoSuchNotice sentence
mobile/test/sync/copy_notice_test.dart:
  612  'a refused acknowledgement is said, and the screen stays'
  913  'a notice already dealt with is said, and the screen stays'
  both pin the old behaviour; the _World's _acknowledge already refuses
  NoSuchNotice for a copy its `notices` no longer holds
core: AcknowledgeNotice and KeepCopyContent refuse NoSuchNotice
  (application/rows.rs:71, account/copies.rs:75); no change needed
```

## Implementation strategy

A `NoSuchNotice` arm in `_finish`, before the reread arm: pop if
mounted, then say V1's sentence through the messenger read before the
await (so it is also said after back). *Keep the note* catches
`NoSuchNotice` from its acknowledgement only, after the trash (V3).
The presence re-reads in a `finally` (V2). Every other refusal and a
gone core keep say-and-stay.

## Files to modify

- `mobile/lib/sync/copy_review_screen.dart` — the arm; V3; class and
  `_finish` doc comments.
- `mobile/lib/sync/sync_presence.dart` — V2, and its doc comments.
- `mobile/test/sync/copy_notice_test.dart` — the two tests above
  rewritten, the new claims below.
- `mobile/doc/architecture/sync.md` — "Any other refusal is said, and
  the screen stays" (≈ line 358) gains the `NoSuchNotice` row.

## Tests (claims)

- For *Keep both*, *Keep the copy*, *Got it* and *Dismiss this notice*:
  with the notice gone from the core, the tap closes the review, the
  sentence is said on the page beneath, and the presence's notices no
  longer hold the copy.
- *Keep the note* with the notice gone after its trash: closes, says
  "Copy moved to trash" with Undo, the banner's list drops the copy.
- Another refusal of the acknowledgement (e.g. `SignedOut`) and a gone
  core: sentence said, review open, buttons live.
- `NoSuchNotice` landing after back is said on the page beneath.

## Boundaries

- Do not touch `_onEvent`, `_read`, `_readNote` or the `rereadOn` arm's
  meaning (B124 owns it); do not touch `_Review`'s layout (B125, B150,
  B181).
- No core or message change. Mobile-only.
- Shared files with B124, B125, B150: `copy_review_screen.dart`,
  `copy_notice_test.dart`, `sync.md`. Landing order: B125, B123, B124,
  B150. B124 builds on this task's `_finish` arm.

## Definition of done

Product checks (`doc/toolbox.md`), from `mobile/`: `fvm dart format .`,
`fvm flutter analyze`, `fvm flutter test`; and `cairn arch check`.
No device step: every path is reachable with the fake core.

Assumptions about the tree: `presence.acknowledge` is called only from
`copy_review_screen.dart`; `refusalSentenceFor` is shared with
`sync_screen.dart` and `set_aside_card.dart`, and its words do not
change here.

## Risks

- A pop followed by a snackbar after back: the messenger is the
  page beneath's, read before the await, as the success path does.
- If B124 goes to the core (one *Keep the note* command), V3's catch is
  removed there; the uniform arm then covers it.
