# Result: T052

Branch `test/T052-restart-holds-up-every-command`, tip `bfe1e0bf`, one
commit on `d2f62a40`.

## Commit

```text
doc(core): say a hot restart's reconnect holds up no command, with figures

start() keeps the core's slot locked while the re-subscribe waits in
the mailbox. The task asked whether any command waits on that lock.
Measured over 20 hot restarts on the emulator while typing with sync
running: the hold is 0.16 ms median, 0.38 ms at most, and no dispatch
met it. The new isolate sends nothing before start() answers, the old
one's dispatches are past the lock, and a freed lock would answer
nothing sooner, since the mailbox serves in order. So the code stays;
the page gives the figures and the reasons, and its old sentence no
longer names the case as open.

Closes T052
```

Committed by this session on the lead's permission.

## Summary

Measured, then the bar: no `dispatch` met `start()`'s hold in any of
20 hot restarts (62 counting the runs before), so outcome 2A. No code
changed. `core/doc/architecture/bindings.md` now carries the figures,
why no command meets the lock and why freeing it answers nothing
sooner.

```yaml
20 restarts, emulator-5554, typing into a new note, the app's sync on:
  hold per restart:      median 0.16 ms, longest 0.38 ms
  dispatches meeting it: 0
  longest lock wait:     0.20 ms, start() not holding the lock
42 earlier restarts, host load about 9:
  longest hold 11.9 ms, 0 dispatches meeting it, longest wait 3.5 ms
  (start() not holding)
bar: 16 ms -> not reached -> 2A
```

## Acceptance Criteria

- **Hold and waiting commands measured on a device, figures in
  bindings.md.** A probe in `actor.rs` (removed) timed the hold per
  restart and every dispatch's lock wait, on emulator-5554, 20 hot
  restarts by `kill -USR2`, typing with sync running (40-log.md has the
  run). Figures: bindings.md, "`start()` is idempotent", the yaml block
  after "A re-subscribe holds the slot's lock". The probe could fail:
  it logs any dispatch that met the hold with `start_held_at_entry=true`
  and any wait from 50 µs; the 0 is a count, not an absence of output
  (it logged 9 waits of 54 µs to 3.5 ms outside a hold).
- **If a command waited 16 ms or longer: …** Not reached; no dispatch
  met the hold at all.
- **If none did: code unchanged, bindings.md says why.**
  `git diff --stat d2f62a40 bfe1e0bf` names `bindings.md` alone. The
  three reasons and "Freeing the lock would answer no command sooner"
  are in the same section; on d2f62a40 neither exists, and the old
  sentence at :606-613 ended in "(T052)" (`git grep -n "T052" d2f62a40
  -- core/doc` finds it there; on the tip it finds only the probe's
  "taken by" line).
- **The two-call recovery and `NotStarted` unchanged.** No source file
  changed (the diff above).
- **clippy and cargo test clean.** Not run: the plan names none for 2A,
  whose change is one doc page, and no Rust file changed.

## Changes

- `core/doc/architecture/bindings.md`
  - "`start()` is idempotent": a paragraph on how long a re-subscribe
    holds the slot's lock, the measured figures, where a longer hold
    would come from (390 ms seal step, F152's account commands), the
    three reasons no command meets the lock, and why freeing it would
    answer nothing sooner. Its trap now binds `actor.rs` as well, so
    `cairn context core/bindings/flutter/src/actor.rs` hands it over.
  - "A parked command holds no thread": the sentence that named T052
    now says why the app does not reach a dispatch on the held lock.

## Tests

- No product check: the plan lists none for 2A and no code changed.
- `cairn arch check` from the slot's root: "no findings".
- By hand on emulator-5554: the measurement above, against a stack of
  this task's own (`keepclone-t052`, port 8152), now down with its
  volume removed.

## Documentation

Updated: `core/doc/architecture/bindings.md` as above. Left alone:
`application-api.md` (its step figures are cited, not changed), and
`doc/toolbox.md` (the hot-restart row is correct; the typing pitfall is
in 40-log.md, see Noticed).

## Device check

```yaml
emulator-5554:
  build: debug APK from bfe1e0bf (the release core library rebuilt
         without the probe), installed with install -r
  account: present, made on keepclone-t052, a stack that is now down;
           the app opens on its notes list
  probe file: removed from the app's files
  network: Wi-Fi on, airplane mode off
  adb reverse: tcp:8080 tcp:8080 set again; tcp:8152 removed
stack keepclone-t052: down, volumes removed
```

## Steps the lead took over

`roady task start`, `roady task review` and the store commit: the
lead's. The repository commit: this session's, on the lead's
permission.

## Noticed

- Typing by `adb shell input text` through a hot restart raises
  Android's not-responding dialog after a few restarts, and input is
  lost from then on: a key event in flight when the isolate is swapped
  is never answered. The toolbox's hot-restart row does not say so.

## Follow-up

None. B047 builds the slot's test seam itself (plan: "builds the
slot's test seam if T052 ends in 2A").
