# Make the toolbox's slow-link step slow the app, and slow enough to stall a picture

# Abstract

A developer who slows the emulator's link the way `doc/toolbox.md`
says (`tc` on `eth0`) slows nothing: with Wi-Fi on, the app's traffic
goes over `wlan0`. And the rate earlier checks used, `B169`'s
160 kbit/s, now brings a 389 KB picture down in about 33 s, inside the
2-minute limit a download gets, so it cannot show a stalled-picture
bug; `B149` needed 24 kbit/s, at which every picture download stalls.
Each emulator check on a slow link loses a session finding this out
again.

Once `B166` lands, a download has no fixed limit: it ends only when no
byte has arrived for 30 seconds. A slow steady link then stalls no
picture at any rate; only a link silent for over 30 seconds does. The
step this task writes has to cut the link (drop every packet for
longer than that window), not slow it, to show a stalled picture, and
the rates above only decide how long a picture takes.

# Context

Found by `B149`'s executor on 2026-10-09, in its device check (its
`50-result.md`, "Device check" and "Follow-up"; its `40-log.md`, the
device notes).

**What the toolbox says.** `doc/toolbox.md`, "Driving the emulator by
hand", the bullet "The emulator's network throttle does nothing
here": `adb emu network speed gprs` does not slow an upload, so "a slow
link needs `tc` on the emulator's `eth0` under `adb root`". It names
no rate and no command.

**What B169 did.** Its device check (2026-09-27, `50-result.md`,
"Device check") shaped `eth0` with `tc` to 160 kbit/s. Tiles filled
about one every 80 s, and the headline read "Offline" for the first
minutes. `F153`, `B164` and `B166` each copy that setup into their
plans ("`tc` on `eth0` under `adb root`"; `B166` and `F153` also reason
from the 160 kbit/s figure).

**What B149 measured.**

```yaml
device:  emulator-5554, Wi-Fi and mobile data on, app joined at
         http://10.0.2.2:8149
route:   ip route get 10.0.2.2 -> dev wlan0
shaping: an ingress policer matching src 10.0.2.2, on wlan0 and on eth0,
         under adb root
packets: the policer on eth0 counted 0; the one on wlan0 dropped
pictures: 19 PNGs of 389 KB
160 kbit/s: each transfer downloaded one picture in ~33 s; no download
         stalled, so the false "Offline" did not show
24 kbit/s: every transfer download stalled (4 transfers, 2 min apart,
         none downloaded a picture); the bug showed on the control build
also:    adb root dropped the adb reverse list; it was laid again after
         adb unroot
```

**Why 24 and not 160.** A download that has not finished after its
2-minute bound counts as stalled (`core/doc/architecture/
attachments.md`, "A stalled download's put-off has to outlast the
stall"). 389 KB is about 3.1 Mbit: at 160 kbit/s that is about 20 s
of payload (33 s measured), at 24 kbit/s about 130 s, just past the
bound. So the rate that stalls depends on the picture's size: below
roughly size × 8 / 120 s. 24 kbit/s is close to the line for 389 KB; a
larger picture leaves more margin.

**Known, not measured here.** A `tc` qdisc on an interface shapes
what leaves it: the device's uploads. A download needs an ingress
policer, which is what `B149` used. The toolbox bullet was written for
an upload.

**Open questions** (for the preparer):

- Is the route `wlan0` on every emulator start, or only with Wi-Fi on?
  `B169`'s `eth0` shaping did slow its tiles, so on that day the
  route, or the cause of the slowness, may have been different. The
  step can avoid the question by telling the reader to ask
  `ip route get 10.0.2.2` and shape the device it names, or to shape
  both.
- The exact `tc` lines: `B149` recorded what it set up, not how it
  spelled it. The executor writes them from a run on the emulator.
- Whether the lines need a `doc/toolbox.md` row of their own, under
  the page's rule that a command without a row is not shipped, or sit
  inside the bullet as the other emulator facts do.

**Where it should go.** `--milestone none` today: it is a
developer-tooling doc fix that loses no data and blocks no v2.1 task,
and v2.1's scope is closed to such findings. A preparer would pick
`v2.1`: its goal names "sync on a slow or dropped link" and "docs and
tests that say what the code does", and the tasks that need a working
shaped link are there. `F153`, `B164` and `B166` (ready, v2.1) each
plan an emulator run on a shaped link; if the maintainer admits this
task to v2.1, placing it before the first of them saves each run from
rediscovering the interface and the rate.

**Related.**

- `B169` (done): the 160 kbit/s `eth0` setup the toolbox and three
  plans follow
- `B149` (in review): the device check that found both, with the
  figures above
- `B164` (ready, v2.1): plans a slow upload on a link shaped on `eth0`
- `F153` (ready, v2.1): plans a fresh join owing many pictures on
  `B169`'s shaped link
- `B166` (ready, v2.1): offers a run at about 400 kbit/s on `eth0`
- `D039` (backlog, v2.1): edits the same page section for the
  emulator's keyboard and cold boot; whichever lands second rebases

# Goal

A developer who follows the toolbox's slow-link step on the emulator
slows the app's own traffic, in the direction the check needs, and
knows which rate makes a picture download stall and which does not.

# Acceptance Criteria

- The step says which interface carries the app's traffic and how to
  find it (`ip route get 10.0.2.2` on the device), and shapes that one
  or both; it no longer says `eth0` alone.
- It gives the lines that slow a download (an ingress policer on the
  device's side) and the lines that slow an upload, each run on the
  emulator before being written, with the line that removes them.
- It says the rate that stalls a picture download depends on the
  picture's size, gives the rule (slower than size × 8 / 120 s), and
  cites `B149`'s figures: a 389 KB picture lands in about 33 s at
  160 kbit/s and stalls at 24 kbit/s.
- It says `adb root` drops the `adb reverse` list, so a device joined
  over the reverse lays it again.
- The figures `B164`, `B166` and `F153` copied are not edited by this
  task; their preparers read the toolbox.
- No other bullet or row changes.

# Evidence

- `B149`'s `50-result.md`, "Device check" (table and "What it shows")
  and "Follow-up", 2026-10-09
- `B149`'s `40-log.md`, the device notes: route `dev wlan0`, 0 packets
  on `eth0`'s policer, the four runs, `adb root` dropping the reverse
- `B169`'s `50-result.md`, "Device check", slow link line, 2026-09-27
- `doc/toolbox.md`, "Driving the emulator by hand", the throttle bullet,
  at 0166a47b
- `core/doc/architecture/attachments.md`, "A stalled download's
  put-off has to outlast the stall", at 0166a47b (the 2-minute bound)
