# Clonker 10000 — Current Investigation

Last updated: December 15, 2026
Chapter 25 — Embedded Diagnostic Architecture

## 1. Purpose

This is the living engineering checkpoint, not a history.
Read it at the beginning of each development conversation.
Replace superseded material; preserve history in dedicated
reference documents and DEVELOPMENT_HISTORY.md.
Full-document replacement is preferred. Target approximately
150 lines rather than continuously accumulating history.

## 2. Production baseline

- Raspberry Pi Pico 2 W; CircuitPython 11.0.0 alpha.
- Clonker Config v5; one dispatcher and one Dumb Queue.
- Cooperative TCP, TLS, HTTP and WebSocket transports.
- Persistent Roku HTTP and Denon TCP.
- Existing volume pacing and braking policies.
- LG authenticated SSAP and pointer WS/WSS.
- Existing pairing, bounded recovery and adapter retention.
- Flight Recorder and Native Failure Fingerprinter.
- Roku + Denon recipe with LG Picture Cycle.

Private settings.toml:

```toml
CIRCUITPY_HEAP_START_SIZE = 196608
CIRCUITPY_PYSTACK_SIZE = 8192
```

Dedicated laboratory hardware: clonker-dev, Pico 2 W.
No production changes were made during GH23A isolation.

## 3. Immediate priority — Diagnostic architecture

Read DIAGNOSTIC_ARCHITECTURE.md before implementation.

GH23A v9 independently isolated recorder and serial output
while retaining full production dispatch and message formatting.

| Profile | FR capture | Serial | Result |
| --- | --- | --- | --- |
| F | ON | ON | MemoryError reproduced |
| F8 | OFF | ON | PASS |
| F9 | ON | OFF | MemoryError reproduced |
| F10 | OFF | OFF | PASS |
| F8 repeat | OFF | ON | PASS |

The three FR-disabled runs completed 540 Picture Cycles and
360 Roku commands with zero failures or recovery attempts.
Post-retirement heap: 229760 / 229744 / 229760 bytes.
F9 failed after five pictures and four Roku commands;
initial and first follow-up pointer tls_wrap MemoryError
occurred after approximately 45 ms. Second follow-up passed.

The recorder retains dynamically allocated strings in a
preallocated 64-reference ring. Rolling capture is a leading
candidate contributor; the precise memory mechanism is unproven.
Disabling capture is not an accepted production solution.

### Approved direction

- Stable numeric IDs and MODULE_SEVERITY_DESCRIPTION codes.
- Static templates and module-owned catalog sections.
- Distinct WS and WSS diagnostic codes where meaningful.
- Preallocated structured event storage and deferred rendering.
- Shared renderer for serial and recorder output.
- Permanent raw APIs with LOG_DEBUG_RAW, LOG_INFO_RAW,
  LOG_WARN_RAW and LOG_ERR_RAW codes.
- Bounded raw text storage; no retained dynamic message strings.
- Preserve numerical diagnostics, failure fingerprints,
  destination switches, snapshot persistence and downloads.
- Migrate production callers under firmware/clonker/.
- Existing laboratory scripts need not be rewritten.
- Generate DIAGNOSTIC_MESSAGE_REFERENCE.md from the catalog.

### Next engineering steps

1. Inventory every production logging call and direct recorder
   consumer, with current source file and line references.
2. Classify severity, static/dynamic content, parameter types,
   hot-path frequency and eagerly formatted discarded messages.
3. Audit clock semantics, compatibility APIs and snapshot consumers.
4. Evaluate catalog representation, fixed-arity interfaces,
   record encoding and bounded raw text policy.
5. Prototype and measure on clonker-dev before production changes.
6. Introduce compatible infrastructure and migrate module by module.
7. Qualify with capture enabled against GH23A v9 baselines.

Record width, capacity, numeric assignments, raw buffer sizes
and catalog representation are not finalized. Measure actual
allocation and latency costs; do not assume zero allocations.

## 4. Outstanding failure investigations

Keep the three fingerprints distinct:

- Original Gremlin: approximately ten-second native TCP send
  ETIMEDOUT, observed in production, not reproduced in the lab.
- GH22C: immediate execution-context-sensitive native TLS EINVAL.
  PYSTACK comparison 2048 FAIL / 4096 PASS / 2048 FAIL.
  Production retains 8192 bytes for its demonstrated benefit.
- GH23A: pointer WSS tls_wrap MemoryError, sometimes naturally
  recoverable, associated with rolling recorder capture.

No common root cause has been established. FR143 demonstrated
successful WSS reestablishment between characteristic original
Gremlin failures. Historical failures often persisted until reboot.
If the original Gremlin recurs, record immediate and delayed
retry outcomes, cross-room activity and actual idle intervals;
capture FR evidence before reboot where practical. Preserve
existing recovery policy; no new automatic recovery is authorized.

## 5. Deferred investigations and exclusions

- Dispatcher and Dumb Queue allocation optimization.
- Comparative execution overhead and PYSTACK utilization.
- Native C stack and allocator capacity and fragmentation.
- CYW43, lwIP, socket and mbedTLS resource limits.
- No platform migration currently authorized.
- Web Workflow investigation closed; do not reopen.
- Preserve GH22B, GH22C and GH23A v9 laboratory baselines.
- No unrelated transport, queue or recovery changes in Chapter 25.

## 6. Development workflow

Authoritative repository:
https://github.com/djacobson/clonker-10000

Consult current source before proposing edits. Read the embedded
checkpoints in firmware/tests/test_adapter_isolation.py.
Provide exact line numbers and descending-order edits for small
changes; complete downloadable replacements for substantial changes.
Syntax-check executable replacements. User edits and pushes;
verify each push before proceeding. Use PuTTY for laboratory REPL.
Keep implementation checkpoints coherent and testable.
Update this document before changing chapters.

## 7. References

- DIAGNOSTIC_ARCHITECTURE.md
- DEVELOPMENT_HISTORY.md
- TCP_GREMLIN_INVESTIGATION.md
- PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md
- CIRCUITPYTHON_PLATFORM_TUNING.md
- DEVELOPMENT.md
- FIRMWARE_NETWORK.md
- DEVICE_ADAPTER_DESIGN.md
- ../firmware/tests/TRANSPORT_FAILURE_LAB.md
- ../firmware/tests/test_adapter_isolation.py

**One Monster. One Dumb Queue. Record now. Render later.**
