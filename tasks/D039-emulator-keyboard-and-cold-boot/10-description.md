# Say what the emulator's keyboard and a cold boot do to device checks

# Abstract

On the emulator, Gboard floats a toolbar and takes no room at the
bottom, so a check of what the open keyboard covers sees a layout no
phone has; getting the docked keyboard takes a setting and typing by
taps, which two tasks each worked out alone. Even docked, the emulator's
Gboard never starts composing a word, so a composing check needs a real
phone, and a cold boot drops the port forward and can leave the home
screen in front of the app. Nothing in the repository tells the next
person running a device check any of this.

# Context

Found in `B063`'s preparation, 2026-09-27 (its plan, "What they show":
"The emulator's keyboard: Gboard floats a toolbar and sends no inset
while `adb shell input text` or the emulator's host keyboard is in
use").

```yaml
the rig, emulator-5554 (1080x2400), 2026-09-27:
  default (the AVD has a hardware keyboard):
    Gboard floats a toolbar; the app gets no bottom view inset, so the
    screen lays out as if the keyboard were shut - a check of what a
    keyboard covers or moves sees nothing
  adb shell input text:
    floats the keyboard again even after it was docked
  docked:
    Gboard > Settings > Physical keyboard > "Show on-screen keyboard"
    on - the secure setting show_ime_with_hard_keyboard 1 - and every
    letter a tap on an on-screen key (adb shell input tap x y)
  afterwards:
    B063 set it back to 0 so the golden path's input text keeps working
who needed it:
  B063 (the connect screen's keyboard jump): frames before and after,
    both taken docked
  B042 (the composing underline, ready): its setup asks for the same,
    plus Gboard's suggestion strip, and U009 before it saw no composing
    region at all under input text
where a reader would look, at ff4cfbc8:
  doc/toolbox.md "The shell on the emulator, against the packed release
    library" (911-958): says nothing about the keyboard
  mobile/tool/golden_path_check.py: types with input text and closes
    the keyboard; correct for what it checks, and why it needs 0
```

Related: `D034` rewrites the same toolbox row for what `main.dart`
draws, and `D037` asks the same "where do device-check recipes live"
question for taking a USB phone offline; whichever of the three lands
first settles where the others write.

## Widened, 2026-09-27

`B042`'s execution (its `50-result.md`, Findings, and the device
table: E1-E4 "Not reached on the emulator") met two more things about
the same rig, each of which cost a check its run:

```yaml
no composing region on emulator-5554, even docked:
  Gboard shows its suggestion strip but never opens a composing
    region (mComposingTextStart=-1), with hw.keyboard=no as well
  so a check of anything composing (B042's underline, an input
    method restart) is not reached on this AVD; it needs the phone
  already in the repository: mobile/doc/architecture/editor.md:295-298
    says U009's emulator never opened one, as the editor's by-hand
    gate; nothing on the emulator's page says it, and B042 planned
    E1-E4 there before finding it
a cold boot of emulator-5554:
  drops adb reverse (the stack's port has to be reversed again)
  the launcher can take the foreground from an app started during the
    boot, so a step that launches the app then screenshots sees the
    home screen
```

## Since then, at fee46e69

```yaml
D034, D037: both done. D037 wrote its device fact into doc/toolbox.md,
  "Driving the emulator by hand" (1415-1475), the row of by-hand
  device facts; that settles where D039 writes
512afc10 (2026-10-03) added the row's last bullet (1473-1475):
  "Gboard floats while a hardware keyboard is in use", docked under
  Gboard -> Physical keyboard -> Show on-screen keyboard, frames taken
  with taps. It does not name the setting, say that input text floats
  it again, say to put it back, or say anything about composing or a
  cold boot
the two runs disagree on one point:
  B063 docked Gboard with that toggle and the hardware keyboard on;
  B042, with the same toggle, got a floating keyboard and no
  suggestion strip until hw.keyboard=no and a cold boot
U009's preparation (its 30-plan, avd_trap and input_trap) met the
  same: soft keyboard hidden under hw.keyboard=yes and the setting at
  0; input text never reaches Gboard's decoder
```

Decided (preparation, 2026-10-13, open to veto in `30-plan.md`): the
facts go into "Driving the emulator by hand", the existing Gboard
bullet rewritten in place and a cold-boot bullet added; no `trap:`
block, since no code goes wrong for want of them. "Put it back to 0"
is said as restoring the state the golden path and the other steps
were written against: nobody has run the golden path at 1.

# Goal

A person or agent about to run a device check on the emulator finds
how to get the keyboard a phone has and how to put it back, which
checks the emulator cannot reach, and what to redo after a cold boot.

# Acceptance Criteria

- `doc/toolbox.md`, "Driving the emulator by hand", says: the default
  floats Gboard with no inset; docking needs
  `show_ime_with_hard_keyboard` 1 (or the Gboard setting, if it writes
  the same) and typing by taps; `input text` floats it again; the
  setting goes back to 0 afterwards, the state the golden path and the
  other steps run in.
- The same row says the emulator's Gboard opens no composing region,
  docked or not, so a composing check needs a phone, and links
  `editor.md`'s by-hand gate rather than restating it.
- It says a cold boot drops `adb reverse` and can leave the launcher
  in front: the reverse is laid again and the app brought to the
  front before a step reads the screen.
- Every command it names sits inside that row, as `doc/toolbox.md`'s
  rule asks.
- No other row changes, and the row's other bullets keep their words
  and order.

# Evidence

- `B063`'s `30-plan.md` ("What they show", "Emulator after", Device
  step) and `50-result.md` (steps 1-5 taken with
  `show_ime_with_hard_keyboard` 1), 2026-09-27
- `B042`'s `30-plan.md`, the emulator setup and step E0
- `doc/toolbox.md:911-958` at ff4cfbc8
- `B042`'s `50-result.md`, the device table (E1-E4) and Findings,
  2026-09-27; `mobile/doc/architecture/editor.md:295-298` at 5bd312a6
- `doc/toolbox.md:1415-1475` at fee46e69, and `512afc10`, which added
  its Gboard bullet
- `U009`'s `30-plan.md` (avd_trap, input_trap) and `50-result.md`
  ("What the keyboard actually does")
