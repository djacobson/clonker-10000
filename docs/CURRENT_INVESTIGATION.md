# Clonker 10000 — Current Investigation

Last updated: December 13, 2026
Chapter 23 — The Monster Explores Its Inner Limits

## 1. Purpose

This is the living engineering checkpoint.

Read this document at the beginning of each new
development conversation.

This document is a rolling checkpoint, not a history.

Full-document replacement is the preferred update
method. Expect most of its contents to be replaced
as investigations evolve.

Retain only information relevant to current work,
outstanding investigations and applicable decisions.

Remove completed procedures, obsolete hypotheses
and superseded findings.

Preserve historical information in the dedicated
reference documents and DEVELOPMENT_HISTORY.md.

Target approximately 150 lines. Do not allow this
document to become another continuously growing
historical reference.

## 2. Production baseline

- Raspberry Pi Pico 2 W.
- CircuitPython 11.0.0.
- Clonker Config v5.
- One dispatcher and one Dumb Queue.
- Cooperative TCP, TLS, HTTP and WebSocket transports.
- Persistent Roku HTTP and Denon TCP.
- Existing volume pacing and braking policies.
- LG authenticated SSAP and pointer WS/WSS.
- Existing pairing and bounded failure handling.
- Adapter-owned resource retention and idle fast paths.
- Flight Recorder and Native Failure Fingerprinter.
- Roku + Denon recipe with LG Picture Cycle.

Private settings.toml:

```toml
CIRCUITPY_HEAP_START_SIZE = 196608
CIRCUITPY_PYSTACK_SIZE = 8192
```

Dedicated development hardware: clonker-dev,
Pico 2 W running CircuitPython 11.0.0.

## 3. Active investigation A — Original TCP Gremlin

The characteristic approximately ten-second native
TCP send stall and ETIMEDOUT remain unresolved.

FR143 from Chapter 22 demonstrated successful WSS
reestablishment and command execution between two
characteristic Gremlin failures without a reboot.

Historically, the Gremlin frequently persisted until
the Clonker was physically power-cycled.

With the enlarged production PYSTACK, the Gremlin
appears potentially less persistent and naturally
recoverable.

This behavioral change is important but causation
by PYSTACK enlargement has not been established.

### Next production test

Retain the current firmware and memory settings.

When the Den LG Picture Cycle encounters the Gremlin:

1. Do not reboot or power-cycle the Clonker.
2. Retry the Picture Cycle immediately.
3. If unsuccessful, retry following an idle interval.
4. If still unsuccessful, switch to the Sunroom,
   exercise Roku navigation, return to the Den
   and retry.
5. Stop the recovery sequence when recovery occurs.
6. Perform two additional Picture Cycles.
7. Wait 60 seconds.
8. Perform one final Picture Cycle.
9. Capture the Flight Recorder.

Record actual idle intervals and recovery checkpoints.

Chapter 23 begins a new FR numbering series.
Do not confuse new captures with historical FR numbers.

## 4. Active investigation B — Python execution stack

GH-22C reproduced an immediate native TLS EINVAL
during LG pointer discovery transmission.

Ordinary nested Python functions reproduced the
execution-context sensitivity.

Controlled PYSTACK comparison:

- 2048 bytes: FAIL.
- 4096 bytes: PASS.
- 2048 bytes: FAIL.

Production now uses 8192 bytes.

GH-22C and the original TCP Gremlin remain distinct
failure fingerprints. No common root cause is proven.

### Next source analysis

Resume the Chapter 22 comparative Python execution
overhead investigation beginning with device_adapters.py.

Trace the LG, Roku and Denon adapter execution paths.

Compare:

- Nested Python call depth.
- Interpreter frame allocation requirements.
- Exception-handling context.
- Adapter coordination and dispatch overhead.
- Shared transport execution layers.
- Idle versus active command execution paths.
- Potentially unnecessary intermediate calls.

Recover or reconstruct the earlier comparative analysis
before proposing production changes.

Exact earlier comparative findings remain unrecovered.

Call depth alone is not a measurement of PYSTACK bytes.

## 5. Subsequent platform investigations

- PYSTACK utilization and diagnostic capabilities.
- Native C stack capacity and utilization.
- Native allocator availability and fragmentation.
- CYW43, lwIP, socket and mbedTLS resource limits.

Use clonker-dev for disruptive experiments.

Stock firmware does not expose the investigated
micropython stack and memory instrumentation APIs.

Preserve GH-22B and GH-22C laboratory baselines.

## 6. Decisions and exclusions

- Preserve the existing production architecture.
- Do not introduce additional dispatchers or queues.
- No new automatic Gremlin recovery policy.
- No platform migration currently authorized.
- Web Workflow is disabled; investigation closed.
- Do not revisit Web Workflow resource measurements.
- Chapter 22 documentation checkpoint is complete.
- Do not repeat broad documentation rewrites.
- Distinguish observations from causal hypotheses.

## 7. Development workflow

Authoritative repository:

https://github.com/djacobson/clonker-10000

Consult current repository source before proposing edits.

Provide exact line numbers and pasteable replacements.
Present multiple edits in descending line-number order.

The user performs edits and pushes.
Verify the pushed changes before proceeding.

Update this checkpoint before changing chapters.

## 8. Reference documents

- PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md
- TCP_GREMLIN_INVESTIGATION.md
- CIRCUITPYTHON_PLATFORM_TUNING.md
- DEVELOPMENT.md
- FIRMWARE_NETWORK.md
- DEVICE_ADAPTER_DESIGN.md
- ../firmware/tests/TRANSPORT_FAILURE_LAB.md

**Know the platform. Preserve the Monster.**