# U020 result

## Summary

Decided by the maintainer on 2026-10-06: the core stays as built. *Sync
now* skips the wait for the next sync, and its button shows busy while
the status reports activity (uploading or downloading), so a tap rarely
joins a running pass. A tap that does is served by that pass; an edit
typed after its seal goes on the next pass, 5 s on, and the screen says
it waits. No code changed here.

## Where it is recorded

```yaml
ADR-0032: r10, two alternatives ("one more sync after", "a network
  change ends the waits"), the 2026-10-06 revision; built: partial
core/doc/architecture/application-api.md: the coalesced press is served
  by the running pass alone, and why the window stays small
doc/adr/README.md: the ADR-0032 row
```

## Tasks it produced

```yaml
F153: builds the busy button, with the sync screen's two questions
```
