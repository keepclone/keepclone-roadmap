# Log — D021

Executed 2026-10-07 under the v2.1 lead, on branch
`doc/D021-toolbox-entries-for-device-checks` cut from main `1e4679be`.

## Assumptions, checked against the tree

```yaml
bindings row holds no git call:      held; its block is generate then
                                     find ... -exec md5sum
no row builds with --debug but the
  emulator row's flutter run line:   held; one hit, toolbox.md:1019
jniLibs/ ignored by mobile/.gitignore: held; line 53
codegen and cargo-ndk on the PATH:   held; both in ~/.cargo/bin
```

The plan's line numbers moved by up to two lines since `484bc7cb`;
the rows are the same.

## Environment

- `ANDROID_NDK_HOME` is not set in the agent's shell. Flutter 3.41.9's
  `FlutterExtension.kt` names NDK `28.2.13676358`, which is also the
  highest one installed, so the plan's risk did not bite; every
  `cargo ndk` call here carries the literal path anyway.
- The lead's brief puts `CARGO_TARGET_DIR` in front of every cargo
  command, so no build writes into the worktree's `core/target`. The
  rows are written without it, as the rows around them are.
- This worktree had no `jniLibs/` at all before the `cargo ndk` row
  ran: a new checkout has none.
- `flutter_rust_bridge_codegen` runs `cargo expand`, so the bindings
  row's generate also got the `CARGO_TARGET_DIR` prefix.

## What the runs showed that the plan did not expect

- **`cargo ndk … test --no-run` prints no `Executable` line.** The
  plan's "push the binary cargo names" had no name to push. The row
  finds it with `ls -t target/<triple>/release/deps/…-*` instead; the
  hash differs per triple (`ee327b0e…` for x86_64, `32a4e4e3…` for
  arm64).
- **The emulator's figures were ten times `T094`'s** (first view of
  1,000 notes 2006 ms against 190 ms) at a host load average of about
  30. The row says its figures move with the host's load.
- **The content hash does not move on every regeneration.** `B148`'s
  "stops at launch on the content hash" is not the whole story: the
  hash stood through `9b6f86b7`, which added a field to
  `Reply::Edited`, and has three values across 26 regenerations of
  `frb_generated.rs`. The stale symptom could not be shown here: every
  library within reach carries today's hash. The row says what was
  seen, nothing more.
- **The debug manifest declares the same permissions as the release
  one** (`aapt dump permissions`: `INTERNET` and the receiver
  permission; the app declares `INTERNET` in `src/main/`). What differs
  is `application-debuggable`. The release row's sentence about the
  debug manifest's permissions is no longer true; criterion 5 keeps it.
- **Putting the emulator's APK back did not work.** It held a release
  build installed 02:08 (pulled to the scratchpad first). After the
  debug build of `1e4679be` opened the database, migration 0009 had
  run; the older APK, reinstalled with `install -r`, stopped at launch
  with `a start was refused: CoreUnavailable(notStarted …)` and
  "keepclone could not open its notes on this phone."
  (`StorageError::SchemaAhead`). Reinstalling the debug build of
  `1e4679be` brought the account and its notes back. The debug row now
  says `install -r` does not go back. The emulator is left on that
  debug build; the lead's brief names the account, the network and the
  reverse, all three as found.
