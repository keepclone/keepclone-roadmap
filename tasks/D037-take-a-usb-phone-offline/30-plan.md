# Plan — D037

Prepared 2026-10-07 at main `484bc7cb`, under the v2.1 lead.

## Open to veto

| # | Default | Why | Alternative |
|---|---------|-----|-------------|
| 1 | Rewrite the "Offline means removing the reverse" bullet in "Driving the emulator by hand", in place | It is the page of by-hand device facts and already covers a phone (`-s <serial>`); the bullet is the wrong statement to replace | A new page under `mobile/doc/` with a link from the toolbox |
| 2 | An offline step needs a device joined by a network address (`10.0.2.2`, the host's LAN address); on the reverse the bullet says there is no clean switch | A removed reverse leaves an open connection syncing; a force-stop restarts the screen under check | Name "remove the reverse, then force-stop" as a second recipe, with its cost |
| 3 | Proven on the emulator joined at `10.0.2.2`; the phone run is a phone step in the result | The executor has no phone; lead practice: no task waits at review for a device | Hold review for the maintainer's phone batch |
| 4 | Show the reverse's failure on the emulator only if it costs one extra step (radios off on a device joined at `127.0.0.1`) | The claim is observed twice already (`T071`, the 2026-09-27 batch); the new recipe is what needs proof | Require it |

## Analysis

```yaml
doc/toolbox.md at 484bc7cb, "Driving the emulator by hand" (1021-1051):
  1032-1036 "Offline means removing the reverse. The app reaches the
    stack through adb reverse tcp:8080 tcp:8080, which switching Wi-Fi
    and data off does not cut. Remove it with adb reverse --remove
    tcp:8080 and put it back afterwards; a connection the app already
    holds can go on syncing for a while."
  974-1019 the emulator row (D034's) names 10.0.2.2 as the emulator's
    route; 1053-1090 the golden path row: --server-url is the address
    as the device spells it, 10.0.2.2 or the host's LAN address
docker-compose.yml:59-60: the API binds ${BACKEND_PORT:-8080} on every
  interface, so a LAN address reaches it
mobile/lib/sync/sync_words.dart:274: "Offline. Your changes are saved
  on this device."
the server address is fixed when a device joins (connect screen); no
  screen changes it, so moving a device off the reverse means signing
  out and joining again with the recovery kit
```

## Implementation strategy

Replace the one bullet with a short recipe, three claims:

- **Which address decides the switch.** On `127.0.0.1` through `adb
  reverse`, adb carries the traffic over USB: the radios do nothing,
  and removing the reverse cuts new connections but not the one the
  app holds, which keeps syncing (the 2026-09-27 batch).
- **The recipe.** A device that a check takes offline is joined at
  its network address: `10.0.2.2` on the emulator, the host's LAN
  address on a phone. Offline is `svc wifi disable` and `svc data
  disable`; online again is the same with `enable`. adb stays up over
  USB throughout.
- **Do not** `adb reconnect` to drop a connection: it took the phone
  off adb entirely (the 2026-09-27 batch).

The spelling is what the executor's run showed. If the radios do not
cut an emulator joined at `10.0.2.2`, the bullet says what did, from
the run, and the result says the emulator's half changed.

## Files to modify

- `doc/toolbox.md` — that one bullet.

## Task checklist

1. Check the assumptions below against the tree.
2. On `emulator-5554`, with the app joined at `http://10.0.2.2:8080`
   and syncing: radios off; the app reads the offline sentence; a
   change made on another device (or by the live tests' account, as
   the brief allows) is not pulled; radios on; it is pulled. Keep a
   frame of each state under the task's `artifacts-<sha>/`.
3. Optional (veto row 4): the same radios-off on a device joined at
   `127.0.0.1` through the reverse, which stays online.
4. Rewrite the bullet; `cairn arch check`; `cairn context
   doc/toolbox.md`.
5. The result: under "## Device check", the phone step: the S23 joined
   at the host's LAN address, radios off and on, the same two
   readings.

## Boundaries

- **That bullet only.** The other bullets of "Driving the emulator by
  hand" stay; `D039` adds keyboard and cold-boot facts to the same
  section, so do not reorder or retitle it.
- Not the emulator row (`D034`), not the release or debug APK rows
  (`D021`), not the golden path row: their address sentences already
  agree with the recipe.
- No `mobile/` code changes; an offline sentence that reads wrong is a
  finding to file.
- **The emulator is shared.** Joining it at `10.0.2.2` signs it out of
  the lead's account on `127.0.0.1`. Do it only as the brief allows,
  and leave it as the brief says: its account joined again, network
  on, `adb reverse` back.
- No phone is driven: phone steps are the maintainer's.

## Definition of done

Checks the paths imply:

- the recipe, run once on the emulator (step 2)
- `cairn arch check`
- `cairn context doc/toolbox.md`

Assumptions about the tree, to check before the first edit:

- `svc wifi`, `svc data` and `adb reverse` appear in `doc/toolbox.md`
  only in that bullet
- no other page under `doc/` or `mobile/doc/` says how a device goes
  offline

## Risks

- The lead's harness has refused the word `enable` in a command; the
  lead's own practice switches the radios on through a script. If the
  executor is refused, that is friction to file, and the doc still
  says `svc wifi enable` for the person who types it.
- The emulator may keep a route to `10.0.2.2` with both radios off
  (it is the emulator's own virtual network). The run in step 2 shows
  it; see the strategy for what the bullet then says.
- A sync pass already in flight at the switch can still finish; read
  the screen after a full sync interval, not at once.
