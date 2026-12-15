# Clonker 10000 — Embedded Diagnostic Architecture

Chapter 25 — December 15, 2026

Status: Accepted design direction; implementation and qualification pending.

## 1. Purpose

Preserve diagnostic fidelity while minimizing runtime allocation churn,
long-lived dynamic objects, memory fragmentation risk and logging overhead.
The diagnostic system should observe the application without materially
interfering with cooperative command execution.

**Record now. Render later.**

## 2. Motivation and experimental evidence

GH23A v9 isolated Flight Recorder capture independently of serial output.
All profiles retained production dispatch and existing message formatting.

| Profile | FR capture | Serial | Result |
| --- | --- | --- | --- |
| F | ON | ON | MemoryError reproduced |
| F8 | OFF | ON | PASS |
| F9 | ON | OFF | MemoryError reproduced |
| F10 | OFF | OFF | PASS |
| F8 repeat | OFF | ON | PASS |

The three FR-disabled runs completed 540 Den WSS Picture Cycles and 360
Sunroom Roku commands without failures or recovery attempts. Post-retirement
free heap was 229760, 229744 and 229760 bytes respectively.

The existing recorder preallocates 64 object references but retains dynamically
allocated formatted strings. Numerical diagnostic providers are separate and
are evaluated on demand. The results implicate rolling log capture, but do not
prove heap fragmentation, native allocator exhaustion or a common cause with
the original approximately ten-second TCP send ETIMEDOUT Gremlin.

GH22C, GH23A and the original Gremlin remain distinct failure fingerprints.
Disabling capture is an experimental control, not a production solution.

## 3. Scope and approved requirements

- Migrate production logging throughout `firmware/clonker/` to coded events.
- Preserve existing laboratory scripts under `firmware/tests/` without mandatory rewrites.
- Permanently support the existing raw logging interface.
- Preserve numerical diagnostic providers, native failure fingerprints, snapshot persistence and download capabilities.
- Preserve severity filtering and independent recorder and serial switches.
- Preserve chronological, human-readable diagnostics.
- Preallocate recorder storage; do not retain dynamically allocated message strings.
- Avoid ordinary runtime text construction when serial output is disabled.
- Do not introduce transport, queue or recovery-policy changes as part of logging migration.

## 4. Message identifiers and catalog

Every coded message has a stable numeric ID, a unique symbolic name, severity,
descriptive template and defined parameter schema. Symbolic names follow:

`MODULE_SEVERITY_DESCRIPTION`

Severity tokens: `DEBUG`, `INFO`, `WARN`, `ERR`.

Examples (illustrative, not assigned IDs):

| Symbolic code | Descriptive template |
| --- | --- |
| ACT_INFO_QUEUED | {} / {} (depth {}) |
| ACT_INFO_EXECUTED | {} / {} completed in {} ms |
| TLS_INFO_WRAP_COMPLETE | TLS socket established in {} ms |
| TLS_ERR_WRAP_MEMORY | Insufficient memory during TLS wrap |
| WS_INFO_CONNECTED | WebSocket connection established |
| WSS_INFO_CONNECTED | Secure WebSocket connection established |
| WSS_ERR_UPGRADE_TIMEOUT | Secure WebSocket upgrade timed out after {} ms |
| LG_ERR_POINTER_SETUP | Pointer setup failed at stage {} |

### 4.1 Ownership and organization

Maintain a single authoritative catalog, organized into clearly labeled,
module-owned, appendable sections. Readers must be able to see symbolic names,
numeric IDs and descriptive templates together. A module may add messages to
its own section without renumbering existing messages.

Proposed prefixes include SYS, CFG, ACT, QUE, NET, TCP, TLS, HTTP, WS, WSS,
LG, ROKU, DENON, FR, LOG, UI and PWR. Final prefixes follow the source inventory.

Numeric IDs are permanent once assigned. Retired IDs are not reused. Catalog
versioning and compatibility rules must prevent ambiguous decoding. Severity
and lookup metadata must not require parsing symbolic names at runtime.

