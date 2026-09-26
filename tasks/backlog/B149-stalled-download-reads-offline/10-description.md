# Say a stalled picture download as a stall, not as the device offline

# Abstract

`B144` bounds each phase of a request. A picture download whose headers
arrive and whose body then stalls past its bound is `AfterHeaders`,
which the engine turns into `BlobExchange::BodyLost`. It puts that
picture off, and ends the pass `Unreachable`. The status then says the
device is offline, `last_attempt_failed`, health `Blocked`, although
the server answered. The old client classified a stalled body the same
way. So this is not a regression; it is a status that says something
false.

# Context

Found in `B144`'s execution, 2026-09-26 (its Follow-up; `B144` is at
review).

```yaml
path:
  core/crates/keepclone-sync/src/ports.rs: Unreachable is BeforeHeaders
    or AfterHeaders
  core/crates/keepclone-sync/src/http.rs: AfterHeaders becomes
    BlobExchange::BodyLost for a blob call
  core/crates/keepclone-sync/src/transfer.rs: BodyLost on a GET puts the
    address off (FIRST_STALL_WAIT_MILLIS, doubling) and the pass ends
    Unreachable
status: an Unreachable ending sets is_offline and last_attempt_failed;
  health Blocked, calm until the 24 h window (ADR-0032 section 2)
why_not_fixed_there: no outcome says "a picture stalled" without a
  message change, which B144's boundaries excluded
```

What the person sees today, online, with one picture whose body the
server stops sending: the crossed-out cloud and "Offline …", while notes
sync normally on the record pass. Once the stall's put-off holds, later
passes skip that picture. The next pass that reaches the server then
clears the offline reading, so the false state lasts about one cadence
per stall. That is a guess from the put-off, not measured.

## Open questions

- Does a stall need to reach health at all? A picture that cannot come
  down is the picture's to say (its tile, its viewer), as ADR-0032's
  2026-09-14 revision decided for a picture too large. One option is a
  transfer ending that sets neither `is_offline` nor
  `last_attempt_failed` and marks the picture stalled. The other is a
  new cause on the blocked axis with its own sentence.
- A stalled upload (`BodyLost` on a PUT) also ends `Unreachable`. Is
  it the same question? The upload's server may not have answered at
  all.

# Goal

A picture download that stalls after the server answered no longer
reads as this device being offline. The status and the sync screen
say what happened, in whichever place ADR-0032 decides.

# Acceptance Criteria

- The maintainer has chosen where a stall is said, and ADR-0032 has a
  revision entry if its table changes.
- A core test: a transfer pass whose only download stalls after the
  headers ends with the new outcome, and the status reads neither
  offline nor failed.
- If the shell gains a sentence or a mark, a widget test pins it.
- `core/doc/architecture/sync.md`'s bounds trap and
  `core/doc/architecture/attachments.md`'s download answers say how a
  stall is reported.
- The core and mobile gates are clean; the bindings are regenerated if
  the message changed.

# Evidence

- `B144`'s `50-result.md`, Follow-up; its `30-plan.md` (the timeout is
  Unreachable, as the old client classified it)
- `core/crates/keepclone-sync/src/ports.rs`, `http.rs`, `transfer.rs`
  (at B144's tip)
- `doc/adr/0032-what-the-app-says-about-sync.md`: section 1, section 2,
  and the Revisions entry of 2026-09-14 (a picture's trouble is the
  picture's to say)
- Depends on `B144`: the stall outcome exists only once it lands
