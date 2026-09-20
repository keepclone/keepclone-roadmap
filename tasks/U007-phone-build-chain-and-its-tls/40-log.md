# Log: U007

Append-only. Judgement calls, corrections and dead ends — not narration.

## Baseline, before the first edit

Worktree `{keepclone}/keepclone/.claude/worktrees/agent-a7e949ca236c5ed55`,
branch `chore/U007-phone-build-chain-and-its-tls` cut from `main`
(`ede032f`).

```text
cd core && cargo fmt --check                      clean
cd core && cargo clippy --all-targets -- -D warnings   clean, 30.66s
cd core && cargo test                             exit 0, no FAILED line
```

Nothing in the tree was failing before the spike.

## `rustls-no-provider` took two existing tests down

Switching `reqwest` to `rustls-no-provider` for route 2 broke
`keepclone-core --test account` — both of its tests — with

```text
No rustls crypto provider is configured. When using the
`rustls-no-provider` feature you must install a crypto provider
before building a Client.
```

The panic is in `reqwest`'s *client builder*, not at the first request,
and `Account`'s default `NativeHttp` builds a client eagerly. Fixed by
installing `ring` in a hand-written `NativeHttp::default()` rather than
asking each shell's start-up to remember; that is also the
recommendation the result carries. This is the sharpest argument
against leaving the install to the caller, and it was not in the plan.

## The store is not a sibling of a `.claude/worktrees/` worktree

`roady roadmap store` printed
`…/.claude/worktrees/roadmap`, a directory that does not exist, and
`roady task path U007` failed with it. `.cairn/roady.yml` says
`store: ../roadmap` and its own comment explains why: "every working
tree of this repository is a sibling of it and `../roadmap` resolves
identically from each one". That is true of `git worktree` checkouts
placed beside the repo, and false of the ones Claude Code creates under
`<repo>/.claude/worktrees/`, which are two levels deeper. Every roady
call in this session therefore carried `--roadmap
{keepclone}/roadmap` explicitly. Filed as friction.

## The guard refuses the plan's app location — preparation defect,
## resolved under the caller's standing instruction

`30-plan.md` puts the throwaway Flutter app at `spike/u007-app/` and its
Boundaries make `frontend/` read-only. The repository's `PreToolUse`
hook (`cairn guard bash`) refuses `fvm` anywhere whose effective
directory is not `frontend/` or below, and refuses bare `flutter`/`dart`
everywhere. Probed rather than assumed:

```text
cd spike/u007-app && fvm flutter run
  -> deny: "fvm runs only from frontend/; this command would run it in
            spike/u007-app/."
cd frontend && fvm flutter run        -> silence (pass)
cd core && cargo ndk … build …        -> silence (pass)
adb -s emulator-5554 logcat -d        -> silence (pass)
```

Two parts of the plan that cannot both be honoured. The skill says
escalate; the maintainer is away and the caller's instruction is to
decide and record. **Decision: the throwaway app lives at
`frontend/spike_u007_app/`**, a new directory, and no existing file
under `frontend/` is touched — which is what the Boundary was protecting.
It is discarded with the branch like everything else. The form the hook
accepts is `cd frontend/spike_u007_app && fvm flutter …`.

The alternatives were worse: `bash -c "…"` walks past the guard by a
detour the guard's own reference names as a known hole, and moving the
guard is not a spike's business.

## `aws-lc-sys` needs `cmake` on `PATH`, and finds the NDK toolchain

Recorded here because the plan's Risks table expected this to be the
first thing to break. `cargo-ndk 4.1.2` sets `CMAKE_TOOLCHAIN_FILE` to
the NDK's `android.toolchain.cmake` per ABI, and `/usr/bin/cmake 3.22.1`
with `/usr/bin/ninja` beside it was enough. No SDK-side cmake was
needed. See `50-result.md`, Route `aws_lc_rs`.

## `ANDROID_NDK_HOME` is set explicitly, not left to discovery

`cargo-ndk` will pick the highest NDK under `$ANDROID_HOME/ndk` when
nothing names one, which on this machine is `28.2.13676358` — the right
answer today and an accident. Every build in this spike prefixed
`ANDROID_NDK_HOME=~/Android/Sdk/ndk/28.2.13676358`, and the
drafted toolbox row carries it, because the pin ADR-0010 wants is the
version and not "whatever is newest".

## The done gate's last line cannot be run from an isolated worktree

```sh
git -C {keepclone}/agent1 status --porcelain    # empty
```

The harness's worktree isolation refuses every `git -C` that points at
another checkout — "a worktree-isolated agent's git operations must
target its own worktree". The line is therefore unrunnable *by the agent
the plan is written for*, and the refusal is also the answer it was
asking for: nothing outside this worktree could have been written. The
worktree's own `git status --porcelain` is clean after the commit, and
the only files written outside it are this task's own, in the store.
Whoever revises the plan should drop the line or reword it as the
worktree's own status.

## Two hours lost to an emulator that boots with the user locked

Not a plan defect, but the single biggest cost in the run, and it looks
exactly like a manifest bug. `emulator -no-window` on `S23_API_36`
leaves user 0 in `RUNNING_LOCKED`; while it is locked the package
manager hides every component that is not direct-boot-aware, so
`am start` answers `Error type 3 / Activity class {…} does not exist`
and `monkey` answers `No activities found to run` — although
`dumpsys package` lists the activity and its `MAIN`/`LAUNCHER` filter
and the class is in the dex. A stock `flutter create` app fails
identically, which is what finally ruled the app out. `adb shell
dumpsys user | grep State:` is the tell; `KEYCODE_WAKEUP` then keyevent
82 moves it to `RUNNING_UNLOCKED`. Drafted as a trap in `50-result.md`.

## The system store on API 36 was not reached, and the attempt is recorded

Two tries, both described in the result: a `tmpfs` overlay of
`/apex/com.android.conscrypt/cacerts` made in init's mount namespace
with `nsenter`, filled with the 150 existing roots plus the spike CA,
then relabelled `system_certs_file` on the files and, on the second
try, on the mount point too, with a framework restart after each. Apps
never saw it. `30-plan.md`'s Risks table named this and said the
user-store half still answers the question that matters; carried on
under that.

## The recommendation moved off the description's tie-break

`10-description.md` settled "a tie between the routes is proposed as
`http_from_dart`". There was no tie: `http_from_dart` cannot reach a
user-installed CA through `dart:io` at all, which is the opposite of
the reason it was preferred. The default was vetoable rather than
re-negotiable, so it is not silently re-planned — it is contradicted by
measurement, the contradiction is here, and the result recommends
`rustls_ring` with the evidence beside it.
