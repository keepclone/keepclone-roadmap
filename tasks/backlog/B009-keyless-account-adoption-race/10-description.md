# Defend the keyless-account adoption race

# Abstract

Two devices adopting one account, later upload wins

# Context

When two devices enrol into an account with no key material inside one round
trip, both generate a keyring and the later PUT wins - the first device's
records become permanently unreadable, silently. encryption.md records this
as accepted and undefended.

# Goal

Make PUT /account/key-material conditional on there being no material (or on
a version the client read), and have the loser re-fetch and unlock instead
of overwriting.

# Acceptance Criteria

- A second device cannot overwrite key material that already exists.
- The loser of the race re-fetches and unlocks rather than keeping a keyring
  nobody else can read.
- doc/encryption.md no longer records the race as accepted and undefended.

# Evidence

- encryption.md:100-104
- ADR-0020
