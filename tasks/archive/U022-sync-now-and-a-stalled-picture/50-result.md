# U022 result

## Summary

Decided by the maintainer on 2026-10-06: **A**. *Sync now* is the
person's own try and is never refused or delayed: it tries every
picture now, a stalled one included, ending its wait and keeping its
length for the schedule's retries. A picture whose download failed can
be retried from its note. The sync screen says "synced" only when what
was made here is on the server and this device has everything. No code
changed here.

## Where it is recorded

```yaml
ADR-0032: r9, r10, three alternatives, the 2026-10-06 revision and the
  table's two healthy-idle rows; built: partial
core/doc/architecture/attachments.md: under "A stalled download's
  put-off has to outlast the stall", the wait is the schedule's
doc/adr/README.md: the ADR-0032 row
```

## Tasks it produced or changed

```yaml
B114: widened; Sync now ends every picture's wait too
B149: its open question answered; a stall marks the picture and does
      not read as offline
F153: new; the sync screen's two questions, the notes with missing
      pictures, the reason and the next step, the retry from the note,
      the busy button (U020)
B166, B178: unchanged; named in F153 as the causes a retry cannot fix
```
