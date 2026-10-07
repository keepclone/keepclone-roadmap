# Plan

## Open to veto

| Default | Why | Alternative |
|---|---|---|
| Re-paste every row verbatim; ADR-0038's long `built_note` stays as it is | The maintainer set ADR-0027's `built_note` to name built parts with task ids on 2026-10-07 (`D033`); the field is a build status, not reasoning | Cut ADR-0038's `built_note` to the schema's one line: `Not built: search, the DOM shell (F099), and the Flutter shell on iOS (F037)` |
| Change ADR-0018's `built_note` only where it is false (text below) | `F100` is done; the clause misleads a reader | Also set `built: full` and drop the note, if the browser's shell is not counted as ADR-0018's gap |
| No `## Revisions` entry and no `revised` date for ADR-0018 | A `built_note` is status, not reasoning; `D033` changed two with neither | One-line Revisions entry |
| ADR-0043's row is whatever its record says when this lands | `B111` (in review) sets ADR-0043 to `built: full` and edits its row | — |

## Analysis

```yaml
doc/adr/README.md:50-94: the table; rows for 0015, 0016, 0018, 0027,
  0031, 0032, 0038-0041, 0043 differ from `cairn adr list --table`
  (each an older built_note); the prose above it is true
doc/adr/0018-records-on-the-wire.md:8-11: built_note, last clause false
cairn adr check / cairn arch check at 484bc7cb: no findings
```

## Implementation Strategy

Fix ADR-0018's `built_note`, then replace the README's table (header
through the last row) with what `cairn adr list --table` prints.

ADR-0018 `built_note`, exact replacement:

```yaml
built_note: >-
  every record is a document synced by the core — settings, labels and
  device names as maps, the note as its document (F101, F098); the
  Android shell syncs through the core (F100), the browser's shell is
  not built (F099)
```

Rejected: editing rows by hand (drifts again); cutting every
`built_note` to the missing part (reverses `D033`).

## Files to Modify

```yaml
doc/adr/0018-records-on-the-wire.md: built_note only
doc/adr/README.md: the table only
```

## Task Checklist

1. Check the assumptions below; re-take the diff on your own tree.
2. Edit ADR-0018's `built_note`.
3. Re-paste the table from `cairn adr list --table`.
4. Run the checks under Definition of done.

## Boundaries

- No record's prose, rationale, edges, `built` or `revised` changes;
  only ADR-0018's `built_note`.
- The README's prose outside the table stays.
- ADR-0043's frontmatter is `B111`'s.
- `D026` edits ADR-0028's prose (its row does not change) and `D027`
  edits `doc/adr/00-RULES.md`: no shared file. Land this last of the
  three, and after `B111` if `B111` is accepted first, so the paste
  carries every record's latest note.
- No history narration in the new `built_note`.

## Definition of done

Checks: `cairn adr check`, `cairn arch check`,
`cairn context doc/adr/README.md`, a diff of the README's rows against
`cairn adr list --table`.

Assumptions about the tree:

- The README's table is the only block of `|` rows in the file.
- `F100` is done and no `F099` code exists (no browser shell).
- ADR-0028's row already matches its record.

## Risks

- A record edited by another task after this lands re-drifts its
  row; that task owns its row.
