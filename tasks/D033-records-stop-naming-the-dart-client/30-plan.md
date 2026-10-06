# Plan

## Analysis

```yaml
doc/adr/0027-fork-detection-and-resolution.md:7-11 built_note names
  "the Dart client's gate and keep-both"
doc/adr/0041-note-payloads-are-padded.md:7-10 built_note ends "the
  Dart client pads nothing (ADR-0038)"
doc/adr/0020-key-management.md:313-319 the 2026-09-16 Revisions entry
  ends with the *Library* sentence
other "Dart client" hits in doc/adr: ADR-0038:48, 83, 89, 414, 516,
  524 — reasoning and provenance about the replaced client
```

## Implementation Strategy

Replace the two `built_note` values with the decided text
(`10-description.md`). Delete the last sentence of the 2026-09-16
entry. A status edit: no Revisions entry and no `revised` date for
ADR-0027 or ADR-0041 (`00-RULES.md`, and the maintainer's 2026-09-23
ruling). ADR-0020's `revised` date comes from `D032`'s reasoning
change, not from this edit.

## Files to Modify

```yaml
doc/adr/0027-fork-detection-and-resolution.md: built_note
doc/adr/0041-note-payloads-are-padded.md: built_note
doc/adr/0020-key-management.md: one sentence of the 2026-09-16 entry
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Edit the two `built_note` values.
3. Delete the sentence.
4. With `D032`: run the product checks; one commit for both.

## Boundaries

- `built` stays `partial` on ADR-0027 and `full` on ADR-0041.
- Nothing else in either record changes: their prose, claims and
  Revisions stay.
- ADR-0038's "Dart client" sentences are reasoning and provenance about
  the replaced client, and stay; the result names each.

## Definition of done

Product checks:

```bash
cairn adr check
git grep -n "Dart client" -- doc/adr
```

Assumptions about the tree:

- `F098` and `F127` are done (both in `archive/`), and
  `mobile/lib/sync/widgets/copy_notice_banner.dart` and
  `mobile/lib/sync/copy_review_screen.dart` exist.
- No accepted record other than these three gives the Dart client as
  its status.

## Risks

- `built_note` wording that reads as a status of a task rather than of
  the code; the decided text names code and the task that built it, as
  the field's other values do.
