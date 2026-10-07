# Log — D037

Executed 2026-10-07 under the v2.1 lead, on branch
`doc/D037-take-a-usb-phone-offline` cut from main `22ac5e0a`.

## Assumptions

- `svc wifi`, `svc data` and `adb reverse` appear in `doc/toolbox.md`
  only in that bullet: held. At `22ac5e0a`, `svc` appears nowhere under
  `doc/`, and `adb reverse` only at toolbox lines 1172-1173, inside the
  bullet.
- No other page under `doc/` or `mobile/doc/` says how a device goes
  offline: held. A search for "airplane", "go offline", "goes offline"
  and the radio commands across `doc/`, `mobile/doc/` and `mobile/tool/`
  found only a design note's unrelated sentence.

## The emulator was already joined at 10.0.2.2

The brief expected the emulator on the reverse, to be joined again at
`10.0.2.2`. It was not: `/proc/net/tcp` showed the app (uid 10216,
`dev.keepclone.keepclone`) holding an open connection to
`0202000A:1F90`, which is `10.0.2.2:8080`, and the phone-checks page
records the golden path account on the emulator at
`http://10.0.2.2:8080`. So no sign-out and no join was needed, and the
account never left the device.

## The run

Release build of main `80e25787` on `emulator-5554`, Sync screen open.

| State | Sync screen | `/proc/net/tcp` |
|---|---|---|
| radios on | "Everything is synced", "Syncing now" | app connected to 10.0.2.2:8080 |
| `svc wifi disable`, `svc data disable` | at once: "Offline. Your changes are saved on this device.", "Next sync in 4s" | empty |
| Sync now, offline | the same offline sentence | empty |
| a note added offline, about 40 s later | offline sentence, "Changes made here have not reached the server yet.", "Nothing has come in since 1 minute ago…" | empty |
| radios on (script), about 15 s later | "Everything is synced", "Nothing is waiting to go out." | app connected to 10.0.2.2:8080 again |

The radios do cut `10.0.2.2` on the emulator, so the plan's emulator
half stands unchanged. adb stayed up throughout.

The note added offline ("D037offline") was moved to the trash
afterwards, so the account's list is as it was; the note sits in its
trash until it is emptied.

## What the run could not show

"Pulls nothing" was shown by the connection being gone and the app
saying nothing had come in, not by a change made elsewhere being held
back:
no second device on the golden path account was available to the run
(the phone is not to be touched). The phone step in the result covers
a remote change.

Veto row 4 (radios off on a device joined at `127.0.0.1`) was skipped:
the emulator was not on the reverse, and putting it there costs a
sign-out and a join, more than the one extra step the row allows.

## Harness

`enable` is refused in a command, so the radios went back on through
a script in the scratchpad (`svc wifi enable`, `svc data enable`), as
the brief said. No other refusal.

Lead, review round 1: exit accept, 0 findings, no RFC; the reviewer ran the recipe on the emulator and probed the reverse with nc. Nits: "over the USB cable" fits a phone only; phone step 5 lacks the adb -s shell prefix; phone step 2 could name the emulator as the second device.
Lead: rebased onto main eeff67e3 (clean, editor files only since 22ac5e0a): tip ae5d984f; cairn arch check re-run, no findings.
