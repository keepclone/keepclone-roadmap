# Give the debug APK a toolbox row, and the bindings check a spelling a worktree runs

# Abstract

Two rows of `doc/toolbox.md` disagree with how the toolchain is run
here. The device walk at the end of a shell task builds a debug APK,
and there is no row for it, so the command has no documented spelling
and the guard, which refuses toolchain calls the page does not list,
has nothing to allow. And the bindings-regeneration row checks its own
result with `git -C ../../.. status`, a spelling the worktree guard
refuses from an agent's worktree.

# Context

Found in `B102`'s execution, 2026-09-24; the second half was hit by
three executors before it (see Evidence).

```yaml
doc/toolbox.md, at 0cddf6b:
  816-845 '### cd mobile && fvm flutter build apk --release':
    the only APK row. "The release build is the one that proves
    anything: a debug core library is ten times slower and nineteen
    times larger, and the debug manifest declares permissions the
    release one does not." --target-platform is required (an
    armeabi-v7a slice otherwise ships with no core library)
  no row builds with --debug
  520-538 '### cd mobile/packages/keepclone_core &&
    flutter_rust_bridge_codegen generate':
      ... && git -C ../../.. status --porcelain core/bindings/flutter \
           mobile/packages | grep -v '^??' | wc -l   # 0 when nothing moved
the device protocol (the lead's, not in the repository):
  cargo ndk (toolbox row 772) then
  cd mobile && fvm flutter build apk --debug \
    --target-platform android-arm64,android-x64
CLAUDE.md: "A toolchain command without a row there is not shipped",
  and the PreToolUse guard refuses a Bash call that runs the toolchain
  any other way (cairn's doc/reference/guard.md)
```

The two halves are one page and one kind of fix, so they are one
task. The debug row is not free: the release row argues that only a
release build proves anything, and a debug row next to it has to say
what a debug build is for (a walk that checks behaviour, not size or
speed or the manifest) or it contradicts its neighbour.

## Open questions

- Is the debug APK the walk's build by decision, or should the
  protocol move to the release build the toolbox already has? If the
  latter, the task is only the second half, and the protocol changes
  instead.
- The spelling that replaces `git -C ../../..`: the check run from the
  repository root (`git status --porcelain core/bindings/flutter
  mobile/packages`) as a second line, which is what the executors did.

# Goal

Every command the device walk and the bindings check run has a row in
the toolbox, in a spelling the guards accept from an agent's worktree.

# Acceptance Criteria

- Either `doc/toolbox.md` has a row for the debug APK build, with
  `--target-platform`, saying what it is for and what it does not
  prove, or the task records that the walk uses the release row and
  the protocol's owner is told.
- The bindings row's done check is spelled so that it runs from an
  agent's worktree without the guard refusing it; run once there to
  show it.
- No other row changes.

# Evidence

- Source: `B102`'s execution, 2026-09-24 (its `50-result.md`,
  Findings to file: "`doc/toolbox.md` has no row for a debug APK
  build, which the device protocol builds").
- Friction reports naming the `git -C ../../..` refusal:
  `task-execute-B102`, `task-execute-B107`, and earlier
  `task-execute-B088`, `task-execute-F125`, `task-execute-F110`,
  `task-execute-B081`, `task-execute-T068`, `review-B087`,
  `review-B076` (`cairn friction store`).
- `doc/toolbox.md:520-538, 772, 816-845` (at 0cddf6b)
