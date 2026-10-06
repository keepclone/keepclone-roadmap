# Result

## Commit

`30b3ae7f`, shared with `D032`; its message is in `D032`'s result.

## Summary

ADR-0027's and ADR-0041's `built_note` say what the core and the
shells build, with no Dart client in them. ADR-0020's 2026-09-16
Revisions entry no longer ends on the *Library* status sentence. The
index row for ADR-0027 now agrees with its `built_note`.

## Acceptance Criteria

- **`built_note` values read as decided, `built` matches.** `git diff
  b9304ba4 30b3ae7f -- doc/adr/0027-fork-detection-and-resolution.md
  doc/adr/0041-note-payloads-are-padded.md`: each changes its
  `built_note` to the decided text and nothing else; `built` stays
  `partial` and `full`.
- **The 2026-09-16 entry loses the sentence and keeps the rest.** The
  same diff on ADR-0020: the entry's last sentence is gone, its first
  four lines unchanged.
- **No Revisions line for a status edit.** ADR-0027's and ADR-0041's
  `revised` and `## Revisions` are untouched; ADR-0020's new entry and
  date are `D032`'s reasoning change.
- **`git grep -n "Dart client" -- doc/adr`.** On `main`: ADR-0020:318,
  ADR-0027:9, ADR-0041:10 and six in ADR-0038. On the change: the six in
  ADR-0038 alone — :48, :83, :89, :414 and :516 are its reasoning about
  the client it replaced, :524 says where the vectors came from.
- **`cairn adr check` is clean.** `no findings`.

## Changes

```yaml
doc/adr/0027-fork-detection-and-resolution.md: built_note
doc/adr/0041-note-payloads-are-padded.md: built_note
doc/adr/0020-key-management.md: one sentence of the 2026-09-16 entry
doc/adr/README.md: ADR-0027's row said no shell shows the notice
```

## Tests

`cairn adr check`, `cairn arch check`: no findings.

## Documentation

ADR-0038's "Dart client" sentences stay, as above.

## Follow-up

None.
