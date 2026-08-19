# Log

## The `kIsWeb` widening was wrong, and the plan said to check

The plan carried a conditional headers bound — 10 s off the web, 30 s on it —
because `BrowserClient` was believed to complete `send` only after the whole
body had arrived, collapsing the two phases into the first. It told the
executor to read the installed `package:http` before relying on that, and
"if `BrowserClient` has since become streaming, drop the conditional and use
10 s everywhere".

It has. In `package:http` 1.6.0, `BrowserClient.send` awaits `fetch`, which
resolves when the *headers* are in, and returns a `StreamedResponseV2` whose
body is read lazily from the response's `ReadableStreamDefaultReader`. Its
own doc comment says the asymmetry the other way round — "responses are
streamed but requests are not" — so what web buffers is the request body,
not the answer.

So the conditional is gone, the constants file needs no `flutter/foundation`
import, and the bound is 10 s / 20 s on every platform. **This makes one
acceptance-criterion bullet in `10-description.md` false as written** — the
one asserting the phases collapse on web and the headers bound widens to
30 s there. The criterion behind it ("a slow but working server is not cut
off: the bound is split so that the aggressive half applies only where size
cannot make it slow") is met on every platform, and more simply than the
description expected.

## Two files in the plan's table needed no change

`auth/auth_module.dart` and `auth/domain/auth_service.dart` are listed as
having to pass the defaults through. They do not: the defaults live on
`ApiClient`'s three constructors, defaulted from the constants, so the three
construction sites inherit them by saying nothing — which is what the plan's
own reasoning for a separate constants file asks for ("so the numbers are
not repeated at three construction sites"). Changing them would have put the
numbers back at the sites.

## Where the trap went

`doc/architecture/traps/schema.yml` wants a trap beside its subject, and the
client has no networking page — the closest thing is
`frontend/doc/architecture/sync-scheduler.md`, which already owns "what
happens when it fails", the failure classification, and both of the now-false
sentences about `ApiClient` setting no request timeout. The trap is there,
binding `frontend/lib/core/network/**`. A page of its own would have been a
new index entry for one subject; if `core/network` grows one later, the
heading moves with its `binds:` intact.

## What was left alone on purpose

`_exitPushTimeout` stays two seconds. It bounds the desktop close-button
window, not the request underneath it, and the request's own bound is
deliberately generous enough that a close button would not accept it. Both
`ADR-0021`'s revision note and `sync-scheduler.md` argued the two-second
value *from* the missing request timeout, so both had to be reworded even
though the number does not move.
