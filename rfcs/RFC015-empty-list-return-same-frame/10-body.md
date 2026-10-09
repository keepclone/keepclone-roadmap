# May the editor ask the core a question it answers in the same frame?

# Background

What the person sees today in a text note, on main at 630c580d
(B045's 10-description.md and 30-plan.md have every file and line):

```text
before return     right after return      after the core's answer
• milk            • milk                  • milk
• |               •                       |
                  |
```

For one or two frames the empty bullet is still there and the caret
sits on an added line below it. Then both go, and the text below the
list moves down one line and back. How visible this is on a phone has
not been measured.

Google Keep: return on an empty bullet ends the list. The bullet goes,
the caret stays on that line, now a plain empty line, and no extra line
is drawn at any moment.

Why it happens:

```yaml
the field:      one Flutter text field holds the body; a bullet is plain
                text in it. The keyboard's new line is accepted and drawn
                on the next frame, then sent to the core as a return
the core:       on a line holding only its marker, removes the marker
                and inserts no line, and says it changed more than it was
                asked (keepclone-document, editor/lines.rs, split_line)
the repair:     that answer makes the editor re-read the note and redraw
                it; the commit alone is 11-17 ms, about one frame at
                60 Hz, and three reads follow it
typing inside:  a letter typed before the redraw is refused, because the
                core's text has moved; it is not sent again, and the
                person is handed it as typing that could not be placed
```

The shell cannot decide this itself. What a list marker is, and when a
return ends a list, is a rule, and no rule is written in Dart (P001;
mobile/doc/architecture/editor.md, "Where the rules are not"). So the
field cannot know before the core answers.

Today every call from a shell into the core is one asynchronous
message, `dispatch`, answered in order by the core's owner thread
(core/bindings/flutter/src/api.rs has no synchronous function).

The written rules each option meets:

```yaml
ADR-0038:  "The core runs in a Web Worker, and the page talks to it by
           messages." The closest sentence; it is about the browser.
           Nothing in ADR-0038 says a phone's calls must be messages.
           "The contract is the same for both bindings." is said of
           commands and passes.
P001:      does not forbid it. "What it does not say: Which language the
           core is in, how a shell reaches it, or how many shells there
           are. Those are decisions." Option a keeps P001's one hard
           line, "a shell that carries a rule of its own", because the
           rule stays in the core.
core/doc/architecture/application-api.md, "The rule the shape is held
           to": "every command: asynchronous — the shell never blocks on
           the core", and "The same enums cross flutter_rust_bridge on a
           phone and postMessage into a browser worker". Option a's call
           is not a command, but it is the one written sentence it bends.
mobile/CLAUDE.md: "Work that belongs to the core goes over the bridge,
           which is asynchronous on the Dart side by construction."
mobile/doc/architecture/editor.md, "No keystroke waits for the core":
           its reason is the 11-17 ms durable commit. Option a waits for
           no commit and no owner thread, only a pure function on the
           calling thread. Option b breaks this rule.
```

editor.md records no rule about synchronous calls as such. Its rule is
"No keystroke waits for the core".

# Discussion

The criterion that decides it: is the extra line a bug to remove, or a
flash to accept? The project treats a glitch Keep does not show as a
bug to assess, not a default to accept. The lead reads it that way, which rules out c
unless a handset shows nothing, and the commit time makes that
unlikely. Between a and b, b slows every return to fix one kind of
return and breaks the editor's keystroke rule, so the lead recommends a.

- What a would be allowed to be. A synchronous call is pure: it takes
  plain values, answers from them alone, and reaches no account, no
  storage and no owner thread. That bound is what keeps it from
  growing into a second way to drive the core. Under a, the answer
  writes it down; the lead reads it as a revision of ADR-0038 (since
  the browser shell must offer the same call), with the mechanics in
  core/doc/architecture/bindings.md and an exception line in
  application-api.md's rule.
- Why the answer cannot disagree with the core. The return operation
  calls the same function, so the field's guess and the core's edit come
  from one piece of code. If the field's line differs from the core's
  (a send still in flight), the re-read still runs and draws the core's
  text: today's flash, never wrong content.
- The browser shell (F099, v2.2) cannot get a same-frame answer from
  the worker the core runs in. It would load the function into the page
  as well, likely as a small wasm build of that one function (not
  verified). This is a cost a puts on a shell that does not exist yet.
- The time of the call on the phone is not measured. A pure function
  over one line should take microseconds across the bridge; B045's plan
  measures nothing about it, and the lead reads that as acceptable for a
  function this small.
- Whatever the answer, B045's first phase runs: a widget test that pins
  today's repair. Under c, B045's second phase becomes the handset
  measurement alone.
- Out of scope under every option (B045's veto row V4): a continued
  bullet ("• a" + return) is also drawn one round trip late, and
  "* " becoming "• " refuses typing the same way. Option a's function
  could serve the first later; that would be a second use of the same
  bound, not a new decision.

# Reviews
