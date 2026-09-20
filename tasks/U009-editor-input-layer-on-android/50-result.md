# Result

The editor input layer runs on a real Android soft keyboard, over the
Rust core, through the bridge. Every keystroke reaches the core as an
operation and the field and the core agree after every one of them.

## What was run

An `S23_API_36` emulator, x86_64, Gboard as the input method, a debug
APK carrying the core cross-compiled with `cargo ndk`. The app is driven
by `adb` taps on the on-screen keys, not by `input text`: a committed
string would bypass the keyboard's own behaviour, which is the thing
under test.

Every value the platform reported, every operation sent and every answer
is one JSON line in `input-log.jsonl`, pulled off the device.

## The gates

| | Claim | Verdict |
| --- | --- | --- |
| G1 | the field and the core hold the same text after every keystroke | **holds** — every `compared` record in the log says `equal: true`, across typing, suggestion, split, backspace, remote edit and per-line typing |
| G2 | no operation is refused | **holds** for the input layer; two refusals came from outside it, below |
| G3 | no edit reaches outside the range the keyboard touched | **holds** — the diff's prefix and suffix are minimal, and `teh`→`the` is reported as `eh`→`he`, not as a whole word |
| G6 | a mark does not move the selection | **holds** — bold over a selected word left the word selected and the handles where they were |
| G8 | a keystroke's round trip | **2–8 ms** warm, one `94 ms` outlier on the very first call of the process |

## What the keyboard actually does

**It never opened a composing region.** Every reported value carried
`composing: [-1, -1]`, including while the suggestion strip was showing
`Oat | Pat | Oatmeal`. This keyboard commits each character as it is
typed and uses the strip only to offer completions.

That matters more than it sounds, because the whole worry behind r12 was
a controller that rewrites its text mid-composition and makes the
platform restart input. **On this image that worry could not be
reproduced at all** — there is no composition to disturb. The guard
against it is written and tested ([`_isEchoOfOurOwnEdit`]), and it was
never exercised by a real composing region. A phone whose keyboard
composes, or a language that needs one, is still unmeasured.

`teh ` was not autocorrected either. Tapping the `oatmeal` suggestion
appended `eal ` rather than replacing `oatm`, so the replacement path —
a delete followed by an insert — is covered by the unit tests and not by
the device.

## Two refusals, both outside the input layer

**A note must be closed before a pass will push it.** The second device
answered `no note with this id on this device` however many passes ran,
because an open session seals its work only when it closes. The scenario
now closes the note around the push and reopens it. For the real editor
this is a constraint, not a detail: a device cannot sync the note it is
editing, so either the editor closes and reopens under the user, or the
core grows a way to seal an open session.

**A projection event does not redraw a blank note.** Creating a note
raised `viewChanged` and the list reloaded, but a new note has no title
and no body and draws as an empty row, so the list looked broken when it
was not.

## The anchor holds a caret across a remote edit

The one thing the plan most wanted measured:

```text
SD   the caret across somebody else's edit

  field caret = 8        "Oat milk"
    │
    ├── hold(8) ──────────────▶ anchor kept in Rust, named `1`
    │
    │   second device inserts "oat " at 0, pushes
    │   this device pulls
    │
    └── resolve_held(1) ──────▶ 12
                               "oat Oat milk", caret still after "milk"
```

Four scalars landed before the caret and the anchor answered four
further along. The anchor itself never crossed the bridge: what crossed
was a number the shell can only hand back, which is what keeps the shell
from storing an offset it would then have to fix.

## Cleartext HTTP on Android

Not measured — the spike's server is `FakeServer` inside Rust and no
socket is opened — but read off the built APK, where it is unambiguous:

- the merged manifest declares **no** `usesCleartextTraffic` and **no**
  `networkSecurityConfig`;
- `targetSdkVersion=36`, well past API 28, where cleartext stopped being
  allowed by default;
- `INTERNET` is granted only in the **debug** manifest — the release one
  has no network permission at all.

The platform confirmed the rule in passing: a system WebView on the same
device logged `Cleartext HTTP traffic to edgedl.me.gvt1.com not
permitted` during the run.

So a self-hosted server reached over plain `http://` needs
`usesCleartextTraffic="true"` or a network-security-config naming the
host, **and** a release build needs `INTERNET` in the main manifest.
Neither blocks this spike; both block the first real device build
against a self-hosted server, which is a normal way to run one.

## What r12 looks like now it has run

One `TextField` over the whole body while checkboxes are hidden, a field
per line once they are shown, and **one input layer under both**. The
per-line fields send the same operations with the line's start added,
and the only thing per-line about them is that a return and a backspace
at offset 0 have to be read from key events: a field with nothing to
delete reports no value at all.

Focus landing on another line sends `caret_moved`, which ends the typing
undo step — without it a checklist would undo two items at once.

## What is still unmeasured

- a composing region, and therefore the restart-input failure r12 is
  most afraid of;
- autocorrect as a replacement, on a device;
- an emoji typed through the keyboard's own picker (the scalar/unit
  conversion is unit-tested, not device-tested);
- a physical phone: everything here is one emulator image.
