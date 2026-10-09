# Make the by-hand second-device check possible to follow

# Abstract

The toolbox's recipe for playing a second device against the app — the
`second_device` example program — needs the note's id, which the app
never shows, and does not say to let the app sync the note first. A
maintainer or agent who wants another device's edit to land in the app
during a device check, with only the emulator at hand, cannot finish the
run, though the automated measurement shows the same sequence works.

# Context

`second_device` is a small Rust program in
`core/bindings/flutter/examples/`. It is a whole second device in one
process: it joins an account, opens it, opens one note, types a text at
its start and syncs. `mobile/tool/measure/core_bridge_test.dart` runs it
automatically; the `doc/toolbox.md` row for
`cargo build --release -p keepclone-flutter --lib --examples` also
gives a by-hand command for it.

A by-hand run is wanted when a device check needs a change made on
another device and no second phone is free: D037's run had none.

```yaml
what the by-hand row gets wrong on main (9436ff80):
  note id:     it needs KEEPCLONE_NOTE_ID. No screen and no log line of
               the app shows a note id. The only way today is a debug
               build, `run-as` to copy files/keepclone.sqlite off the
               device, and a search of the note_index table by title,
               which holds the note only after the list has drawn it
               closed (the way golden_path_check.py reads it).
  sync first:  it does not say to let the app sync the note. The
               program's Open command pulls the account from the server,
               and opening a note it did not pull is refused
               (NoSuchNote), so the run stops at its third step.
  secrets:     it does not say where the API key and the secret come
               from. The app shows both, with the server address, in
               Account > Devices and keys > "Create a key for a new
               device", the normal way a second device joins
               (doc/recovery.md). That dialog's server line is the
               address as the device spells it (http://10.0.2.2:<port>
               on the emulator); the program runs on the host and needs
               http://localhost:<port>.
  afterwards:  it does not say what the app shows once the text landed.

already covered elsewhere, so not this task's:
  core_bridge_test.dart:   the same sequence, automated, on the host,
                           with no app and no device
  live_sync, live_account: a second device joining with the recovery
                           code and converging, through the core alone
  golden_path_check.py:    one device, the app's screens, no second
                           device
  D021, D034, D037:        building and installing the app, its
                           connect and account screens, and taking a
                           device offline. None runs a second device.
```

Decided (open to veto in `30-plan.md`): the program learns to find the
note by its title, beside the id the measurement passes; the row is
rewritten so each step uses only what the app shows; and the rewritten
row is followed once on the emulator before the task is done.

# Goal

Somebody following the row with the app on the emulator sees another
device's text land in a note, without reading the source.

# Acceptance Criteria

- The program can be given a note's title instead of its id. When no
  live note, or more than one, carries that title, it stops with a
  sentence saying which.
- The row says where each value comes from, using only what the app
  shows: the server address as the host spells it, and the API key and
  the secret from "Create a key for a new device".
- The row says to wait until the app has synced the note before the
  program runs, how to see that in the app, and why.
- The row says what the app shows when the program's text has landed.
- The row was followed as written, on the emulator against a stack of
  the executor's own, and the text landed.
- The measurement, which passes the note's id, works unchanged.

# Evidence

- `F112`'s review — `second_device` needs a sync before it opens the
  note, and a by-title lookup for by-hand runs
- `core/bindings/flutter/examples/second_device.rs:47`, `:58-68`
- `core/crates/keepclone-core/src/application/session.rs` `open` —
  Open bootstraps; `account/notes.rs` `open_note` — `NoSuchNote` for a
  note the device does not hold
- `mobile/tool/measure/core_bridge_test.dart:99-110`
- `doc/toolbox.md:866-896`
- `mobile/lib/auth/devices_screen.dart:249`,
  `mobile/lib/auth/recovery_kit_dialog.dart:98-104`
- D037's log: no second device was available to its run
