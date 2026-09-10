# Log

## Baseline, before the first edit

The plan's done gate, run on `feat/F069-attachment-pipeline` cut from `main`
at `987da1e`:

```text
fvm flutter analyze            No issues found! (ran in 4.2s)
fvm dart format .              Formatted 315 files (0 changed)
fvm flutter test               All tests passed! (1991)
cairn arch check               no findings

grep plaintextHash …           the two files do not exist yet
grep BlobEnvelope|Service|Store in notes/, core/    nothing
grep blobsNotYetStored …       nothing
grep path_provider in sync/    nothing
grep '^## The blob envelope'   nothing
```

Each of the five greps names something only this change can create, so an
empty baseline is what makes a non-empty result at the end mean something.

## `main` moved while the branch was open

The branch was cut from `main` at `987da1e`; another session landed
`34d1a36` (the backend's storage figures) on `main` partway through, and it
touches `doc/architecture/wire-contract.md` — the one file this task also
edits. Fast-forwarded onto it and re-applied the paragraph on top, so the
branch is a clean descendant and the maintainer's merge is a fast-forward.
Nothing else overlapped; the frontend suite was re-run afterwards.

## What the plan said and what was built instead

**The blob bound is on the phase that carries the bytes, not on the body.**
The plan named one new constant, `blobBodyTimeout`, "the body bound", against
the existing 20 s being sized for a pull page. That reading is wrong for an
upload: `Client.send` completes when the response *headers* arrive, so a
request body is written inside the **headers** bound — 10 s — and a 10 MiB
upload would have been cut off there while the new constant sat on a
one-line ack. So the constant exists as planned and is applied to the
headers phase for a `PUT` and the body phase for a `GET`, with the other
phase left at its default so a dead route on a download is still a fact in
seconds. Written up as a trap on `sync-scheduler.md`, beside the existing
two-bounds one, because the next person to add a large-body call will read
that page and reach the same wrong conclusion otherwise.

**`main.dart` hands down the port, and `app.dart` builds the store.** The
plan gave `main.dart` "the blob directory, and `FileBlobBytes` over it" and
`app.dart` "passes it through". Building the whole `BlobStore` in
`main.dart` would have put one repository there while `SyncRepository` and
`QuarantineRepository` are built in `app.dart`; the port goes down and the
store is assembled beside its siblings.

**`storeAttached` and `storeFetched` rather than one `put`.** A downloaded
blob is on the server by definition, so inserting it with a null
`uploadedAt` would have queued a round trip to prove what the download
already proved. The difference between the two calls is exactly the pin.

## Judgement calls worth knowing about

**A blob row whose bytes are gone is logged, not dropped.** The ordering
makes it unreachable from this code, so if it happens something outside
removed the file. Forgetting the row would drop the account's only record
that the blob was ever here, so the pass says so loudly and moves on — which
does mean a device in that state logs severe on every flush.

**`FileBlobBytes` refuses a name that is not 64 lowercase hex.** Not in the
plan. An address arrives from a note record, which is another device's
content, so without it a hash of `../keepclone.sqlite` would be a path
rather than a refusal. One regex, at the layer the harm would land on.

**`scope-and-limits.md` was corrected outside the plan's file list.** It
said "Attachments are designed and unbuilt", which this change makes false.
Left alone it would have been a confidently wrong doc from the moment this
landed.

## What was deliberately not done

`ADR-0028`'s 2026-09-10 revision still says `blobs-not-yet-stored` lands
with F069. It does not, and the task's description says why. The record is
untouched: correcting another decision's revision history is not this
task's, and the Boundaries kept the hold itself out.
