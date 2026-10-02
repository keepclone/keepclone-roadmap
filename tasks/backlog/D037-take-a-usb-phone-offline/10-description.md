# Say how a device check takes a phone on USB offline: its radios, not adb reverse

# Abstract

Device checks take a phone on USB "offline" by removing
`adb reverse`. That refuses new connections, but the app's kept-alive
connection goes on syncing: in the 2026-09-27 phone batch the phone
pulled a trash and a purge and said "Everything is synced" while it
was meant to be offline. The emulator's recipe switches the radios off
(`svc wifi disable`, `svc data disable`); nothing in the repository
says the same for a phone, nor that the radios only cut a phone that
reaches the stack by the host's LAN address, since the reverse runs
over USB.

# Context

Found in the lead's phone batch of 2026-09-27, at dcb097b.
A Galaxy S23 reached the host's stack as `http://127.0.0.1:8080`
through `adb reverse tcp:8080 tcp:8080`.

```yaml
seen:
  B145 step 9: reverse removed, the app said "Offline. Your changes
    are saved on this device." - the check held
  F148 step 5's variant: reverse removed with a connection already
    open; the phone kept pulling and said "Everything is synced"
  likely difference: whether a connection was already open (inferred,
    not proven)
the emulator's recipe (the same batch, emulator-5554):
  offline = svc wifi and svc data switched off
what is in the repository (ff4cfbc8):
  no page names svc wifi, svc data or adb reverse; doc/toolbox.md's
  golden path row (around 960-1000) names the addresses a device
  spells, not how to take it offline
  device-check steps live in task results and the lead's check pages,
  outside the repository
side effect met: cutting the open connection with
  adb -s <serial> reconnect dropped the phone off adb entirely
```

The radios are only the switch when the app reaches the stack over
the network. Through `adb reverse`, `127.0.0.1:8080` is carried over
USB by adb, and switching Wi-Fi and data off does not touch it. So a
phone meant to go offline in a check has to be joined by the host's
LAN address (the toolbox row already names it), with the radios as
the switch while adb stays up over USB. That pairing — LAN address,
then radios — is what the recipe has to say; `svc wifi disable`
alone on a phone still on the reverse would read as offline and not
be.

## Neighbours

- `D021` (the debug APK row, the bindings check) and `D034` (the
  emulator row's probe) were read: both limit themselves to their own
  rows ("No other row changes"), and neither is about going offline.
- `T101`: F148's step 5 recipe, which needs this to run at all.

## Open questions

- Where the recipe goes: a paragraph in the toolbox's golden path row
  (the one row about devices and their addresses), or a by-hand device
  checks page under `mobile/doc/`. The repository has no page for
  by-hand device steps yet.
- Whether a phone on the reverse can be taken offline at all without
  dropping the kept connection (removing the reverse and then
  force-stopping the app is one way, but it restarts the app the check
  is looking at), or whether an offline step simply requires the LAN
  address.

# Goal

A device check that takes a phone or emulator offline does it by the
device's radios, and the repository says so where the next person
writing or running such a check will look.

# Acceptance Criteria

- One place in the repository says how to take a device offline for a
  check, for the emulator and for a phone on USB: `svc wifi disable`
  and `svc data disable` (and back on), on a phone that reaches the
  stack by the host's LAN address; with why removing `adb reverse` is
  not enough, and why the radios do nothing to a phone on the reverse.
- The recipe is run once on a phone on USB with an app already
  syncing; the app reads "Offline. Your changes are saved on this
  device." and pulls nothing until the radios are back.
- `doc/toolbox.md`'s row carries it, or links to where it lives.

# Evidence

- The phone batch at dcb097b (a debug build of main, Galaxy S23 with emulator-5554, 2026-09-27): B145 step 9 and
  F148 step 5's variant, both with `adb reverse` removed, as under
  *Context*. `adb -s {phone} reconnect` then dropped the
  phone from `adb devices` while USB still listed it; it came back once
  USB debugging was confirmed on the phone again.
- `doc/toolbox.md`, the golden path row, at ff4cfbc8
