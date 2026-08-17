# Key rotation and epoch re-wrap

# Abstract

The format supports it; nothing performs it

# Context

ADR-0020 keeps rotation deliberately unbuilt while making the format carry
an epoch.

# Goal

Building it means re-wrapping the keyring under a new master key,
re-encrypting or dual-reading existing records, and a migration that cannot
lose a record halfway. Worth doing only once there is a reason to rotate - a
leaked passphrase is handled by F002 today.

# Acceptance Criteria

- The keyring can be re-wrapped under a new master key.
- Existing records are re-encrypted or dual-read, under a migration that
  cannot lose a record halfway.
- There is a stated reason to rotate before any of it is built.

# Evidence

- ADR-0020:56-80
