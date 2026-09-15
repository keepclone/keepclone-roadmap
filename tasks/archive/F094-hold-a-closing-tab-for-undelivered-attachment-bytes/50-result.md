# Result: F094

## Commit

`f1788cf`, on `feat/F094-hold-a-closing-tab-for-undelivered-attachment-bytes`,
cut from `agent1`:

```
feat(sync): hold a closing tab for a picture the server has not got

A picture attached online and cut off mid-upload closed with no
question. Its note row had gone, a pass whose uploads stopped reports
idle, and the outbox holds no row for bytes -- so the predicate a
closing tab asks was false while this device held the only copy of the
picture, and stayed false until somebody came back to the tab.

The status carries the fact now. The tracker reads it beside the outbox
count -- some record names a pending blob the server has not refused as
too large -- so it is true with no picture on screen, and the flush
that clears the note row is the same read that sets it. A bool and not
a count, because the status is compared by value and a number falling
once per picture would republish it once per picture.

The pass and the tab ask one query, BlobStore.deliverableUploads(): a
tab must not hold a user for a picture the pass would never send, so a
blob refused as too large and one no record names are out of both.

Closes F094
```

## Summary

A browser tab closing while a picture's bytes are still only on this device
now raises the browser's confirmation, the way one with a queued edit does.
The gap it closes was indefinite: once an upload has been cut, the note row
is delivered and the pass reports idle, so nothing in the old predicate
could see the picture at all.

```yaml
the fact:     SyncStatus.undeliveredAttachmentBytes -- a record names a
              pending blob the server has not refused as too large
where read:   SyncStatusTracker._read, beside the outbox count, so the
              handover from "the row is pending" to "the bytes are
              pending" happens inside one reading
the predicate: SyncStatus.hasUndeliveredWork, third case
the query:    BlobStore.deliverableUploads() -- the upload pass picks its
              next blob from it, the tab asks whether it is empty
```

Nothing on screen changed: not the glyph, not the badge, not the sync
screen. The icon settles over a picture that has not gone up, which is what
ADR-0032 decided for a picture too large and is now written down as the
price of asking about bytes at all.

## Changes

| file | what it now does |
| --- | --- |
| `frontend/lib/sync/data/blob_repository.dart` | `deliverableUploads()`: pending and not refused as too large, one query, oldest first |
| `frontend/lib/sync/domain/blob_store.dart` | forwards it, and carries why a too-large blob is out of it |
| `frontend/lib/sync/domain/blob_service.dart` | forwards it for the pass; `tooLargeUploads()` is documented as the read beside `retryTooLarge` |
| `frontend/lib/sync/domain/attachment_transfers.dart` | `_nextUpload` takes its candidates from that one query instead of composing pending and too-large itself |
| `frontend/lib/sync/domain/sync_status.dart` | carries `undeliveredAttachmentBytes`, in equality and `hashCode`, and ORs it into `hasUndeliveredWork` |
| `frontend/lib/sync/domain/sync_status_tracker.dart` | reads the fact in `_read`, keeps it in `_Facts`, asks the gateway only when a blob is pending |
| `frontend/lib/sync/sync_module.dart` | hands the tracker the blob store it already holds |
| `frontend/test/sync/sync_status_test.dart` | the predicate's truth table gains the picture, and what it must not move |
| `frontend/test/sync/sync_status_tracker_test.dart` | the fact over a real database: named, unnamed, too-large, confirmed, and one status across three pictures and two |
| `frontend/test/sync/sync_module_test.dart` | the exit question answers true from the bytes alone, with the outbox empty |
| `frontend/test/sync/record_attention_test.dart` | its `SyncStatus.from` call carries the new argument |

`SyncModule.pendingUploads`, `pendingUploadCount()`, `HoldTheClosingTab`,
both installers, the `app.dart` wiring and `SnapshotQueue` are untouched.
No dependency was added and nothing crossed the wire.

## Tests

```yaml
fvm dart format .:      388 files, 0 changed
fvm flutter analyze:    No issues found!
fvm flutter test:       All tests passed (2658; 2649 before the task)
fvm flutter build web:  built build/web
cairn arch check:       no findings
cairn adr check:        no findings
roady task check:       no findings
```

