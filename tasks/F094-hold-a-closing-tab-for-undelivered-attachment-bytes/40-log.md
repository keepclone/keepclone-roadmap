# Log: F094

## Baseline, before the first edit

```yaml
cairn arch check:   no findings
cairn adr check:    no findings
roady task check:   no findings
the gate's greps:   silent, except outbox.md:213 naming F094 as the
                    task that carries the fix -- which is the line this
                    task removes
```

## A dead forwarder was not dead: three tests drive the mark through it

Moving `_nextUpload` onto `deliverableUploads()` left
`BlobService.tooLargeUploads()` with no caller in `lib/`, so it came out —
and `blob_service_test.dart` stopped compiling. Those three tests are
about the refusal being **durable**: one of them builds a second service
over the same store, which is what a restart is, and reads the mark back
through it. Pointing them at `BlobStore` would have moved the assertion
off the surface they are about. The forwarder is back, documented as the
read beside `retryTooLarge`, which is the write.

## The ADR index row for ADR-0037 was already stale

It still named `F092` as unfinished where `built_note` no longer does —
drift from another task, not this one. The plan named the file for a
re-render, so the row was re-rendered from the frontmatter
(`cairn adr list --table`); nothing else in `doc/adr/README.md` moved.

## The browser confirmation (A3) was not run

It needs a signed-in account against a stack of this task's own, and this
session was told not to create one. The VM proof stands on its own and
the case is written down for the maintainer to drive: attach a picture
online, cut the upload, close the tab, expect the browser's confirmation;
and a picture the server refused as too large, expect none.
