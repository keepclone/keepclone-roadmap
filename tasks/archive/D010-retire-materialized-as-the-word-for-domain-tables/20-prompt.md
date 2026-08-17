# Execution Prompt

Read `10-description.md` first — it carries the rule, and the rule is the
whole task. This is a comments-and-prose sweep: no identifier renames, no
behaviour change.

Find the occurrences with:

```bash
grep -rn "materiali" doc/*.md doc/adr/*.md frontend/lib frontend/doc
```

Judge each against the rule. In practice most sites in
`frontend/lib/notes/` and `frontend/lib/sync/` are the outbound direction
(a repository writing its own rows, or `SnapshotQueue` reading them to
assemble a payload) and become "domain tables" or the named rows. The
inbound apply path keeps the word.

Skip entirely: `doc/roadmap/tasks/**` (history), `## Revisions` sections in
ADRs (history), and `doc/adr/0001-server-never-reads-note-content.md` (a
different, correct sense).

Where an ADR outside its Revisions section uses the word for the client's
own tables, correct the wording and nothing else — no decision content
moves. D003 is the precedent for sweeping ADR prose.

Add the direction sentence to `frontend/doc/architecture.md`: the domain
tables are primary, a snapshot is assembled from them at flush time, and
the client keeps no local change log — history is server-side per
ADR-0016. Put it where that document introduces the sync layer, so the
next reader meets it before the vocabulary.

Then run `fvm flutter analyze` and `fvm flutter test`; both must be clean,
which is the proof the sweep stayed in comments.
