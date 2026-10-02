# Download pictures even while many uploads are waiting

# Abstract

Each picture sync sends every waiting upload before any download and
starts with the uploads again next time, so a device with more uploads
waiting than one round carries (pictures attached offline, a slow link)
brings down no picture from other devices until they are all up. Worse,
an upload that loses its connection ends the round before any download
and is tried first again, so on a link where that picture never gets up,
no picture from another device ever arrives and the person sees
placeholders. This second case is read from the code, not run.

# Context

Found in `F150`'s execution (its `50-result.md`, "Findings to file",
`uploads_starve_downloads`). Read on `feat/F150-park-the-transfer-pass`.

```yaml
core/crates/keepclone-sync/src/transfer.rs (F150):
  1-3      "the free, then the uploads, then the downloads"
  83       TRANSFER_BUDGET_MILLIS = 30_000
  346-365  next_call: the next owed upload, and only when none is left,
           the next download
  546-558  after_upload: the budget spent ends the pass Completed, "the
           downloads left for a later pass"
  573-579  record_upload: BlobExchange::Ended and BodyLost end the pass
           (AfterUpload::Ended), before any download
core/doc/architecture/attachments.md (F150) 341-352: "leaves the rest
  to the next pass, in the same order: uploads first, since they are
  the only copy"
at d4517683: transfer.rs:68 TRANSFER_BUDGET_MILLIS = 2_000, the same
  order: the backlog delay is older than F150, which lengthened the
  budget; the blocking upload is older too
```

Uploads first is argued: an upload is the only copy there is. What the
order does not weigh is a download the person is looking at: another
device's picture in a note they opened stays a placeholder.

## Open questions

- The shape: after an upload that ends in `Unreachable`, go on to the
  downloads (a GET may still work where a PUT stalled), give downloads a
  share of the budget, or alternate.
- Whether a download a view is showing should jump the queue (`F150`'s
  download order already puts an updated note's first).
- Does ADR-0014 §7's order take a revision entry?

# Goal

An upload backlog, or one upload that keeps failing, does not keep the
pictures other devices stored from coming down, and an upload is still
never dropped or starved in turn.

# Acceptance Criteria

- A core test: a pass whose first upload ends `Unreachable` and which
  owes a download still makes the download (or the next pass does, by
  the chosen rule). Red on F150's tip.
- A core test: with more uploads than one budget carries, a download is
  made within a bounded number of passes.
- `core/doc/architecture/attachments.md`'s budget paragraph states the
  order; ADR-0014 carries a revision entry if §7 changes.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `F150`'s `50-result.md`, "Findings to file"
  (`uploads_starve_downloads`)
- `core/crates/keepclone-sync/src/transfer.rs:1-3, 83, 346-365,
  546-579` (on F150's branch); `transfer.rs:68` at d4517683
- `core/doc/architecture/attachments.md:341-352` (on F150's branch)
- Depends on `F150`: the stepped pass and its 30 s budget