The plan's narrow lines, each silent or saying something else before the
first edit:

```yaml
deliverableUploads in lib:          the repository, the store, the service
                                    and the pass -- one definition, three
                                    readers
the tracker naming pendingUploads:  nothing
undeliveredAttachmentBytes in
  presentation or notes:            nothing
F094 in outbox.md:                  nothing
```

The eight claims and what carries them:

| claim | test |
| --- | --- |
| a pending blob a record names is undelivered work, with the outbox empty and the pass idle | `sync_status_tracker_test`: is undelivered work once its note row has gone |
| one the server refused as too large is not | `sync_status_tracker_test`: one the server refused as too large … |
| one no record names is not | `sync_status_tracker_test`: one no record names … |
| one the server has confirmed is not | `sync_status_tracker_test`: one the server has confirmed … |
| the value does not move per picture | `sync_status_tracker_test`: the status does not move as the pictures go up one by one |
| the bytes move nothing else — health, loudness, remedy, severity, the badge, `isSettled` | `sync_status_test`: and says nothing else …, and the tracker's *is said to nobody but the exit* |
| the exit question is true from the bytes alone | `sync_module_test`: a picture whose note has gone and whose bytes have not is |
| the pass still sends the oldest first and still skips a too-large one | `attachment_transfers_test`, unchanged and green over the new query |

**The browser confirmation was not run.** It needs a signed-in account on a
stack of this task's own, and this session was not permitted to create one.
Two cases are waiting for whoever does drive it: a picture whose note is
delivered and whose upload was cut must raise the confirmation, and one the
server refused as too large must not. Nothing in the automated proof
depends on it — the wiring from the predicate to `beforeunload` is `F091`'s
and is unchanged — but the end-to-end path has not been seen since.

## Documentation

- **`frontend/doc/architecture/outbox.md`** — the third exit now says what
  the question covers for a picture, that it is a bool and why, that the tab
  can ask over a settled icon with an empty badge, and that the last byte
  can be one loop tick behind. The accepted limit and its hand-off to `F094`
  are gone, and "three places it does not fire" is two.
- **`frontend/doc/architecture/sync-status.md`** — the closing-tab bullet
  carries the third case and the settled-icon consequence; "a fact this
  rests on has to reach it within one tick" gains the picture, and says why
  it is a read rather than a listener.
- **`frontend/README.md`** — the tab is held for an edit *or a picture*.
- **`doc/adr/0032-what-the-app-says-about-sync.md`** — a dated revision
  entry for 2026-09-16 and the date on `revised:`. No claim, alternative or
  rationale was edited.
- **`doc/adr/0037-web-is-a-supported-target.md`** — a dated entry saying the
  bytes its 2026-09-15 entry handed to `F094` are in the question now, and
  that r5 and the exit paragraph still say "an edit", which is the
  maintainer's wording to change.
- **`doc/adr/README.md`** — ADR-0037's row re-rendered from the frontmatter;
  it still named `F092`, which is drift from another task rather than this
  one.
- **Deliberately untouched**: `doc/prototype.md`, which says a closing tab
  is held "while work is undelivered" and is true either way, and
  `doc/toolbox.md`, because this task added no command and ran none the page
  does not already ship.

## Follow-up

- **The browser run above.** One session with an account can settle both
  cases in a few minutes.
- **`SyncModule.pendingUploadCount()` still counts a too-large picture**,
  deliberately: its reader is the sign-out dialog, where a picture that will
  never upload is still one about to be lost. If that ever reads oddly, it
  is a question about signing out, not about this predicate.

## Verified by the maintainer, 2026-09-16

On a stack of the driving session's own built from this branch (web on
9091, API on 8091), with the browser throttled to 3G so the upload took
seconds: the maintainer added a picture to a synced note and closed the
tab while the bytes were still in flight. The browser asked, "Leave site?
Changes you made may not be saved." That is the A3 confirmation the gate
above recorded as not run.
