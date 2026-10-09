# May the editor ask the core a question it answers in the same frame?

# Background

What the person sees today in a text note, on main at 630c580d
(B045's 10-description.md and 30-plan.md have every file and line):

```text
before return     after return, and       the note holds
                  after the core's answer
• milk            • milk                  • milk
• |               •                       |
                  |
```

The empty bullet stays on screen and the caret sits on an added line
below it. The note no longer holds either. Nothing redraws the field
until the person's next keystroke. A widget test run on 2026-10-09
(at ae32cfc7, the fake core answering as the real one does) showed
the field unchanged after the answer, after settling and 5 s later,
with no read of the note asked.

Google Keep: return on an empty bullet ends the list. The bullet goes,
the caret stays on that line, now a plain empty line, and no extra line
is drawn at any moment.

Why it happens:

```yaml
the field:      one Flutter text field holds the body; a bullet is plain
                text in it. The keyboard's new line is accepted and drawn
                on the next frame, then sent to the core as a return
the core:       on a line holding only its marker, removes the marker
                and inserts no line. Its answer says changed, not
                automatic (keepclone-document, editor/lines.rs:50,
                pinned by tests/operations.rs:308)
no repair:      the editor re-reads the note only after an automatic
                answer (open_note_editor.dart:870), and it ignores the
                change event its own command raised (:1361). So no read
                follows, and the extra line stays
the next key:   counted in the field's text, against a view (the number
                that says which text an offset is counted in) whose text
                the note no longer holds. At the end of the note the core
                maps it past the end and refuses it (offset out of
                range); the refusal asks a read, the read draws the
                note, and the letter is dropped with no message. It is
                not handed over as unplaced typing: that hand-over is
                kept only for a refusal of the view itself
                (_typedRefused). Where lines follow, the core takes the
                letter at the start of the next line, and the field keeps
                showing it on a line of its own (read from view_log.rs,
                not run)
```

The shell cannot decide this itself. What a list marker is, and when a
return ends a list, is a rule, and no rule is written in Dart (P001;
mobile/doc/architecture/editor.md, "Where the rules are not"). So the
field cannot know before the core answers.

Today a shell reaches the core through `dispatch`, one asynchronous
message per command answered in order by the core's owner thread, and
through a few plain functions beside it in
core/bindings/flutter/src/api.rs: `start`, `version`,
`secretFromText`, and the crypto calls. Every one returns a `Future` on
the Dart side; none is marked `#[frb(sync)]`.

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
  (a send still in flight), the re-read draws the core's text: a flash,
  never wrong content.
- What asks that re-read under a. Today nothing does: the core's answer
  is not `automatic`, and the editor re-reads only after an `automatic`
  answer. Under a the shell asks it, because it knows it drew the core's
  text ahead of the answer, as it already asks one for a title insert
  the core rewrites (open_note_editor.dart:712-716). The core's answer
  stays as it is. Answering `automatic` instead would also arm the next
  backspace to put the bullet back (keepclone-document/src/session.rs:124).
  The re-read also hands the field the core's view. Until it lands, a
  keystroke typed at the caret lands right; one typed after moving the
  caret past the removed bullet lands as many characters early as the
  bullet had (read from view_log.rs, not run).
- The browser shell (F099, v2.2) cannot get a same-frame answer from
  the worker the core runs in. It would load the function into the page
  as well, likely as a small wasm build of that one function (not
  verified). This is a cost a puts on a shell that does not exist yet.
- The time of the call on the phone is not measured. A pure function
  over one line should take microseconds across the bridge; B045's plan
  measures nothing about it, and the lead reads that as acceptable for a
  function this small.
- Whatever the answer, B045's first phase runs: widget tests that the
  extra line goes with no further keystroke, and that a letter typed
  once the answers are in is neither dropped nor moved to another line.
  They fail on main today.
  Under c, the re-read c adds makes them pass, and B045's second phase
  becomes the handset measurement alone.
- Out of scope under every option (B045's veto row V4): a continued
  bullet ("• a" + return) is also drawn one round trip late, and
  "* " becoming "• " refuses typing the same way. Option a's function
  could serve the first later; that would be a second use of the same
  bound, not a new decision.

# Reviews

### user (agent) 2026-10-09

1. Under a, the person sees what Keep shows: the bullet goes, the
   caret stays on the emptied line, no line is added, nothing below
   jumps, and a letter typed next lands there. The app says nothing,
   and nothing needs saying. Under b, every return in a text note
   appears a few frames late; the app says nothing. Under c, the
   extra line and the jump stay. A letter typed then is refused and
   handed back as typing that could not be placed. Under c the
   extra line lasts longer than the RFC says (see the engineering
   review): today no re-read follows this return, so the line stays
   until something else asks one, most likely the next keystroke.
2. No note, picture or order of notes is at stake under any option;
   the question is about one return in one open note, on this device.
   An edit is at stake. Under c, the letter typed after the return is
   refused; it is handed back, not lost silently. Under a, the RFC
   says a disagreement between the field and the core is repaired by
   the re-read. That re-read does not run today for this return, so
   under a as written a letter typed after it could be placed by the
   core at an offset the field did not mean. Option a needs the
   re-read asked for to keep that promise. Under b, held letters are
   new state that could lose a letter if the hold is wrong.
3. Under a, the screen shows the note's real text on every frame,
   which is the state the person needs here. Nothing fails in a way
   the person must act on; if the field and the core disagree, the
   core's text is drawn, with no message, which is right for a
   return.
4. No option asks the person to learn or decide anything. Option c
   shows them something Keep never shows (a line that comes and
   goes, a refused letter). Option b makes returns feel slower than
   Keep's. Option a asks nothing and hides nothing.
5. Keep ends the list on that line with no extra line at any moment.
   Option a matches it. The person would want that.

### engineering (agent) 2026-10-09

A fact first, because three answers rest on it. The core does not
answer this return as automatic. `split_line`'s marker-only branch
returns `finish(document, true)`, which is `Edit::changed()` with
`automatic: false` (`keepclone-document/src/editor/lines.rs:50`), and
a core test pins that: `return_on_a_line_of_only_spaces_and_a_marker_
ends_the_list` asserts `!edit.automatic` (`tests/operations.rs:308`).
The editor asks a re-read only on `automatic`
(`open_note_editor.dart:870`), and ignores the `NoteChanged` its own
command raised (`_raised`, `:1360`). So today no re-read follows this
return. The core's view log does take the change as unseen
(`application/editor.rs`, `account_for`), "which is what the shell
reconciles on anyway", but nothing in the shell reconciles on it. The
RFC's "the repair", option c's "today's repair" and option a's "the
re-read still runs" describe a read that is not asked.
`mobile/doc/architecture/editor.md:285-290` says the same wrong thing.
Making the answer `automatic` is not free: `automatic` also arms the
next backspace to take the edit back (`session.rs:124`).

1. Option a changes the binding's contract (the first
   `#[frb(sync)]`; every Dart call is a `Future` today), ADR-0038 (the
   browser shell must load the function into the page as well),
   `core/doc/architecture/application-api.md`'s "every command:
   asynchronous" rule, `bindings.md`, the hand-written core interface
   in `mobile/lib/core/` with its fake, and the contract F099 inherits.
   No wire or schema contract changes. Option b changes the editor
   slice only and breaks editor.md's "No keystroke waits for the core".
   Option c changes nothing.
2. Yes. Under a, what a marker is and when a return ends a list stay
   in Rust, in one function `split_line` also calls. The shell asks
   and draws. One detail: the core skips markers while a note shows
   checkboxes; the function takes only the line's text, so that check
   stays in `split_line`. That is correct, because the body field is
   only used while checkboxes are hidden.
3. The rule is held in one pure function. The plumbing ripples
   through five places: the core function, the binding, the generated
   Dart, the core interface and its fake, and `_bodyReported`. It adds
   no dependency and no large file. It does add a second kind of
   call, which is the precedent the RFC names. The function needs one
   name used the same in Rust and Dart; the RFC gives none.
4. On the host: a `cargo test` that the function and `split_line`
   agree for every marker kind, and widget tests in which the fake
   answers the question as data the test sets. They would catch a
   wrong answer and a field that does not use it. The Gboard input
   restart is visible only on a handset. A test that a read follows
   this return would fail today (see above); B045's phase 1 claim 1,
   "pin today's repair", would therefore fail as written.
5. To document under a: in ADR-0038, which calls may be synchronous
   (pure, no account, no storage, answered from the arguments) and
   why (an answer before the next frame); the exception in
   `application-api.md`; the binding mechanics in `bindings.md`; and
   editor.md:285-290 corrected. To go back: remove one function, one
   binding entry, one interface method and one branch in
   `_bodyReported`, and revise the ADR again. That is small.

Verdict: questions. The RFC has to say what asks the re-read after
this return, under a and under c: the core answering it as automatic
(and what that does to the next backspace), a separate flag in the
edit's answer, or the shell asking a read after a return the core did
not do as asked. Without it, option a's safety claim ("a disagreement
is redrawn from the core") does not hold, and the extra line under c
lasts until the next keystroke rather than one or two frames.

### engineering (agent) 2026-10-09

Facts checked against main at 464892b1. The reworked RFC states them
right. `split_line`'s marker-only branch returns `finish(document,
true)` with no `automatic` (`lines.rs:50`), pinned by
`tests/operations.rs:308`. `_answered` asks a reconcile only on
`automatic` (`open_note_editor.dart:870`). `_raised` drops the change
event of the editor's own command (`:1360`). An offset-out-of-range
refusal takes `_typedRefused`'s default branch, so no burst is kept
and the read draws the note without the letter. Making the answer
`automatic` would arm the next backspace (`session.rs:124`). The files
changed since 630c580d touch none of these lines.

1. Option a changes the binding's contract (the first synchronous
   call; none is `#[frb(sync)]` today), ADR-0038 (the browser shell
   must load the function into the page), `application-api.md`'s
   "every command: asynchronous" (`:39`), `bindings.md`, the
   hand-written core interface and its fake, and the contract F099
   inherits. No wire or schema contract changes. Option b changes the
   editor slice only and breaks editor.md's "No keystroke waits for
   the core". Option c changes the edit's answer and the binding (a
   flag), or what backspace does next (`automatic`), or the editor
   slice alone (a re-read after every return).
