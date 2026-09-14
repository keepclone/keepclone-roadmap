# Log — B034

## Baseline, on the untouched tree

```yaml
branch: fix/B034-systemic-banner-names-its-own-remedy, cut from main at fbf6c82
analyze: "No issues found!"
test: "+2578: All tests passed!"
grep_sentenceFor_in_banner: "47: 'note. ${sentenceFor(status, DateTime.now())}'"
grep_systemicRemedy_in_text: nothing
grep_RecordKind_in_banner_and_text: nothing
git_status_must_not_touch: nothing
```

The first two gate lines already contradict nothing: the sentenceFor hit is
the one this task removes.

A lib edit landed while the baseline suite was still loading test files. It
was copied aside and the file restored before any file failed to compile
(the output has no compile error), so the baseline above is the untouched
tree's.

## Where the work went past the plan's wording

```yaml
one_result_not_one_predicate: >-
  The plan asked severity and the systemic remedy to share a predicate.
  _severityOf is gone instead: _systemicRows picks the rows out once and
  severity is "update required or any of them", so there is one list, not
  two filters that happen to call the same function. Behaviour is the
  same; severityOf is now asked of every row rather than until the first
  systemic one, which is a registry lookup per row.
statusOf_gained_severityOf: >-
  "Two statuses that differ only in systemic remedy are not equal" is not
  reachable through `from` with the shipped table: rows are part of the
  value, and the same rows give the same remedy. Under a registry that
  also calls notes systemic, a settings conflict beside a refused note
  keeps severity, remedy and loudness and changes only the systemic
  remedy. statusOf takes an optional severityOf, defaulting to the table.
banner_test_helper: >-
  The plan wanted the existing widget cases unedited. quarantineAVersion
  gained optional seq, recordId and errorType; their defaults write the
  row it wrote before, so no existing call or assertion changed.
```

## The tests were made to fail once each

Two mutations of `from` and one of the banner, each reverted by copying
the saved file back: systemicRemedy fed the status-wide inputs (7 new
tests fail), the local-severity guard removed (3 fail), the banner put
back on sentenceFor (both new widget tests fail). The stale case is not
caught by a domain mutation, and cannot be: it is the text function's
lack of an isStale branch, pinned by the text test.
