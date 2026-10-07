# Result — D037

## Commit

Committed on `doc/D037-take-a-usb-phone-offline` as `b20894d8 (rebased by the lead onto main eeff67e3 as ae5d984f)`, from
main `22ac5e0a`, with the lead's pass of the maintainer's permission:

```text
doc(mobile): say a device check goes offline by its radios, not the reverse

The toolbox said removing adb reverse takes a device offline. It does
not cut a connection the app already holds: a phone meant to be
offline went on pulling. The radios are the switch, and only for a
device joined at its network address. Run on the emulator at 10.0.2.2:
the app read Offline at once and synced again with the radios back.

Closes D037
```

Steps the lead's brief took over: the branch (cut from `22ac5e0a`),
the commit, and every board command — `roady task start` and
`roady task review` were not run; the task stays in-progress for the
lead to move.

## Summary

`doc/toolbox.md`, "Driving the emulator by hand": the bullet
"Offline means removing the reverse" is replaced, in place, by the
recipe. The address a device joined at decides the switch; on the
reverse the radios do nothing and a removed reverse leaves the open
connection syncing; so a device a check takes offline joins at its
network address (`10.0.2.2`, the host's LAN address), and
`svc wifi`/`svc data` `disable` and `enable` are the switch, with adb up
over USB. It names what the Sync screen reads in each state, and warns
off `adb reconnect`. Nothing else in the section moved.

## Acceptance Criteria

- **One place says how to take a device offline, for the emulator and a
  phone on USB, with why the reverse is not enough and why the radios
  do nothing on the reverse.** `doc/toolbox.md:1171-1188`. A search
  for `svc wifi` and `svc data` under `doc/` finds those lines only;
  at `22ac5e0a` it finds nothing, and the bullet there said the
  opposite (remove the reverse).
- **Run once on the emulator joined at 10.0.2.2 with an app already
  syncing; the offline sentence, nothing pulled until the radios are
  back.** Done; frames in `artifacts-22ac5e0a/`:
  - `D037-02-online.png`: "Everything is synced", "Syncing now"; the
    app held a connection to `10.0.2.2:8080`.
  - `D037-03-off-at-once.png`: right after `svc wifi disable` and
    `svc data disable`, "Offline. Your changes are saved on this
    device."; no TCP connection left on the emulator.
  - `D037-07-off-waiting.png`: about 40 s later, after Sync now and a
    note added offline: the same sentence, "Changes made here have not
    reached the server yet.", "Nothing has come in since 1 minute
    ago…"; still no connection.
  - `D037-08-on-again.png`: about 15 s after the radios came back,
    "Everything is synced", "Nothing is waiting to go out."; the
    connection to `10.0.2.2:8080` was back.
  The pull half rests on the connection being gone; no second device on
  the account could make a change to hold back (see the phone step).
- **The toolbox row carries it.** The recipe is the bullet itself, in
  the toolbox's by-hand device section.

## Changes

- `doc/toolbox.md` — the offline bullet of "Driving the emulator by
  hand", rewritten from the run.

## Tests

- `cairn arch check`: no findings.
- `cairn context doc/toolbox.md`: no slice, no binding record, no trap;
  the open tasks it lists include D039 (same section, adds bullets) and
  none that this bullet contradicts.
- The pre-commit hook: no findings.
- No product check covers a doc page; the run above is the check.

## Device check

Emulator: done, above. The emulator was already joined at
`http://10.0.2.2:8080` on the golden path account, so it was never
signed out. Left with that account, Wi-Fi and data on, and
`adb reverse tcp:8080 tcp:8080` in place. The note added offline was
moved to the trash afterwards.

Phone step, for the maintainer's next phone batch (Galaxy S23):

1. Sign out on the phone, and join the golden path account again at
   `http://<host LAN address>:8080` with its recovery kit.
2. With the Sync screen reading "Everything is synced", on a second
   device on the same account make a change, and check the phone pulls
   it.
3. `adb -s <serial> shell svc wifi disable`, then
   `adb -s <serial> shell svc data disable`. Expect "Offline. Your
   changes are saved on this device." within seconds.
4. On the second device make another change. Wait a minute. Expect the
   phone not to show it.
5. `svc wifi enable` and `svc data enable` on the phone. Expect the
   change to arrive and "Everything is synced".
6. Join the phone back at `http://127.0.0.1:8080` if later checks need
   the reverse.

## Documentation

The bullet only. The emulator row, the release and debug build rows and
the golden path row were left as they are: their address sentences
agree with the recipe.

## Follow-up

None.
