# QR-code enrolment

# Abstract

Enrolment that beats typing a key

# Context

Enrolling a second device means typing a key by hand. account_keys is
already one-to-many and ADR-0019 anticipates the flow, so the backend work
is a short expiry and a single-use rule on the minted key.

# Goal

A signed-in device mints a short-lived account key and shows it as a QR
code; the second device scans it and enrols, with no secret ever typed.

# Acceptance Criteria

- A signed-in device shows a short-lived, single-use account key as a QR
  code.
- A second device enrols by scanning it, with no secret typed.
- The minted key expires and cannot be reused.

# Evidence

- ADR-0019:65-72
