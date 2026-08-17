# Set and change the passphrase from the account screen

# Abstract

An account keeps the wrap it was born with

# Context

KeyringVault.withPassphrase/withoutPassphrase are built and tested and PUT
/account/key-material is the write, but no screen calls them - so today an
account can never change its recovery wrap.

# Goal

Add the flow behind a button on account_screen.dart: set a passphrase,
change it, remove it, each re-wrapping the keyring and uploading the new
material. Correct ADR-0020, which lists passphrase change as built.

# Acceptance Criteria

- A passphrase can be set, changed and removed from the account screen, each
  re-wrapping the keyring and uploading new material.
- A wrong current passphrase can never leave the account with a wrap nobody
  can open: verify before writing, upload is the commit point.
- The UI says what the passphrase does and does not protect, consistently
  with doc/recovery.md.
- ADR-0020 no longer lists passphrase change as built while it is not.

# Evidence

- ADR-0020:56-80
- recovery.md:9-13
- keyring_vault.dart:78-107
