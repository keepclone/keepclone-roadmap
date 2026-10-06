# Log

## Assumptions

- `F098` and `F127` are done, and the Android copy banner and review
  screen exist: held (`roady task path` puts both in `archive/`; both
  Dart files are in `mobile/lib/sync/`).
- No accepted record other than the three gives the Dart client as its
  status: held (`git grep -n "Dart client" -- doc/adr` on the base names
  only ADR-0020, ADR-0027, ADR-0038 and ADR-0041; ADR-0038's six hits
  are reasoning and provenance).

## Beyond Files to Modify

- `doc/adr/README.md`'s row for ADR-0027 said "no shell shows its
  notice yet", false since `F127`; it now says what the new
  `built_note` says.

## Executed with D032

One commit for both in this repository; the ADR-0020 sentence removed
here sits in the Revisions entry D032 adds an entry above.

## Review round 1

- ADR-0027's `built_note` credited `F127` with the core's notice; the
  core's copy and notice came with `F098` (`git log -S "pub struct
  ForkNotice"` gives 98c78d79, Closes F098), and `F127` built the
  Android review (d04fe2ba touches only `mobile/` and ADR-0027). The
  decided text named the wrong task, which the preparer proposed; the
  ids are corrected and the rest of the wording kept.
