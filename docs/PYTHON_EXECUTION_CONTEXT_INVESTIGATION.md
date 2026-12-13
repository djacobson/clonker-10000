# Python Execution Context Investigation

**Investigation:** GH-22C  
**Chapter:** 22  
**Started:** December 13, 2026  
**Status:** Open — reproducible laboratory failure; root cause unconfirmed

## 1. Objective

Investigate whether the Python execution context surrounding otherwise equivalent network operations influences native networking behavior on CircuitPython. Determine whether this finding can help explain the production Clonker TCP Gremlin without assuming that the two failures share a root cause.

## 2. Experimental foundation

Testing uses the dedicated `clonker-dev` Pico 2 W running CircuitPython 11.0.0, the GH-22B production dispatcher lifecycle lab (`test_lg_dispatcher_lifecycle.py`), and its subsystem isolation wrapper (`test_lg_subsystem_isolation.py`). The workload is the Den LG WSS Picture Cycle: one SSAP launcher request followed by six pointer commands. WSS receive pacing is enabled and idle retirement is disabled in the captured runs.

The experiments vary the surrounding Python execution context while retaining the same underlying Picture Cycle workload. Successful controls and failing variants have been observed without requiring a change to the production networking implementation.

## 3. Observed execution-context behavior

Representative REPL experiments use wrapper mode B and assign `wrapper.lab.service = wrapper.service` before invoking `wrapper.lab.run('P')`.

| Execution context | Observed outcome |
| --- | --- |
| `exec` containing an ordinary `if True: pass` block before the lab invocation | PASS |
| `exec` containing the lab invocation followed by a `try: pass` / `except Exception: raise` block | FAIL — EINVAL |
| `exec` defining an unused function containing a `try` / `except` block, then invoking the lab outside that function | PASS |
| Additional context variants | Both PASS and repeatable EINVAL failures observed |
| Direct lab invocation after clearing the previous test error latch | PASS in the same interpreter session |

These are representative observations, not a complete command-by-command experiment ledger. In particular, the failing `exec` example places the exception-handling block after the lab invocation; the observation therefore does not establish that an actively executing exception handler is necessary to produce the failure. Compilation, frame layout, allocation, timing and other context-dependent effects remain possible explanations.

## 4. Laboratory failure fingerprint

The failing runs exhibit a consistent sequence:

- The WSS control connection opens successfully.
- The SSAP launcher request is transmitted and acknowledged.
- The first pointer action initiates pointer discovery over the existing control connection.
- A native TLS write fails with `OSError(22)` (`EINVAL`).
- The adapter records `runtime_send`, with role `control`; setup diagnostics identify `pointer_discovery_send`, with setup role `pointer`.
- No pointer connection opens and no pointer command is transmitted in the failing cycle.
- The dispatcher reports an LG transmission failure and the Dumb Queue cancels the failed sequence.

Representative failure measurements:

| Diagnostic | Observation |
| --- | --- |
| TLS operation | `write`, stage `native_io` |
| Native error | 22 / EINVAL |
| TLS write duration | Approximately 1.6 ms |
| Remaining operation deadline | Approximately 9,974 ms |
| Clonker deadline expired | False |
| Raw socket writable | True |
| Raw poll flags | 4 or 5 |
| Raw socket error / hangup | False / False |
| TCP proxy send errors / stalls | 0 / 0 |
| Wi-Fi connected | True |

The TCP proxy reports no corresponding send error or long stall in these captures. This does not prove that the TCP or lower networking layers are uninvolved; it establishes only that the observed failure is surfaced by the native TLS write and is not accompanied by the recorded TCP send-stall signature.

## 5. Same-interpreter recovery

A particularly useful experiment demonstrated PASS -> FAIL -> PASS without restarting the Python interpreter.

The test harness initially refused a subsequent run because its previous-error guard was still set, reporting `RuntimeError: Start with a fresh interpreter session`. Clearing the test error latch and invoking the lab directly allowed the next cycle to complete:

```python
wrapper.lab.actions._last_error = None
wrapper.lab.run('P')
```

The successful recovery run recorded:

- One new control connection and one new pointer connection.
- One SSAP request transmitted and acknowledged.
- Six pointer commands transmitted.
- Zero new failures.
- Transport and sequence results both PASS.
- Execution time approximately 4.279 seconds.

Cumulative adapter counters retained three control opens, two pointer opens, three SSAP acknowledgments, twelve pointer sends and one failure. The previous native failure fingerprint remained visible in the diagnostic history.

This distinguishes a retained historical failure from a new failure. Clearing the latch permits another laboratory run; it is not a demonstrated repair of native TLS state. The successful retry establishes that the laboratory EINVAL condition does not necessarily persist until an interpreter restart or hardware power cycle. The interval between failure and recovery was not controlled, and the lab retires its connections at completion.

## 6. Relationship to the production TCP Gremlin

| Characteristic | GH-22C laboratory EINVAL | Production TCP Gremlin |
| --- | --- | --- |
| Observed error | EINVAL (22) | Commonly ETIMEDOUT (116) |
| Timing | Immediate native TLS write failure | Characteristic native TCP send stall near 10 seconds |
| Recorded TCP send stall | Absent in captured failures | Present in characteristic captures |
| Recovery | Successful later run in same interpreter demonstrated | Persistent episodes have required a Clonker power cycle in observed tests |
| Python execution context | Outcome associated with context variants | Possible influence; not established |

Both investigations concern native networking failures encountered during otherwise legitimate Clonker operations. They must remain distinct until evidence establishes a causal connection. GH-22C is not a confirmed reproduction of the original production Gremlin.

## 7. Findings and open questions

### Established observations

- Changing the surrounding Python execution context is associated with materially different outcomes for the same logical network workload.
- The laboratory EINVAL fingerprint has been reproduced repeatedly at pointer discovery.
- Successful controls complete the entire Picture Cycle, generally in approximately 4.2–4.4 seconds in the captured runs.
- The laboratory failure can be followed by a successful run without an interpreter restart.
- Neither a Clonker deadline expiration nor a recorded long TCP send stall explains the captured EINVAL failures.

### Hypotheses — not established causes

- Python frame or exception-handling metadata may influence native execution indirectly.
- Differences in allocation layout, garbage collection, object lifetime or native memory pressure may contribute.
- Timing or scheduling differences may expose a latent TLS or lower-layer networking defect.
- The production Gremlin may be another manifestation of context-sensitive native networking behavior, or an independent defect.

Total free Python heap is not a measurement of native allocator health, fragmentation or C stack availability. The current evidence does not establish a memory corruption, stack overflow, garbage collection defect or specific CircuitPython implementation bug.

## 8. Next investigation opportunities

1. Preserve exact passing and failing commands and repeat paired trials with consistent reset, idle and TV state conditions.
2. Reduce the execution-context difference while preserving the same network workload; distinguish compiled-but-unexecuted exception blocks from active exception contexts and ordinary function calls.
3. Record allocation and timing differences without unnecessarily perturbing the workload.
4. Trace the CircuitPython native TLS write error mapping and its underlying return paths to identify the source of EINVAL.
5. Determine whether an independent minimal TLS workload can exhibit the same context-sensitive behavior.
6. Only after the laboratory fingerprint is understood, evaluate whether the same mechanism can explain the production TCP send-stall fingerprint.

Keep the investigation on `clonker-dev`. No production workaround or architectural change is justified by these results alone.

## 9. Related documentation

- `TCP_GREMLIN_INVESTIGATION.md` — original production TCP stall investigation.
- `TRANSPORT_FAILURE_LAB.md` — standalone transport failure laboratory.
- `DEVELOPMENT_HISTORY.md` — Chapter 22 development history.

Chapter 22 remains open. This document records a separate investigation thread and does not supersede the original TCP Gremlin findings.