Reserved ranges are a candidate implementation, not a finalized allocation
scheme. Avoid large sparse lookup tables and unnecessary Python objects.

### 4.2 WS versus WSS

Use distinct WS and WSS codes for protocol-specific connection, upgrade,
send, receive and retirement events where the distinction aids diagnosis.
The shared WebSocket transport already tracks its transport type. Reuse this
state; do not duplicate transport implementations or introduce redundant state.

Underlying TLS and TCP failures retain their own layer-specific codes.
Higher-layer events may describe the consequence without obscuring the
original failure. Avoid redundant logging solely to populate every layer.

## 5. Runtime architecture

Production callers submit a numeric message ID and event parameters.
The Logger filters severity and routes events to independently enabled
recorder and serial destinations. The recorder captures compact data in
preallocated storage. A shared renderer reconstructs readable text for serial
output or on-demand snapshots.

Proposed interface (subject to allocation measurements):

```python
logger.event(ACT_INFO_QUEUED, room_id, action_id, depth)
logger.event(TLS_INFO_WRAP_COMPLETE, elapsed_ms)
```

Do not eagerly format strings, construct argument dictionaries or create
unnecessary diagnostic objects before filtering. Evaluate fixed-arity APIs
against variable argument tuples and measure actual CircuitPython behavior.
When both destinations are disabled, avoid unnecessary capture and rendering.

## 6. Structured event storage

Use bounded, reusable storage allocated during initialization. Candidate
representations include packed bytearrays and typed numeric arrays.

Capture event-time timestamp, message ID and required parameters. Severity
may be derived from immutable catalog metadata. Store numeric identifiers,
integer counters, compact timing values and enumerated states wherever practical.

Do not retain references to transient task dictionaries, exceptions, mutable
configuration objects or dynamically generated strings.

Parameter encoding must preserve sign, range, units and required precision.
Configuration-derived names must decode to the values valid at event time,
even after configuration changes. Timestamp reconstruction must preserve
chronology and distinguish clock synchronization changes and counter wrap.

Record capacity, record width, parameter count, overflow handling and timestamp
encoding remain open until the inventory and laboratory measurements are complete.
Retain explicit overwrite and loss accounting. A diagnostic failure must not
cause command failure or recursively invoke logging.

## 7. Permanent raw logging compatibility

Retain existing interfaces, including debug(), info(), warning(), error(),
log() and the direct Flight Recorder record() interface. Audit their actual
signatures and consumers before implementation. Preserve existing flags and
recorder retrieval, statistics and clear operations.

Reserve four coded identifiers for arbitrary text:

- LOG_DEBUG_RAW
- LOG_INFO_RAW
- LOG_WARN_RAW
- LOG_ERR_RAW

Raw means already constructed arbitrary text, not obsolete functionality.
Dynamic parameters in structured messages do not make them raw messages.

Copy raw text into bounded, reusable storage rather than retaining individual
Python strings. Exceptional text from production coded events may also use
bounded text storage when necessary. Preserve chronological ordering between
raw and structured events. Explicitly mark truncation or unavailable text;
never silently associate overwritten text with the wrong event.

Existing tests need not migrate to the new event API. Compatibility does not
imply unlimited text retention: document and test any bounded-text behavior
or output-format differences against existing consumers.

## 8. Human-readable output

Use the same renderer for live serial output and reconstructed FR history.
The standard line format is:

`[timestamp] MODULE_SEVERITY_DESCRIPTION: Descriptive text`

Illustrative output:

```text
[+00963.4s] ACT_INFO_QUEUED: Sunroom / nav-up (depth 1)
[+00963.5s] ROKU_INFO_HTTP_COMPLETE: HTTP 200 (63.8 ms)
[+00964.1s] LOG_INFO_RAW: Beginning laboratory trial 30
[+00965.5s] WSS_INFO_CONNECTED: Secure WebSocket connection established
[+00966.2s] TLS_ERR_WRAP_MEMORY: Insufficient memory during TLS wrap
```