2. Yes for option a. What a marker is and when a return ends a list
   stay in one Rust function that `split_line` also calls. The shell
   asks, draws, and asks the re-read. The re-read needs no rule: the
   shell asks it because it drew text ahead of the answer, not
   because it knows the marker. The checkbox check stays in
   `split_line`, which is right, since the body field is used only
   while checkboxes are hidden.
3. Option a's re-read adds no new mechanism. It is the one the title
   path already uses: `_wants(ReconcileReason.automatic)` before the
   send (`open_note_editor.dart:712-716`), run once nothing is in
   flight (`_reconcileWhenReady`). The read then sets `_view` and
   writes the field only where text or caret differ (`_showBody`,
   `moved`). That is what option a says. The rest of the plumbing
   still spans the core function, the binding, the generated Dart,
   the core interface and its fake, and `_bodyReported`. It adds no
   dependency and no large file. The function still has no name in
   the RFC; it needs one used the same in Rust and Dart.
4. On the host, for option a: a `cargo test` that the function and
   `split_line` agree for every marker kind; widget tests with the
   fake answering the question as data, asserting no extra line on
   the first frame, a read sent after the return's answer, and a
   letter typed next landing on the emptied line. The read assertion
   fails if the shell forgets to ask it, which is what the first
   review found missing. The Gboard input restart shows only on a
   handset.
5. To document under option a: in ADR-0038, which calls may be
   synchronous (pure, no account, no storage) and why (an answer
   before the next frame); the exception line in `application-api.md`;
   the mechanics in `bindings.md`; and `editor.md:285-290`, which
   still says this return answers `automatic`. To go back: one
   function, one binding entry, one interface method, one branch in
   `_bodyReported`, and the ADR revised again.

Option c is honest. It names all three askers and what each costs.
One sentence is too strong: "B045's first criterion then fails".
That criterion also passes if a handset measurement shows the round
trip cannot be seen. The Discussion says it right ("unless a handset
shows nothing").

Verdict: accept. The recommendation follows from the facts: only
option a removes the line on every frame, and its re-read is asked by
the shell through a path the code already has.
