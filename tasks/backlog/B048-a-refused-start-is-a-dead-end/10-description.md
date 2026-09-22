# Give a phone whose core will not start a way out

# Abstract

A database written by an earlier build makes `start()` refuse, and the
screen that says so has no retry, no sign-out and no way to clear the
device — force-quitting brings back the same screen.

# Context

```yaml
mobile/lib/main.dart:88-104
  _settle catches the refusal and sets _refusal, which is never cleared
mobile/lib/main.dart:130-134,155-169
  build renders _Probe - an AppBar and a centred Text, no actions
mobile/lib/notes/list/notes_list_screen.dart:63,93-102,200-224
  the same shape of failure after Phase.open gets _Trouble, with a
  retry
```

Found on a handset during `F112`: the device held a database from an
earlier build, the core refused to open it, and the app had nothing to
offer. The startup refusal is the one place with no retry, and it is
the place a person cannot get past by any other route — every later
failure is behind a screen with an escape.

Nothing about the account is lost: the keyring and the token are
intact, and a fresh database would enrol again. The app simply never
offers it.

`B049` is why the screen also names the wrong reason.

# Goal

A person whose core will not start can do something about it from the
screen that tells them.

# Acceptance Criteria

- The refusal screen offers a retry that actually re-runs the start,
  and clears the refusal when it succeeds.
- It offers a way off the device — signing out, or clearing this
  device's data — with what that costs stated plainly before it is
  done.
- A widget test drives a refused start, presses the retry against a
  fake that then succeeds, and asserts the app reaches the list.
- The behaviour is checked by hand on a handset with a stale database,
  and the verdict recorded.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review — found on the phone; a database from an earlier
  build makes `start()` refuse and the screen is a dead end
- `mobile/lib/main.dart:88-104`, `:130-134`, `:155-169`
- `mobile/lib/notes/list/notes_list_screen.dart:200-224` — the shape
  this should have
- `B049` — the reason shown is the wrong one
- `B040` — the core-side session that cannot be recovered either