Symbolic codes must be visible in output, not hidden behind numeric IDs.
Readers should be able to recognize and search codes in source, documentation
and historical snapshots. Preserve existing timestamp semantics where practical.

Keep the numerical diagnostics and recent log sections of FR snapshots.
Rendering and snapshot collection may allocate on demand; prefer streaming
output to avoid constructing a complete formatted history unnecessarily.
Preserve snapshot rotation and nonfatal persistence failure behavior.

## 9. Message reference

Create `docs/DIAGNOSTIC_MESSAGE_REFERENCE.md` from the authoritative catalog
once real message IDs and schemas exist. Prefer a development-time generator
rather than maintaining duplicate hand-edited definitions.

Include numeric ID, symbolic name, severity, template, parameter definitions
and useful troubleshooting notes. Validate uniqueness and schema consistency.
Do not publish illustrative IDs as assigned production identifiers.

## 10. Implementation sequence

1. Inventory all production logging calls and direct recorder consumers.
2. Classify static messages, dynamic values, arbitrary text, severity and hot-path frequency.
3. Audit timestamp generation, existing compatibility APIs and snapshot consumers.
4. Select catalog representation, record encoding and bounded raw-text policy.
5. Establish laboratory baselines and prototype storage and rendering.
6. Validate preallocated retention independently of broad caller migration where practical.
7. Introduce compatible Logger and Flight Recorder infrastructure.
8. Migrate production modules individually, prioritizing measured hot paths.
9. Generate the message reference and audit remaining raw production calls.
10. Complete integrated regression and GH23A qualification before accepting production deployment.

Use full file replacements for substantial changes, syntax-check them and verify
user-pushed changes against GitHub. Keep the application coherent at each
migration checkpoint. Preserve GH23A v9 as a comparative baseline; add new
laboratory experiments separately or through clearly documented profiles.

## 11. Validation and acceptance

Measure on the target Pico 2 W and actual CircuitPython version, not only desktop Python.
Compare initialization footprint, retained heap, transient allocation behavior,
contiguous allocation availability if reliably measurable, execution latency and
GH23A outcomes. Free Python heap alone is not a native TLS memory measurement.

Test recorder wraparound, clear, ordering, parameter limits, raw-text truncation,
configuration changes, clock transitions, severity filtering, destination switches,
rendering equivalence, snapshot rotation and error handling. Verify existing
laboratory APIs and consumers without mandatory rewrites.

Repeat full cross-room GH23A workloads with capture enabled and compare with
F, F8, F9 and F10 baselines. Record settings, reset method and serial state.
Regression-test LG WS/WSS, Roku, Denon, custom actions, volume pacing, configuration
and user interface behavior. Observe original Gremlin behavior separately.

Acceptance requires production callers to use coded events, except compatibility
implementation and explicitly documented exceptional cases; no retained dynamic
message strings; bounded recorder memory; readable chronological output; preserved
numerical diagnostics; and no unacceptable responsiveness or stability regression.

Near-zero ordinary capture allocations are a design target, not a demonstrated
property. Static catalogs, packed records, raw buffers and compiled .mpy options
must be evaluated for their actual costs. No specific memory savings or Gremlin
resolution is claimed before measurement.

## 12. References

- [Transport Failure Laboratory](../firmware/tests/TRANSPORT_FAILURE_LAB.md)
- [GH23A Adapter Isolation Laboratory](../firmware/tests/test_adapter_isolation.py)
- [Development History](DEVELOPMENT_HISTORY.md)
- [Current Investigation](CURRENT_INVESTIGATION.md)
- [TCP Gremlin Investigation](TCP_GREMLIN_INVESTIGATION.md)
- [Python Execution Context Investigation](PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md)

**One Monster. One Dumb Queue. Record now. Render later.**
