# Live delivery

# Abstract

Clients poll every five seconds

# Context


A 5s Timer.periodic is the delivery mechanism, which is fine for one
person's devices and wrong for latency, battery, and server load.

While the latency part is not a big problem (nice-to-have only) the
question is also if there is an actual use case where we need server-push
for as a must-have functional requirement and where sync on app open is
not good enough. A use case could be syncinc reminders: setting a reminder
on one device would schedule a reminder notifications on all devices without
opening all devices first for sync. But that might be solvable independently
of the normal push-model for user data (notes, settings, etc).

# Goal

Add server-push delivery (SSE or WebSocket) with the poll kept as the
fallback, and FCM or APNs wake-up on mobile so a backgrounded app catches up
without polling. The cursor protocol does not change - only what triggers a
pull.

# Acceptance Criteria

- Clients learn about changes without polling, with the 5s poll kept as the
  fallback.
- A backgrounded mobile app catches up through FCM or APNs.
- The cursor protocol is unchanged: only what triggers a pull.

# Evidence

- architecture.md:312-315
- app.dart:141
