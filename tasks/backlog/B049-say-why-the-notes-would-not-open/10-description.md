# Say why the app could not open its notes on this phone

# Abstract

When the core refuses to open the notes database, for example because an
older build wrote it, the app says "the core has not been started"
instead of the real reason. The real reason is reported, but the app
throws it away before it reaches the screen, so neither the person nor
whoever helps them learns what was wrong.

# Context

```yaml
core/bindings/flutter/src/actor.rs:134-147
  a failed Actor::spawn propagates out and leaves the ACTOR slot None
core/bindings/flutter/src/api.rs:38-49
  "a core that could not open its database puts an error there rather
  than throwing here" - the real reason goes onto the event stream
mobile/lib/core/bridge_core_client.dart:12-13,50
  raised.handleError(_theVerdictOnStart), and
  static void _theVerdictOnStart(Object _) {} - the reason is dropped
core/bindings/flutter/src/actor.rs:150-158
  the Command.start dispatch then meets an empty slot and answers
  CoreUnavailable::not_started
core/bindings/flutter/src/api.rs:146-151
  "the core has not been started"
mobile/test/core/core_client_test.dart:79-104
  a test asserts the swallow: "a core that will not start leaves no
  error on the stream"
```

`5acb828` made the screen say the kind and the message. They are the
wrong kind and the wrong message: the person is told the core was not
started, when what happened is that it refused a database an older
build wrote.

The swallow is deliberate — an error on a broadcast stream nobody
listens to crashes the app — but the reason it carries is the only
diagnosis there is, and it goes in the bin.

# Goal

The refusal a person is shown is the one the core actually made.

# Acceptance Criteria

- The reason the core refused reaches the caller of `start`, whether by
  keeping the stream's error against the next dispatch or by handing it
  back through the dispatch itself.
- A stale-schema refusal reads as a stale schema on the screen, and
  says what it names.
- The stream still cannot crash the app with an unhandled error, and
  the test that asserts that is updated rather than deleted.
- `cd core && cargo test` and `cd mobile && fvm flutter test` are
  clean.

# Evidence

- `F112`'s review — found on the phone, the refusal escaping despite
  `BridgeCoreClient.handleError`
- `core/bindings/flutter/src/api.rs:38-49`, `:146-151`
- `core/bindings/flutter/src/actor.rs:134-158`
- `mobile/lib/core/bridge_core_client.dart:12-13`, `:50`
- `mobile/test/core/core_client_test.dart:79-104`
- `B048` — the screen this reason is shown on
