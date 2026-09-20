# Plan

A spike. Nothing lands in `main`; the branch is thrown away and the
write-up is what returns. The decision it feeds is F100's gate: ADR-0039
r12 as written, or a proposed revision.

# Analysis

## What exists to build on

U008's branch `doc/U008-bridge-proof-one-slice-through-the-core` (tip
`7f86920`, checked out in its own worktree, status `review`, not merged)
carries a working slice that already answers everything below the input
layer:

| Path | What it already does |
|---|---|
| `core/spike/bridge/src/api.rs` | the message-shaped API: `open_view`, `note`, `edit`, one `StreamSink<CoreEvent>`, `type_on_second_device`, `sync_pass` |
| `core/spike/bridge/src/actor.rs` | the actor thread, its current-thread tokio runtime, the command channel |
| `core/spike/bridge/src/devices.rs` | two accounts over one fake server, five Rust tests |
| `frontend/spike_bridge/lib/core_client.dart` | the hand-written interface, and `BridgeCoreClient` behind it |
| `frontend/spike_bridge/lib/note_editor*.dart` | a cubit and a **read-only** `Text.rich` body beside a separate "type into the note" field |

`OperationKind` already carries `InsertText`, `DeleteText`, `Backspace`,
`SplitLine`, `ToggleMark`, `SetChecked`, `ShowCheckboxes`, `Undo`,
`Redo`; `LineDto` carries `spans`, `marks`, `heading`, `checked`,
`indented`. Missing for this task: `set_heading`, `delete_forward`, the
anchors (`anchor`/`resolve`, the playground's `hold`/`resolve_held`) and
`caret_moved`.

U007's branch `chore/U007-phone-build-chain-and-its-tls` carries the
Android half: `cargo ndk` 4.1.2, NDK `28.2.13676358`, the `jniLibs`
layout, and a throwaway app under `frontend/` because the `fvm` guard
refuses `fvm` outside it.

## What the playground does not answer

`core/playground/www/app.js` maps input with `spellcheck="false"` and
`event.preventDefault()` on every `beforeinput`, so no input method ever
holds a composing region: it proves the *operations*, not the *input
layer*. Its two transferable facts are the scalar/UTF-16 conversion
(`cpLen`, `cpToUnits`, lines 12-16) and the anchor dance around every
operation (`run`/`hold`, lines 299-348).

## What the core demands of a shell

- **Positions are Unicode scalar values** from the start of the body,
  `\n`s included (`document.md`:94). Dart's `TextEditingValue` counts
  UTF-16 code units. Every offset crossing the bridge is converted.
- **A shell never keeps a raw offset across an import** (`document.md`
  "Anchors"): `anchor(at)`, import, `resolve(anchor)`.
- **`caret_moved()` ends a typing undo step** and forgets the pending
  mark toggle (`document.md` "Undo"). Focus changes and arrow keys have
  to call it.
- **An operation that changes nothing writes nothing**, and a bad range
  is `RangeOutOfBounds` with nothing written.

## The machine

Established during preparation, on this machine, today:

```yaml
physical_device:  none          # adb devices is empty
emulator:         S23_API_36 only
image:            system-images/android-36/google_apis_ps16k/x86_64
                  # tag.ids page_size_16kb,google_apis; flavor
                  # sdk_gphone16k_x86_64-userdebug, so `adb root` works
ime:              com.google.android.inputmethod.latin/
                    com.android.inputmethod.latin.LatinIME
                  versionName 15.1.08.726012951-preload-x86_64
                  # Gboard, from /product/app/LatinIMEGooglePrebuilt,
                  # the ONLY ime (`ime list -a -s` lists one) and the
                  # default. 293 subtypes declared; the 36 MB
                  # libintegrated_shared_object.so is the decoder, so
                  # glide typing and autocorrect are the real ones
play_store:       com.android.vending versionName 1.8 — the google_apis
                  stub, not a working store. Gboard cannot be updated
                  and no language pack can be downloaded
accounts:         0
build_chain:      ANDROID_HOME=~/Android/Sdk, cargo-ndk 4.1.2 on
                  the PATH, and TWO NDKs installed — 26.3.11579264 and
                  28.2.13676358 — which is why ANDROID_NDK_HOME is
                  named rather than discovered (U007)
avd_trap:         hw.keyboard=yes and
                  secure show_ime_with_hard_keyboard=0, so the SOFT
                  keyboard never appears while the host keyboard is
                  attached. Set that secure setting to 1 first
boot_trap:        U007's — a headless boot leaves user 0
                  RUNNING_LOCKED and every activity hidden; wake and
                  unlock before `am start`
input_trap:       `adb shell input text` injects committed text and
                  never reaches Gboard's decoder: it produces NO
                  composing region, no autocorrect and no suggestion.
                  Only touch events on the keyboard's keys do
```

**"Whether Gboard can be had on a google_apis image without the Play
Store" is answered and the answer is yes**: it is preloaded on this
image. The store is a stub, so what is missing is not Gboard but
everything Gboard downloads or learns — language packs (hence CJK),
dictation, and a personalised dictionary.

# Implementation Strategy

**Branch from U008, add Android to it.** `git worktree add <path> -b
chore/U009-editor-input-on-android doc/U008-bridge-proof-one-slice-through-the-core`.
The bridge slice is the larger half and it already works; the Android
half is `fvm flutter create --platforms=android .` inside
`frontend/spike_bridge` plus one `cargo ndk` line into `jniLibs`. The
rejected shape is branching from U007's app and porting the bridge into
it: that rebuilds the actor, the DTOs, the cubits and the tests to gain
a Gradle file.

**No server, no TLS, no network.** The remote edit comes from
`type_on_second_device` in process, exactly as U008 drove it. That
removes the AAR, the JNI `init_with_env` call and the whole trust-store
apparatus from this spike, and it keeps U007's TLS proposal where it
belongs — the gate's, not this task's.

**Two shapes, in order, and the order is the experiment.**

```text
SC  what the spike is actually deciding

 (a) TextField + a TextEditingController subclass          ← r12 as written
     value in  ──diff──▶ insert_text / delete_text / split_line
     core out  ──────────▶ controller.value + buildTextSpan
     selection handles, magnifier, autocorrect, spellcheck: the platform's

 (b) a DeltaTextInputClient attached through TextInput.attach
     the IME's own insertion/deletion/replacement, no diff
     ── but the handles, the toolbar and the magnifier are rebuilt by hand,
        which is no longer "the platform's own input": a revision of r12
```

(a) is what r12 claims, so (a) is built and pushed until it holds or
until a named scenario breaks it in a way the diff cannot fix. (b) is
reached for only if (a) fails, and reaching for it is itself the
finding.

**The run is recorded, then replayed.** A hand-driven run on the
emulator logs every `TextEditingValue`, its composing range, every
operation sent and the core's answer. Those recordings become fixtures
of a `fvm flutter test` that replays the value stream against the real
library with no keyboard, so the evidence is re-runnable and a later
regression is visible. `adb shell input text` is not a substitute for
the hand-driven run: it bypasses the decoder.

# Files to Modify

All throwaway, all on the spike branch.

| Path | Why it changes |
|---|---|
| `core/rust-toolchain.toml` | the two Android targets (U007's shape); nothing else moves |
| `core/spike/bridge/src/api.rs` | `set_heading`, `delete_forward`, `hold`/`resolve_held`, `caret_moved`, and the body as one scalar-counted string beside the lines |
| `core/spike/bridge/src/actor.rs` | the commands behind them |
| `core/spike/bridge/src/devices.rs` | Rust tests for the anchors and for a remote edit arriving between two local ones |
| `core/spike/bridge/src/frb_generated.rs`, `frontend/spike_bridge/lib/src/rust/**` | regenerated to match |
| `frontend/spike_bridge/lib/core_client.dart`, `bridge_core_client.dart` | the new calls on the hand-written interface and its adapter |
| `frontend/spike_bridge/lib/body_controller.dart` | **new**: `BodyEditingController`, the `TextEditingController` subclass — `buildTextSpan` over the core's spans, and the value-to-operations mapping |
| `frontend/spike_bridge/lib/note_editor.dart` | the read-only body becomes one real `TextField`; the stand-in "type into the note" field goes |
| `frontend/spike_bridge/lib/checklist_editor.dart` | **new**: a field per line with checkboxes shown |
| `frontend/spike_bridge/lib/input_log.dart` | **new**: every value, composing range, operation and answer, to a file `adb` can pull |
| `frontend/spike_bridge/test/recorded_runs_test.dart` and its fixtures | **new**: the replay of the recorded value streams |
| `frontend/spike_bridge/android/**` | **new**, from `flutter create`, plus `jniLibs` |
| the task's `40-log.md`, `50-result.md` | the log and the write-up |

# Task Checklist

Ordered. Each line is a claim to establish, not a recipe.

1. The baseline is green on the branch before the first edit, and is
   recorded in `40-log.md`.
2. The emulator boots, is unlocked, shows a soft keyboard with the host
   keyboard attached, and `ime list -s` names Gboard.
3. The spike crate cross-builds for `x86_64` and `arm64-v8a` and the
   app starts on the emulator over the `x86_64` library.
4. The core's anchors, `caret_moved`, `set_heading` and `delete_forward`
   cross the bridge, and a Rust test shows an anchor surviving an
   import that inserts before it.
5. One `TextField` over the body renders the core's spans and headings,
   and a character typed with the soft keyboard reaches the core as one
   `insert_text` at the right scalar offset.
6. Each of the thirteen scenarios below is run by hand and recorded: for
   each, whether the core's text equals the field's text afterwards,
   what the composing region did, and what the user saw.
7. The recorded value streams replay in `fvm flutter test` to the same
   documents, so the evidence re-runs without a keyboard.
8. Checkboxes shown, a field per line: return, backspace-join, focus and
   the keyboard's behaviour across a focus move are recorded the same
   way.
9. The keystroke cost is measured end to end — keyboard to core to
   re-render — on a 2,000-character body, and reported as a
   distribution, not a mean.
10. A debug APK carrying the `arm64-v8a` library is left where the
    result names it, with the maintainer's checklist beside it.
11. `50-result.md` states the verdict against the go criteria below,
    and either "r12 as written" or a proposed revision with the
    scenario that forced it.
12. The emulator is shut down and the machine is left as it was found.

## The scripted run, fixed here

Each is run on the emulator's Gboard, with the soft keyboard, by touch.

```yaml
1  plain typing, letter by letter, into an empty note and mid-line
2  autocorrect on the space: a misspelling Gboard rewrites
3  a suggestion-strip commit over a typed prefix
4  glide input of one word
5  backspace inside a composing word, then typing on
6  an emoji from the panel (astral plane), then backspace over it
7  a combining-accent character and a ZWJ sequence, then backspace
8  a selection spanning two lines, replaced by typing
9  return at a line's end, return mid-line, backspace at offset 0
10 a remote edit landing with a composition open: before it, inside it,
   after it — three runs
11 "* " typed, then a word, then undo: the automatic marker edit is its
   own step (ADR-0039 r16)
12 a mark toggled over a selection, and typing at the end of a bold run
13 checkboxes shown: return, backspace-join, focus moves, and a tick
   while the keyboard is open
```

## Left for the maintainer's phone

Short enough to run in one sitting from the APK the spike leaves. Each
answers pass/fail plus what was seen.

```yaml
P1  the arm64-v8a library runs at all — it has never been executed
P2  the phone's own keyboard (Samsung's, not Gboard): scenarios 1-5
P3  a CJK composition — Pinyin or Japanese — typed and committed
P4  dictation: a spoken sentence, nothing lost or doubled
P5  a learned correction from the personalised dictionary replacing a word
P6  selection handles and the magnifier over a styled body; a handle
    dragged across a mark boundary
P7  typing fast for ten seconds in a 2,000-character note: any visible
    lag, any dropped frame
P8  focus moving between per-line fields: does the keyboard flicker,
    dismiss, or change its suggestions
P9  a remote edit mid-composition on the phone's own keyboard
P10 the same three cases on Keep, for the record beside P9
```

# Go / no-go criteria

Written before any code. **Go for ADR-0039 r12 as written requires all
of G1 to G8.** Any failure that is intrinsic to the single-`TextField`
shape, rather than a bug in the mapping, is a no-go and the result
proposes the revision.

```yaml
G1  after each of scenarios 1-9, the core's plaintext equals the text
    the field shows, character for character, in three consecutive runs
G2  no operation is refused by the core during any run
    (RangeOutOfBounds, NoSuchLine), and no scalar/UTF-16 mismatch is
    observed at any boundary
G3  autocorrect, a suggestion commit and a glide word each reach the
    core as edits confined to the word being replaced — the rest of the
    line is not rewritten
G4  one backspace over an astral-plane character and over a multi-scalar
    grapheme cluster removes exactly one user-visible character from
    both the field and the core
G5  a remote edit landing with a composition open leaves field and core
    equal once it commits, and the caret lands where the anchor
    resolves; nothing typed before or after it is lost
G6  bold, italic, underline and both headings render from the core's
    spans, and a mark toggled over a selection round-trips without
    moving the selection
G7  with checkboxes shown, return at a line's end and backspace at
    offset 0 map to split and join, focus follows, and the keyboard is
    not torn down by the focus move
G8  the whole path — keyboard to core to re-render — stays inside one
    16.7 ms frame at the 95th percentile on a 2,000-character body
```

A criterion the emulator cannot reach is reported as unmeasured and
moved to the phone checklist. **Unmeasured is not a pass**, and a go
that rests on an unmeasured criterion says so in the result.

# Boundaries

- **Nothing under `core/crates/**`, `core/bindings/**`, `frontend/lib/**`,
  `frontend/test/**` or `frontend/packages/**` is edited.** The spike is
  `core/spike/bridge/**` and `frontend/spike_bridge/**`, as U008's was.
- **No ADR is written or revised.** r12's revision is *proposed in
  `50-result.md`* and nowhere else; the gate is the maintainer's.
- **The TLS route does not move.** `core/Cargo.toml`'s `reqwest` and
  `rustls` features stay as they resolve today; U007's `ring` proposal
  is the gate's. `core/rust-toolchain.toml` may take the two Android
  targets and nothing else.
- **`mobile/` is not created**, and `frontend/spike_u007_app/` is not
  revived — take what is needed from U007's branch by copying into
  `frontend/spike_bridge/android/`.
- **`doc/toolbox.md`, `F100`'s description and every other task are
  left alone.** U007's drafted rows land with F100's unit 1.
- **The machine-wide compose stack is not touched.** This spike needs no
  backend; `docker compose` is not run.
- **`{keepclone}/agent1` is another agent's worktree.**
  Do not build, test or write there. Work only in the spike's own
  worktree.
- **The emulator is machine-wide.** One instance, shut down at the end
  of the session, and `secure show_ime_with_hard_keyboard` put back to
  what it was.
- **`fvm` runs only from inside `frontend/`** — the `PreToolUse` guard
  refuses it anywhere else and refuses bare `flutter`/`dart` everywhere.
- **In an isolated worktree every `roady` call needs
  `--roadmap <abs path>`** (U007's finding).

# Definition of done

Run on the spike branch, from the spike's own worktree.

```sh
cd core && cargo fmt --check                              # clean
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # no failures
cd frontend/spike_bridge && fvm flutter analyze            # No issues found!
cd frontend/spike_bridge && fvm flutter test               # all green
```

The Android half, and the narrow lines that only this task's change can
move:

```sh
# the library both ABIs need, into the app Gradle packs
cd core && ANDROID_NDK_HOME=$ANDROID_HOME/ndk/28.2.13676358 \
  cargo ndk -t x86_64 -t arm64-v8a \
    -o ../frontend/spike_bridge/android/app/src/main/jniLibs \
    build --release -p keepclone-bridge-spike             # exit 0
file frontend/spike_bridge/android/app/src/main/jniLibs/arm64-v8a/\
libkeepclone_bridge_spike.so                              # ARM aarch64
cd frontend/spike_bridge && fvm flutter build apk --debug  # an APK exists

# nothing outside the spike's own paths was touched
git diff --name-only 7f86920..HEAD \
  | grep -v -E '^(core/spike/bridge/|frontend/spike_bridge/|core/rust-toolchain\.toml$)' \
  | wc -l                                                 # 0

# the read-only body is gone: the note's body is a text field
grep -c "Text.rich" frontend/spike_bridge/lib/note_editor.dart   # 0
grep -rln "BodyEditingController" frontend/spike_bridge/lib/     # names
                                          # body_controller.dart and
                                          # note_editor.dart, nothing else

# the recorded runs replay without a keyboard
cd frontend/spike_bridge && fvm flutter test test/recorded_runs_test.dart
```

By hand, against the emulator, and belonging to no test task: the
thirteen scenarios, each recorded. The emulator's preflight is
`adb shell settings put secure show_ime_with_hard_keyboard 1` and
`adb shell ime list -s` naming Gboard.

# Risks

| What could go wrong | What would show it |
|---|---|
| Writing `controller.value` from the core while a composition is open makes Gboard restart input and re-send its region | G1 fails in scenario 10 with a doubled or lost word; the log shows a value arriving that the app did not cause |
| The UTF-16 to scalar conversion splits a surrogate pair at a diff boundary | G4 fails, or the core answers `RangeOutOfBounds` (G2) |
| Autocorrect arrives as a whole-line rewrite rather than a word-sized replacement, so every keystroke becomes a large delete plus insert | G3 fails; the log shows the diff's range covering the line |
| A 2,000-character body re-renders its whole `TextSpan` tree per keystroke | G8 fails; the measured distribution's tail crosses a frame |
| `flutter create --platforms=android .` rewrites `pubspec.yaml` or `analysis_options.yaml` in the existing project | the diff after step 3; revert what it touched outside `android/` |
| The generator expands the whole crate, so a macro anywhere in `core/spike/bridge` stops generation with a message naming no file (U008's trap on `bindings.md`) | regeneration exits non-zero with no path; bisect by module |
| The emulator's Gboard, with no account and no downloaded packs, behaves unlike the phone's | nothing here shows it — that is what the phone checklist is for, and why an emulator-only go says so |
| U008's branch is `review`, not merged, so a later change to it moves under this spike | the branch point `7f86920` is named in the result |
