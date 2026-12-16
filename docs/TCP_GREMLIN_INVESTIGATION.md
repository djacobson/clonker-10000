# TCP Gremlin Investigation

## 1. Purpose

This document preserves the ongoing investigation into intermittent TCP socket abnormalities encountered during development of the Clonker 10000.

The investigation began during Chapters 18 and 19 and became a dedicated standalone experimental effort in Chapter 20.

Its objectives are to:

- Understand the underlying networking abnormalities.
- Distinguish application defects from platform defects.
- Reproduce the production failure independently of the Clonker firmware.
- Establish whether CircuitPython, its underlying networking implementation, or another component is responsible.
- Identify practical production mitigations.
- Eventually provide CircuitPython maintainers with a useful, reproducible defect report, if warranted.

This is a living investigation document. It is not a declaration that a particular platform defect has been conclusively identified.

## 2. Production Environment

The production Clonker environment at the beginning of this investigation:

| Component | Configuration |
|---|---|
| Microcontroller | Raspberry Pi Pico 2 W |
| Runtime | CircuitPython 10.3.1 |
| Python heap setting | CIRCUITPY_HEAP_START_SIZE = 196608 |
| Configuration schema | Version 5 |
| Dispatch architecture | Cooperative dispatcher and Dumb Queue |
| Roku transport | Persistent HTTP |
| Denon transport | Persistent TCP |
| LG transport | WebSocket and secure WebSocket |
| Diagnostics | Flight Recorder and Failure Fingerprinter |

The Clonker uses shared TCP, TLS, HTTP and WebSocket transport machinery, with device-specific behavior contained within adapters wherever practical.

The standalone experiments are intentionally independent of this production architecture.

## 3. The Original Gremlin

The most troublesome production manifestation occurs during communication with the Den LG television, which requires secure WebSocket communication.

Typical symptoms include:

- A Picture Cycle Custom Action begins successfully but stalls partway through its sequence.
- Quick Settings may appear without subsequent navigation commands taking effect.
- Subsequent commands may fail to make useful progress.
- Failures sometimes follow an idle period or unrelated device activity.
- Repeated operations may occasionally succeed without intervention.
- Restarting the Clonker or power cycling the television has sometimes restored normal behavior.

The Sunroom LG television, which uses an unsecured WebSocket connection, has generally exhibited better reliability.

The term **10 ms Gremlin** originated from observed socket operation timing during investigation of the production failure.

It is an informal name for an observed behavioral signature, not an established diagnosis.

### 3.1 Possible Config Server Relationship

The Clonker configuration HTTP server has also exhibited intermittent networking abnormalities, particularly during repeated browser reloads and configuration saves.

Some characteristics appear similar to the LG networking problem.

However, a common underlying cause has not been established.

### 3.2 Important Qualification

The Den LG television itself cannot yet be eliminated as a contributing factor.

Power cycling the television has occasionally restored reliable operation, and television menu sluggishness has also been observed.

Neither observation establishes where the underlying defect resides.

## 4. Chapter 18 — Transport Architecture

Chapter 18 substantially improved the Clonker networking architecture.

Major developments included:

- Shared cooperative TCP connection establishment.
- TCP-first TLS establishment.
- Shared TLS transport machinery.
- Refactored WebSocket connection handling.
- Migration of Roku and Denon adapters onto shared transport components.
- Preservation of the cooperative dispatcher architecture.

These changes improved responsiveness and architectural consistency.

They did not conclusively eliminate the Den LG networking abnormality.

The persistence of the problem motivated investigation below the device adapter and application layers.

## 5. Chapter 19 — TLS and TCP Investigation

### 5.1 Alternative TLS Experiment

TinyTLS was investigated as a possible alternative to CircuitPython's native TLS implementation.

The objective was to determine whether replacing the TLS implementation could avoid the observed networking abnormality.

The investigation subsequently shifted toward TCP behavior because abnormal socket timing could also be observed without TLS.

TinyTLS remains an experimental avenue rather than an adopted production dependency.

### 5.2 E9 Standalone TCP Experiments

The E9 experiments investigated TCP behavior independently of:

- The Clonker dispatcher.
- Device adapters.
- LG televisions.
- WebSocket framing.
- TLS.
- Production Custom Actions.

A standalone Pico client communicated with a receiver running on a Lenovo computer.

These experiments reproduced abnormal native socket operation delays under sustained TCP activity.

This became informally known as the **Baby Gremlin**.

The Baby Gremlin is important because it demonstrates that abnormal socket timing can occur without the production LG or TLS implementation.

However, it has not been established that the Baby Gremlin and the full production Gremlin have the same underlying cause.

### 5.3 TCP Observation and Throttling

Shared TCP observation and throttling machinery was introduced into the production firmware.

Relevant components include:

- `clonker/net/tcp_proxy.py`
- `TCPSendThrottle`

A fixed 5 ms send throttle produced substantial improvements in some production tests.

The throttle was applied selectively rather than universally.

Production consumers included LG secure WebSocket communication and configuration HTTP server communication.

Denon persistent TCP volume control and Roku persistent HTTP volume control were not intentionally subjected to this throttle.

An adaptive throttle concept was also discussed but was not adopted as the default production behavior.

### 5.4 Throttling Conclusions

Throttling improved reliability but did not conclusively eliminate the production failure.

It should be regarded as a mitigation, not a demonstrated correction of the underlying defect.

## 6. Chapter 20 — Standalone Investigation

Chapter 20 established a dedicated effort to reproduce and understand the networking abnormality independently of production firmware.

The primary objective is reproducibility.

Portability testing and alternative runtime comparisons should follow once a sufficiently well-characterized reproducer exists.

### 6.1 Experimental Environment

| Component | Configuration |
|---|---|
| Client | Raspberry Pi Pico 2 W |
| Client runtime | CircuitPython 10.3.1 |
| Receiver | Lenovo Windows computer |
| Receiver implementation | Desktop Python |
| Network | Local private network |
| TCP port | 9876 |

The standalone environment does not require a television, AVR, Roku, TLS implementation or Clonker production firmware.

The production heap configuration and standalone test configuration must be distinguished when comparing results.

### 6.2 Experimental Source Files

The evolving E10 test implementation is maintained in:

- `firmware/tests/e10a_tcp_pressure.py`
- `firmware/tests/host/e10a_tcp_receiver.py`

The filenames have remained stable while the experimental behavior has evolved.

Git history therefore forms an important part of the experimental record.

Each significant experiment should ultimately be associated with the corresponding source revision.

## 7. E10 Experimental History

### 7.1 E10.1 — Multiple TCP Connections

The initial experiment investigated sustained activity across multiple simultaneous TCP connections.

An attempt to establish eight connections encountered an out-of-sockets condition after seven successful connections.

The subsequent seven-connection experiment completed successfully.

Recorded results:

- Original connection bytes: 105,749.
- Reconnection bytes: 140.
- Receiver total: 105,889.
- Existing connections recovered normally.
- Fresh connections operated normally.
- Full Gremlin not reproduced.

This experiment demonstrated that sustained activity across several simultaneous connections does not necessarily produce persistent networking failure.

The exact reason for the available socket count was not established.

### 7.2 Receiver Backpressure

Subsequent experiments examined the behavior of one connection experiencing receiver-side backpressure while other connections remained active.

The initial small-payload experiment completed without significant abnormalities.

A later experiment using larger payloads produced substantial retry activity on the affected connection.

Recorded results:

- Total bytes transferred: 20,733,840.
- Affected connection retries: 11,740.
- Partial sends: 2.
- Terminal errors: 0.
- Existing connections recovered.
- Fresh connections operated normally.

This demonstrated that extensive ordinary TCP backpressure can occur without causing persistent networking failure.

Retry counts alone are therefore insufficient evidence of the Gremlin.

### 7.3 Receiver-Initiated Abnormal Termination

The receiver subsequently terminated the affected connection abnormally.

Recorded results:

- Affected connection terminal error: errno 9.
- Affected connection retries: 11,597.
- Partial sends: 2.
- Client-accepted bytes: 19,738,768.
- Receiver-delivered bytes: 19,662,080.
- Difference: 76,688 bytes.
- Surviving connections recovered.
- Fresh connections operated normally.

The difference between client-accepted and receiver-delivered bytes is consistent with outstanding data being discarded during abnormal connection termination.

A successful send operation does not necessarily establish that the remote application received the corresponding bytes.

The full Gremlin was not reproduced.

### 7.4 E10.4 — The Accomplice Talks Back

This experiment introduced bidirectional TCP communication.

Recorded results:

- Client-accepted and receiver-delivered bytes: 13,513,760.
- Transmit retries: 8,190.
- Partial sends: 82.
- Failed connections: 0.
- Existing connections recovered.
- Fresh connections operated normally.

The experiment demonstrated successful recovery from bidirectional communication pressure.

The full Gremlin was not reproduced.

### 7.5 E10.5 — The Accomplice Won't Shut Up

This experiment examined inbound communication pressure while the Pico temporarily stopped consuming data from one connection.

Recorded results:

| Measurement | Result |
|---|---:|
| Client outbound bytes | 14,860,288 |
| Receiver inbound bytes | 14,860,288 |
| Receiver outbound bytes | 1,802,240 |
| Client inbound bytes | 1,802,240 |
| Receiver send retries | 104 |
| Longest observed native TX stall | Approximately 47.6 ms |
| Initial free Python heap | 363,344 bytes |
| Final free Python heap | 362,384 bytes |

All existing connections recovered.

All 80 recovery checks and 80 reconnection checks succeeded.

The receiver experienced a temporary transmission plateau followed by successful resumption.

No transmitted bytes remained unaccounted for at the conclusion of the experiment.

This behavior is consistent with functioning TCP flow control.

The experiment did not establish exhaustion of any particular internal networking resource.

The full Gremlin was not reproduced.

### 7.6 E10.6 — The Accomplice Has Commitment Issues

This experiment examined repeated connection termination and replacement while other connections remained active.

The experiment produced a noteworthy abnormality:

The receiver reported terminating a connection, but the Pico did not detect the expected terminal socket condition within the experiment's observation period.

This shifted the investigation toward socket termination handling and recovery.

The observation did not establish whether the underlying cause involved packet delivery, TCP state management, runtime error reporting or another component.

### 7.7 E10.7 — The Accomplice Speed Dates

E10.7 continued the connection lifecycle investigation and added more detailed diagnostics.

The experiment distinguishes between:

- Behavior of the affected connection.
- Behavior of unaffected connections.
- Ability to establish fresh connections.
- Behavior before and after closing a suspect connection.
- Native operation timing.
- Terminal error reporting.

The objective is to determine whether the abnormality remains confined to an individual socket or affects the networking subsystem more broadly.

## 8. E10.7 Results

The following results constitute the five independent E10.7 experiments recorded during Chapter 20.

| Run | Receiver-side termination events | Receiver bytes | Outcome |
|---|---:|---:|---|
| 1 | 60 | 18,431,232 | Interrupted |
| 2 | 34 | 10,905,088 | Interrupted |
| 3 | 65 | 20,010,240 | Interrupted |
| 4 | 100 | 30,780,672 | Completed |
| 5 | 100 | 30,637,312 | Completed |
| **Total** | **359** | **110,764,544** | **2 of 5 completed** |

Seven receiver log uploads correspond to five independent experiments.

| Run | Receiver log filename(s) |
|---|---|
| 1 | `e10.7_receiver.log` |
| 2 | `e10.7_receiver(1).log` |
| 3 | `e10.7_receiver(2).log` |
| 4 | `e10.7_receiver(3).log`, `e10.7_receiver(4).log` |
| 5 | `e10.7_receiver(5).log`, `e10.7_receiver(6).log` |

The duplicate uploads resulted from difficulties transferring the original logs through ChatGPT. Duplicate copies must not be counted as independent experiments.

The original client and receiver records should be retained for independent verification before inclusion in a formal external defect report.

### 8.1 First Interrupted Run

The receiver reported terminating connection 63.

No subsequent normal replacement connection was observed.

The unaffected connections eventually stopped transferring data and were subsequently closed.

The available receiver evidence does not independently establish why the client stopped progressing or whether every intended client diagnostic was executed.

### 8.2 Second Interrupted Run

The receiver reported terminating connection 37.

The three unaffected connections continued transferring data.

Two fresh diagnostic connections were subsequently established.

Each delivered 768 bytes to the receiver before closing.

This is significant because it demonstrates that fresh TCP connections remained functional during at least one occurrence of the abnormality.

The evidence is more consistent with an individual connection abnormality than a complete networking subsystem failure during this particular run.

### 8.3 Third Interrupted Run

A similar interruption was reported around connection 68, corresponding to lifecycle event 65.

The original client and receiver records should be retained and reconciled to establish the exact diagnostic outcome.

### 8.4 Completed Runs

Runs 4 and 5 both completed the intended 100 receiver-side termination events.

Subsequent connections were accepted normally.

The fifth experiment reported:

| Measurement | Result |
|---|---:|
| Completed lifecycle cycles | 100 |
| Client-accepted bytes | 35,259,136 |
| Receiver-delivered bytes | 30,637,312 |
| Initial free Python heap | 353,680 bytes |
| Final free Python heap | 319,648 bytes |
| Net reduction in free Python heap | 34,032 bytes |
| Missed termination candidate | False |
| Full Gremlin candidate | False |

The difference between client-accepted and receiver-delivered bytes does not independently establish a defect, particularly when connections are deliberately terminated abnormally.

Likewise, the reduction in available Python heap does not independently establish a memory leak.

These completed experiments demonstrate that the workload does not invariably cause an interruption.

### 8.5 Interpretation

Across five independent experiments:

- Three experiments were interrupted.
- Two experiments completed the intended workload.
- A total of 359 receiver-side abnormal termination events were recorded.
- No confirmed instance of the full production Gremlin was established.

The available results indicate an intermittent connection lifecycle abnormality.

The observed interruption rate of three out of five experiments is descriptive of this small experimental sample, not an established probability of failure.

The results do not establish:

- A fixed resource exhaustion threshold.
- A deterministic failure count.
- A global networking subsystem failure.
- A confirmed CircuitPython implementation defect.
- A memory leak.
- Equivalence with the production 10 ms Gremlin.

The interrupted experiments remain valuable even if the abnormality ultimately proves unrelated to the production LG problem.

E10.7 has been preserved as an experimental baseline. Additional unchanged repetitions have been suspended in favor of potentially more informative future diagnostic work.

## 9. Current Findings

### 9.1 Observed

- Abnormal native socket timing can occur without TLS.
- Abnormal native socket timing can occur without the Clonker application.
- Ordinary TCP backpressure can produce substantial retry activity without persistent failure.
- Partial sends are not inherently evidence of a defect.
- Receiver-initiated abnormal termination has sometimes been followed by an unexpected client-side outcome.
- Unaffected connections can remain functional during an individual connection abnormality.
- Fresh connections can remain functional during an individual connection abnormality.
- The production send throttle improves some observed behavior but does not guarantee elimination of the Gremlin.

### 9.2 Not Established

- Whether the production Gremlin and Baby Gremlin share a cause.
- Whether the E10.7 abnormality shares a cause with either Gremlin.
- Whether the receiver's TCP reset reached the Pico during each interrupted experiment.
- Whether CircuitPython incorrectly reported or retained a socket state.
- Whether internal lwIP resources were exhausted.
- Whether a memory leak exists.
- Whether the CYW43 networking implementation contributed.
- Whether the Den LG television contributed.
- Whether CircuitPython 11 changes the observed behavior.

## 10. Candidate Areas of Investigation

The following are hypotheses, not conclusions:

- CircuitPython socket error reporting.
- Nonblocking socket state transitions.
- TCP connection termination handling.
- Networking resource allocation and reclamation.
- lwIP integration.
- CYW43 driver behavior.
- Wireless packet delivery.
- Production device behavior.
- Interactions between these components.

Python heap measurements alone cannot establish the availability of native networking resources.

Likewise, a receiver reporting an abortive close does not independently establish that the corresponding TCP reset was received and processed by the client.

## 11. Diagnostic Direction

The next investigation phase should emphasize observation and characterization rather than introducing additional experimental variables.

Useful diagnostic evidence includes:

- Original client console output.
- Original receiver logs.
- TCP packet captures from the local test environment.
- Socket error codes.
- Native operation timing.
- Connection identifiers.
- Existing connection health.
- Fresh connection health.
- Runtime and hardware versions.
- Exact source revisions.

Packet captures may help establish whether receiver-side termination corresponds to an observable TCP reset at the receiver's network interface.

A receiver-side packet capture alone cannot establish that the Pico received and correctly processed the reset.

Wireshark has been identified as a potentially valuable independent diagnostic tool. This experiment has been deferred rather than abandoned.

Preliminary review of the CircuitPython native socket implementation has subsequently been performed. Findings and outstanding questions are documented in Section 18.

Client and receiver records should be correlated before assigning responsibility to any particular software layer.

The current E10.7 implementation is frozen as an experimental baseline. Further unchanged repetitions are not presently planned.

## 12. Future Platform Comparisons

Once the abnormality is sufficiently characterized, comparative testing may include:

- CircuitPython 11.
- A second Pico 2 W.
- Raspberry Pi Pico W.
- MicroPython on equivalent hardware.
- An alternative supported microcontroller platform.
- Linux-based Python networking.

These comparisons should use equivalent behavioral measurements wherever practical.

They should not precede establishment of a meaningful experimental baseline.

The purpose is to distinguish runtime-specific, hardware-specific and environmental behavior.

## 13. Production Platform Considerations

The Clonker remains a CircuitPython-based product.

Migration to another platform is a contingency, not an adopted development objective.

A possible future alternative is Raspberry Pi Zero 2 W running Raspberry Pi OS Lite.

Much of the existing Clonker architecture should remain applicable to such a platform, including:

- Fundamental Actions.
- Custom Actions.
- Configuration model.
- Device adapters.
- Dispatcher.
- Dumb Queue.
- Flight Recorder.
- Failure Fingerprinter.
- Hardware abstraction.
- Device-specific pacing behavior.

Platform-specific networking machinery could potentially be simplified using mature operating system facilities.

However, migration would introduce its own engineering costs, including power consumption, startup behavior, operating system maintenance and hardware integration.

The preferred outcome remains a reliable implementation on the existing microcontroller platform.

## 14. Potential CircuitPython Defect Report

If the investigation establishes a reproducible platform defect, a report should be prepared for the CircuitPython maintainers.

The report should contain:

- A concise description of expected and observed behavior.
- Exact hardware and runtime versions.
- A minimal standalone reproducer.
- Clear instructions for running the experiment locally.
- Representative diagnostic output.
- Relevant packet evidence, if available.
- Reproducibility information.
- Known limitations and environmental dependencies.

The report should avoid attributing the defect to a particular internal component without supporting evidence.

The Clonker production application should not be required to reproduce the reported behavior.

AI-assisted development and analysis do not diminish the importance of human review, accurate experimental evidence and responsible technical reporting.

## 15. Preservation of Experimental Evidence

GitHub is the authoritative project record.

ChatGPT conversations are useful working sessions but must not be the sole repository of engineering knowledge.

Preserve:

- Significant experimental source revisions.
- Representative successful and unsuccessful test results.
- Original diagnostic logs.
- Important architectural decisions.
- Confirmed findings.
- Rejected hypotheses where relevant.
- Outstanding questions.

A suggested location for retained experimental evidence is:

`firmware/tests/results/`

This directory is a proposed organizational convention, not an assertion that it already exists.

Large repetitive logs may be retained separately if appropriate, provided their relationship to the corresponding experiment remains documented.

Update this investigation document periodically, including before changing experimental direction or concluding a development chapter.

## 16. Chapter 20 — Production Connection Lifecycle Investigation

Following the standalone E10 experiments, attention returned to the production firmware.

The objective was to investigate whether connection establishment, voluntary retirement, failure recovery or native socket behavior contributed to the production Gremlin.

The investigation did not assume that all devices should use identical connection lifecycle policies.

### 16.1 Architectural Direction

Shared transport mechanisms, device-specific lifecycle policies.

Shared networking modules provide reusable mechanisms for:

- Cooperative TCP establishment.
- TLS and WebSocket operation.
- Socket ownership and resource retirement.
- Optional transmission throttling.
- Optional blocking transmission.
- Transport diagnostics.

Device adapters retain responsibility for determining when these mechanisms should be used.

A healthy persistent connection should not be retired merely to impose architectural uniformity.

Be aggressive about preserving healthy connections. Be meticulous about retiring unhealthy ones.

Consistency of architecture does not require uniformity of behavior.

### 16.2 Dispatcher and Resource Ownership Review

Review of the dispatcher, adapter coordinator, TCP, TLS, WebSocket and LG adapter implementations did not identify an ordinary Custom Action delay as a direct cause of connection retirement.

Custom Action delays remain cooperative scheduling delays.

However, an adapter may encounter an independent transport failure during a delay between Custom Action steps.

Such a failure may cause resource retirement before the next step becomes eligible for execution.

This distinction is important:

- A Custom Action delay does not itself request connection retirement.
- An independent transport failure can occur during that delay.
- A subsequent Custom Action step may therefore require connection reestablishment.

The existing Dumb Queue architecture remains unchanged.

## 17. L1 — Leave It Alone

### 17.1 Objective

Determine whether voluntary WSS idle retirement contributes to the production Gremlin.

### 17.2 Implementation

Added an LG adapter policy switch:

    WSS_IDLE_RETIREMENT = False

Healthy WSS connections are retained across idle periods.

Plain WS idle retirement remains unchanged.

Failure-driven retirement, endpoint changes, authentication changes and explicit adapter shutdown remain supported.

No changes were made to the dispatcher or shared transport ownership model.

### 17.3 Results

Representative Flight Recorder captures:

| Capture | Failure location | Native TCP send duration |
|---|---|---:|
| FR78 | Pointer WebSocket establishment | 10003.908 ms |
| FR79 | Established pointer connection | 10004.060 ms |
| FR80 | Established pointer connection | 10003.940 ms |

The characteristic failure remained reproducible without voluntary WSS idle retirement.

FR79 and FR80 demonstrated that the failure could occur on an established and previously successful pointer connection.

Connection establishment is therefore not a necessary condition for the production Gremlin.

Voluntary idle retirement is also not a necessary condition.

The observed failure-driven connection retirement occurred after the native transmission abnormality.

### 17.4 Disposition

L1 remains enabled as a connection retention policy.

It reduces unnecessary connection lifecycle activity but is not a demonstrated Gremlin correction.

## 18. CircuitPython Native Socket Investigation

### 18.1 Source Reviewed

CircuitPython 10.3.1:

[RP2 native socket implementation](https://github.com/adafruit/circuitpython/blob/10.3.1/ports/raspberrypi/common-hal/socketpool/Socket.c)

[Shared SSL socket implementation](https://github.com/adafruit/circuitpython/blob/10.3.1/shared-module/ssl/SSLSocket.c)

[RP2 lwIP configuration](https://github.com/adafruit/circuitpython/blob/10.3.1/ports/raspberrypi/lwip_inc/lwipopts.h)

The native socket review identified a particularly relevant retry path within `lwip_tcp_send()`.

### 18.2 Native Send Retry Behavior

When lwIP `tcp_write()` returns `ERR_MEM`, the native implementation can retry the operation up to 200 times.

The retry path includes a 50 ms delay.

The implementation explicitly acknowledges that this path can block even when the socket is configured for nonblocking operation.

The nominal retry duration is therefore:

    200 x 50 ms = 10000 ms

This is remarkably consistent with the approximately 10004 ms native transmission durations recorded in FR78, FR79 and FR80.

The correspondence is strong circumstantial evidence.

It is not direct instrumentation proving that the recorded failures entered this particular native retry path.

### 18.3 Conditional False-Success Defect

Source review identified a separate correctness concern within the same retry loop.

The result of `tcp_write()` can be overwritten by the result of `tcp_output()`.

Under a specific sequence of repeated unsuccessful writes and successful output operations, exhaustion of the retry loop may leave the final error variable indicating success.

Subsequent processing may then return the requested write length even though the requested data was never successfully queued by `tcp_write()`.

This is a conditional source-level finding.

It has not yet been verified through an isolated native test harness or an instrumented CircuitPython runtime.

The production Flight Recorder has repeatedly observed native sends that:

- Remained inside the native operation for approximately ten seconds.
- Returned the complete requested byte count.
- Reported no native transmission error.
- Exceeded the Clonker transport deadline.

These observations are consistent with the suspected false-success path.

They do not establish that the requested data was actually lost or that the identified native path caused the production failure.

### 18.4 Two Separate Questions

The investigation must distinguish:

1. Why the native TCP implementation may encounter persistent `ERR_MEM` conditions.
2. Whether the native retry implementation correctly reports an unsuccessful transmission.

Correction of the second issue would not necessarily eliminate the first.

Potential native resource constraints include:

- TCP send queue capacity.
- TCP segment availability.
- Native buffer allocation.
- lwIP allocator behavior.
- Network driver resource availability.

Available Python heap memory does not establish the availability of these resources.

The complete native allocator path has not yet been characterized.

### 18.5 SSL Relationship

CircuitPython SSL transmission ultimately delegates encrypted data transmission to the underlying socket.

A positive native socket transmission result can therefore influence the result reported by the SSL layer.

The SSL implementation does not constitute an independent TCP transport.

This helps explain why replacing or modifying Python-level TLS handling may not eliminate an abnormality originating in the underlying native socket implementation.

The exact runtime failure path remains unconfirmed.

## 19. L2 — The Monster Takes Its Time

### 19.1 Objective

Determine whether deliberate use of blocking socket writes changes the reliability of production WSS transmission.

Nonblocking operation remains the architectural default.

Blocking operation is a deliberate, configurable exception.

### 19.2 Implementation

Added an optional shared TCP transmission helper:

    send_with_timeout(sock, buffer, timeout)

The helper temporarily applies a positive socket timeout for transmission and restores nonblocking operation afterward.

A zero timeout preserves the existing nonblocking transmission behavior.

The capability is propagated through:

- `clonker/net/tcp.py`
- `clonker/net/tls.py`
- `clonker/net/websocket.py`
- `clonker/devices/lg_webos.py`

The LG adapter selects:

    WSS_WRITE_TIMEOUT = 1.0

The timeout is expressed in seconds.

Cooperative TCP establishment, nonblocking receive processing, transmission throttling and existing diagnostics remain in place.

A configured socket timeout is not a guaranteed upper bound on native operation duration.

### 19.3 Initial Results — FR81

The initial L2 regression test was highly successful.

Approximately eleven minutes of operation included:

- Fifteen successful LG Picture Cycle Custom Actions.
- Fifteen successful SSAP commands and acknowledgments.
- Ninety successful pointer commands.
- One control connection establishment.
- One pointer connection establishment.
- No LG connection retirements.
- No LG transport failures.
- No LG Gremlin fingerprints.
- Successful Picture Cycle execution following an extended idle period.

The maximum observed native WSS TCP send duration was approximately 0.885 ms.

This contrasts sharply with the approximately 10004 ms native send durations in FR78 through FR80.

However, the test also recorded two Roku TCP connection timeouts.

L2 did not establish that all native networking abnormalities had been eliminated.

### 19.4 Subsequent Results — FR82

A subsequent approximately 28-minute test recorded:

- Five successful SSAP commands and acknowledgments.
- Thirty successful pointer commands.
- One characteristic WSS Gremlin failure.
- One generic HTTP response timeout.
- One persistent HTTP response timeout.

The WSS failure occurred during runtime transmission on the established pointer connection.

The native TCP send requested 35 bytes and returned 35 bytes after approximately 10003.940 ms.

The Clonker transport deadline was exceeded.

The blocking write option was enabled.

The transmission throttle was enabled.

The LG diagnostics recorded twenty received WebSocket PING frames and nineteen successfully transmitted PONG frames.

No failed Custom Action command was identified.

The evidence strongly suggests that the failure occurred while responding to a background WebSocket PING.

The exact failed WebSocket opcode was not independently recorded.

### 19.5 Significance

FR82 establishes that the production Gremlin can occur:

- On an established connection.
- Without voluntary idle retirement.
- With blocking writes enabled.
- With transmission throttling enabled.

The evidence also strongly suggests that a user-initiated Custom Action is not required.

Background WebSocket protocol transmission and ordinary Custom Action transmission converge on the same underlying TLS and TCP transmission mechanisms.

The initial L2 improvement remains encouraging, but L2 is not a demonstrated correction.

### 19.6 Disposition

Retain the current WSS policies:

    WSS_IDLE_RETIREMENT = False
    WSS_WRITE_TIMEOUT = 1.0
    WSS_SEND_THROTTLE = True
    WSS_SEND_INTERVAL_NS = 50_000_000

Continue normal production observation.

Do not interpret the blocking write option as a guaranteed native timeout or a confirmed Gremlin cure.

## 20. D1 — The Denon Gets Promoted

### 20.1 Objective

Reduce unnecessary HTTP connection lifecycle activity by expanding use of the proven persistent Denon TCP transport.

Preserve configuration flexibility and existing HTTP command representations.

### 20.2 Implementation

The Denon adapter recognizes eight existing HTTP command paths and translates them to native TCP commands.

| Command | Function |
|---|---|
| MVUP | Volume up |
| MVDOWN | Volume down |
| MUON | Mute on |
| MUOFF | Mute off |
| MSQUICK1 | Quick Select 1 |
| MSQUICK2 | Quick Select 2 |
| MSQUICK3 | Quick Select 3 |
| MSMOVIE | Movie sound mode / Audio Cycle |

The native commands are transmitted over TCP port 23.

The configuration schema and existing recipes remain unchanged.

Unrecognized HTTP commands continue through generic HTTP.

The permanent adapter switch is:

    DENON_EXTENDED_TCP = True

Disabling this switch restores the volume-only TCP eligibility policy.

Adaptive pacing remains exclusive to volume commands.

Other recognized commands use the standard 50 ms cooperative pacing interval and reset the volume gesture history.

The existing persistent connection ownership model remains unchanged.

One active Denon receiver connection is maintained at a time.

### 20.3 Regression Results — FR83

The complete functional regression checklist passed, including:

- Den volume operation and reversals.
- Den mute toggles.
- Den Audio Cycle.
- Den Movie, Music and Vinyl Custom Actions.
- Mixed Denon command operation.
- Sunroom Denon Custom Actions.
- Sunroom Roku volume and mute.
- Return to Den and continued Denon operation.

Representative diagnostic results:

| Metric | Result |
|---|---:|
| Successful Denon TCP commands | 80 |
| New Denon connections | 3 |
| Denon connection reuses | 77 |
| Denon connection retirements | 2 |
| Denon connection failures | 0 |
| Denon transmission failures | 0 |
| Denon receive failures | 0 |
| Denon close errors | 0 |
| Average native Denon send | 0.498 ms |
| Maximum native Denon send | 0.641 ms |
| Adaptive volume pacing samples | 30 |
| Incoming Denon status bytes | 5256 |
| Successful Roku persistent HTTP requests | 13 |
| Roku failures | 0 |
| Physical dispatch attempts | 100 |
| Physical dispatch failures | 0 |
| Native failure fingerprints | 0 |
| Final Dumb Queue depth | 0 |

The three connection establishments and two receiver-change retirements are consistent with the intended Den, Sunroom and Den test sequence.

The retained log independently confirms successful native `MUON` and `MUOFF` transmission.

Earlier individual Custom Action records were overwritten by the bounded Flight Recorder.

Their functional success was established by direct hardware observation.

### 20.4 Disposition

D1 passed its functional regression test and remains enabled.

The change improves utilization of the existing persistent Denon transport without changing the configuration model.

FR83 contained no LG network activity.

Consequently, D1 has not been demonstrated to improve LG WSS reliability.

Its value does not depend on such an improvement.

## 21. Other Native Networking Observations

### 21.1 Roku Connection Timeouts

FR81 recorded two persistent HTTP connection establishment failures.

Both reported native `OSError(116)` / `ETIMEDOUT` after approximately 509 ms.

The Clonker connection deadline had not expired.

These failures differ from the characteristic ten-second WSS transmission abnormality.

A shared underlying native cause remains possible but unestablished.

### 21.2 HTTP Response Timeouts

FR82 recorded a generic HTTP response timeout involving Denon and a persistent HTTP response timeout involving Roku.

Both were reported before expiration of their respective Clonker deadlines.

The Failure Fingerprinter is shared infrastructure and is not restricted to LG transport failures.

These observations must not automatically be classified as occurrences of the full production Gremlin.

## 22. Deferred Investigations

### 22.1 E11.1 — The False Confession

A proposed isolated native test harness would evaluate the suspected TCP retry-loop false-success condition.

This experiment has not been implemented or executed.

It remains deferred.

### 22.2 E11.2 — Follow the Money

Further native source investigation would characterize lwIP resource allocation, send queue limits and resource reclamation.

Preliminary source review has been performed.

The complete allocator path and the runtime cause of persistent resource pressure remain unresolved.

Further investigation is deferred.

### 22.3 Alternative TLS Implementation

TinyTLS investigation is shelved for now.

Existing experimental source and findings should be preserved.

No alternative TLS implementation has been adopted for production.

### 22.4 Resource Retention Leases

A proposed generic mechanism would allow the dispatcher to communicate bounded resource retention intent during a multi-step operation.

The adapter would retain authority over actual connection lifecycle decisions.

Such a lease would inhibit voluntary retirement but would not prevent legitimate failure recovery.

The concept remains deferred.

No separate resource manager or additional dispatcher state machine has been introduced.

### 22.5 Roku Connection Retention

The current Roku persistent HTTP connection reuse window is one second.

A future isolated experiment may evaluate a longer reuse window, potentially thirty seconds.

The objective would be to reduce unnecessary connection establishment and retirement.

Roku server compatibility and stale connection behavior would require regression testing.

No Roku retention policy change has been implemented as part of L1, L2 or D1.

### 22.6 Standalone and Platform Investigations

The following remain available for future investigation:

- Frozen E10.7 experimental baseline.
- Independent packet capture.
- CircuitPython native instrumentation.
- CircuitPython 11 comparison.
- Equivalent hardware and alternative runtime comparisons.

Linux-based migration remains a contingency.

## 23. Current Status

As of December 8, 2026:

- Chapter 20 remains open.
- E10.7 remains frozen as the standalone experimental baseline.
- The full production Gremlin has not been conclusively reproduced in isolation.
- Native source review has identified a plausible explanation for the characteristic ten-second duration.
- A conditional native false-success defect has been identified through source inspection.
- Neither finding has been conclusively correlated with the production runtime failure through native instrumentation.
- The underlying resource-pressure trigger remains unknown.
- L1 remains enabled as a WSS connection retention policy.
- L2 remains enabled as an optional blocking WSS write policy.
- Neither L1 nor L2 has eliminated the production Gremlin.
- D1 passed its functional regression test and remains enabled.
- Existing HTTP configuration compatibility remains intact.
- TinyTLS investigation is shelved.
- Further native investigation and packet capture remain deferred.
- No production platform migration has been authorized.
- No external CircuitPython defect report has been submitted.

The primary investigative objective remains accurate characterization and reliable reproduction of the production Gremlin.

Production improvements may be retained independently of whether they contribute to that objective.

## 24. Investigation Principles

- Reproducibility first. Portability second.
- Observe before modifying.
- Distinguish mitigation from correction.
- Distinguish correlation from causation.
- Distinguish source-level findings from confirmed runtime behavior.
- Preserve successful experiments as well as unsuccessful ones.
- Do not mistake normal TCP backpressure for a defect.
- Do not confuse Python heap availability with native networking resource availability.
- Keep standalone experiments independent of production application complexity.
- Shared transport mechanisms, device-specific lifecycle policies.
- Be aggressive about preserving healthy connections.
- Be meticulous about retiring unhealthy ones.
- Nonblocking by default. Blocking by deliberate exception.
- The dispatcher communicates intent. The adapter retains authority.
- Consistency of architecture does not require uniformity of behavior.
- Keep the product simple. Contain the complexity rather than allowing it to spread.
- Preserve engineering knowledge outside conversational tools.

The objective is not to prove that CircuitPython is defective.

The objective is to understand what is actually happening.

---

## 25. Final Chapter 20 Findings

### 25.1 Continued production failures

Subsequent production testing confirmed that
the characteristic ten-second native TCP send
stall remains possible with both L1 and L2 enabled.

The failure has occurred during:

- Established WSS pointer command transmission.
- WSS connection establishment.
- Background WSS protocol servicing.
- Custom Action execution.
- Operation without competing Roku or Denon traffic.

The LG firmware update to 43.22.38 did not
eliminate the observed failure.

Neither voluntary idle retirement nor exclusively
nonblocking socket operation is a necessary
condition for the observed failure.

The underlying trigger remains unresolved.

### 25.2 R1 — Identical TCP Module Replacement

An experimental replacement of tcp.py with
identical source bytes was followed by successful
Picture Cycle operation.

The deployment used the USB filesystem workflow.

No intentional transport logic change was made.

This observation does not establish that the
Python module itself was responsible for recovery.

Potential contributing factors include:

- USB attachment and removal.
- Automatic application reload.
- Runtime and native resource cleanup.
- Changes in timing or power conditions.
- Ordinary intermittent recovery.

A persistent Python module caching defect has
not been established.

### 25.3 R2 — Deployment Placebo Experiment

A controlled comparison of USB attachment,
unrelated filesystem writes, unrelated module
replacement and identical TCP module replacement
was proposed.

This experiment remains deferred.

### 25.4 R3 — Supervisor Reload

The manual recovery handshake was modified to
optionally use supervisor.reload() instead of
microcontroller.reset().

The supervisor reload option remains enabled.

Boot History confirmed SUPERVISOR_RELOAD as
the application run reason while retaining the
previous processor reset reason and continuing
processor uptime.

Successful Picture Cycle operation was observed
following supervisor reload recovery.

Supervisor reload also appeared subjectively
faster than a complete processor reset.

Neither superior recovery reliability nor
elimination of the Gremlin has been established.

CircuitPython source inspection identified
distinct orderly VM cleanup and processor
reset paths.

The RP2 Wi-Fi cleanup implementation also
contains an explicit comment concerning the
decision not to reset the CYW43 wireless chip.

These findings justify further investigation
of native networking lifecycle behavior if
required.

### 25.5 Boot History Enhancements

Persistent Boot History entries now include:

- Processor reset reason.
- Application run reason.
- Safe mode reason.
- USB connection state.
- Serial connection state.
- Automatic reload state.
- Processor monotonic uptime.
- Free Python heap.
- Allocated Python heap.

These observations help distinguish processor
resets from application reloads.

An HTTP retrieval endpoint for Boot History
was considered but remains deferred.

## 26. CircuitPython 11 Transition

Chapter 20 concludes with a change in
investigative priority.

CircuitPython 11.0.0 became the immediate
platform qualification target.

Preliminary source inspection identified
potentially relevant changes involving:

- CYW43 driver repository and branch selection.
- TLS failure-path socket cleanup.
- Runtime resource teardown.

The characteristic native TCP retry loop
remains present in the inspected CP 11 source.

Exact networking dependency revisions and
their applicability to the production Gremlin
require further verification.

The new platform must not be presumed to
correct the unresolved defect.

### 26.1 Qualification strategy

Change the operating environment before
changing the application.

Preserve the existing Clonker implementation,
configuration, libraries, diagnostics and
networking policies wherever compatible.

Establish a reversible CP 10.3.1 baseline
before installing CP 11.

Perform functional regression testing before
extended networking reliability qualification.

### 26.2 Deferred investigations

The following remain available if required
after CP 11 qualification:

- E11.1 native TCP false-success validation.
- E11.2 native resource allocation analysis.
- R2 deployment placebo experiment.
- C1 CONFIG server blocking-write experiment.
- Resource Retention Lease.
- Additional transport lifecycle optimization.
- Packet capture and native instrumentation.
- Alternative hardware and runtime comparisons.

Linux-based migration remains a contingency,
not the immediate development direction.

## 27. Chapter 20 Closeout

Chapter 20 closes with the production Gremlin
unresolved but substantially better characterized.

The standalone experimental baseline,
native source findings, production diagnostics
and successful transport improvements are
preserved.

The investigation is suspended, not abandoned.

CircuitPython 11 qualification takes precedence
over further CP 10-specific experimentation.

**Change one platform. Preserve one application.**

---

*Chapter 20 closed — December 9, 2026.*

*Investigation suspended pending Chapter 21
platform qualification.*

---

## 28. Chapter 21 — CircuitPython 11 Findings

December 9, 2026.

CircuitPython 11.0.0 qualification has
established functional compatibility
with the existing Clonker architecture.

The characteristic production Gremlin
remains reproducible.

### 28.1 Networking dependency revisions

The following dependency revisions were
identified during the platform audit.

#### CYW43 driver

CP 10.3.1:

    dd7568229f3bf7a37737b9e1ef250c26efe75b23

CP 11.0.0:

    a117ced15c1cc56280e3a6592740494c28769179

The submodule repository changed from
georgerobotics/cyw43-driver to
adafruit/cyw43-driver.

Relevant changes include station teardown,
TCP/IP deinitialization, low-level buffer
handling and initialization failure cleanup.

A change to the actual radio firmware
binary has not been established.

#### Raspberry Pi Pico SDK

CP 10.3.1:

    a1438dff1d38bd9c65dbd693f0e5db4b9ae91779

CP 11.0.0:

    079c6f39023649b154152db30f1d781e884879bc

#### lwIP

Both runtime versions:

    bd522fde9409398297b4e3244c92576b86ef16ec

#### mbedTLS

Both runtime versions:

    ece41aa84d7879d7e55c59e955a5884b541f7f3b

The platform upgrade therefore does not
constitute an independent replacement
of the underlying TCP/IP or TLS libraries.

### 28.2 Flight Recorder evidence

The following captures establish the
continued presence of the characteristic
native TCP transmission stall.

| FR | Transport | Failure stage | Native send duration |
| --- | --- | --- | ---: |
| 88 | LG WSS | Established control transmission | 9997.744 ms |
| 90 | LG WSS | Pointer upgrade transmission | 9997.744 ms |
| 92 | LG WSS | Control upgrade transmission | 9997.744 ms |
| 92 | CONFIG | GET response transmission | 9997.6 ms |
| 93 | CONFIG | GET response transmission | 9997.7 ms |
| 94 | CONFIG | POST response transmission | 9997.7 ms |
| 95 | CONFIG | GET response transmission | 9998.9 ms |

The native send operations reported positive
byte counts despite subsequent transaction
failure.

The reported byte counts do not establish
successful delivery to the remote endpoint.

FR 92 captured both WSS and ordinary HTTP
transmission failures within the same
application session.

FR 93 reproduced the failure during
CONFIG-only operation following an
application reload.

FR 94 reproduced the failure during
CONFIG-only operation following a
physical power cycle.

No LG, Roku or Denon communication was
required for the FR 94 reproduction.

TLS, WebSocket activity, established
persistent device connections and prior
application reloads are therefore not
necessary prerequisites for reproduction.

### 28.3 Native TCP retry mechanism

Source reference:

https://github.com/adafruit/circuitpython/blob/11.0.0/ports/raspberrypi/common-hal/socketpool/Socket.c

The native lwip_tcp_send() implementation
contains a retry loop permitting up to
200 iterations.

When tcp_write() returns ERR_MEM,
the implementation may reduce the
requested write size or invoke tcp_output()
and delay for 50 milliseconds before
retrying.

The retry loop exists independently of
the earlier socket send-buffer availability
and timeout checks.

Consequently, a nonblocking socket can
still encounter an extended native
transmission stall.

The characteristic duration of approximately
ten seconds is consistent with exhaustion
of this retry loop.

The corresponding mechanism remains
present in both CP 10.3.1 and CP 11.0.0.

Native instrumentation has not yet confirmed
that this exact execution path is responsible
for the observed production failures.

### 28.4 Potential native false-success path

The retry loop reuses the same error
variable for tcp_write() and tcp_output().

If the final tcp_write() attempt returns
ERR_MEM but the subsequent tcp_output()
returns ERR_OK, exhaustion of the retry
loop may leave the error variable
indicating success.

A subsequent successful tcp_output_nagle()
operation may then permit the function
to return a positive write length.

This creates a plausible source-level
explanation for the observed positive
native send results following approximately
ten-second transmission stalls.

Successful queuing or delivery of the
reported bytes has not been independently
verified.

E11.1 native TCP false-success validation
therefore remains relevant.

### 28.5 Trigger versus failure mechanism

The characteristic native retry duration
identifies a plausible software failure
mechanism.

It does not independently identify the
condition responsible for triggering it.

Potential initiating conditions include:

- Native TCP resource exhaustion.
- TCP segment or packet buffer retention.
- Driver or radio firmware state corruption.
- Individual hardware degradation.
- Marginal electrical power delivery.
- External network conditions.

A hardware or electrical failure could
produce a persistent native resource
shortage that subsequently exercises
the observed software retry mechanism.

The initiating condition and the native
failure-handling behavior must therefore
be investigated separately.

Ordinary Python heap exhaustion has not
been established as the primary trigger.

Native resource availability cannot be
inferred directly from Python heap
availability.

## 29. Graduated Recovery Investigation

Five recovery levels were defined.

| Level | Recovery mechanism |
| --- | --- |
| 1 | Retire the affected connection |
| 2 | Reinitialize the affected transport |
| 3 | Reinitialize the Wi-Fi interface |
| 4 | Reload the application supervisor |
| 5 | Perform a physical power cycle |

The objective is to identify the least
disruptive effective recovery mechanism.

Recovery must remain bounded and must
not introduce uncontrolled command replay.

A positive native send result does not
establish whether the corresponding
device operation was executed.

### 29.1 Existing implementation audit

The existing LG transport implements
connection retirement and substantial
transport lifecycle cleanup.

The existing CONFIG server implements
client connection retirement.

Stopping and restarting CONFIG recreates
the application listener and SocketPool.

These application-level cleanup operations
do not guarantee immediate reclamation
of all native networking resources.

The CircuitPython native socket close
implementation permits deferred TCP
connection cleanup.

### 29.2 C2 — CONFIG transport recovery

FR 95 records the controlled Level 1
and Level 2 CONFIG recovery experiment.

Sequence:

- 116.8s: Successful configuration save.
- 138.7s: GET response transmission failure.
- 234.6s: CONFIG server stopped.
- 253.1s: CONFIG listener recreated.
- 315.9s: Manual reboot handshake accepted.

The original client connection was retired.

Approximately 95.9 seconds elapsed between
the recorded failure and CONFIG shutdown.

CONFIG remained disabled for approximately
18.5 seconds.

The replacement listener successfully
established itself on port 9090.

The browser remained unable to load
the configuration page.

No subsequent HTTP transactions were
recorded after listener recreation.

The experiment did not establish whether
subsequent connection attempts reached
the replacement listener.

Both Level 1 and Level 2 recovery failed
in this experiment.

Python heap availability recovered to
approximately 90 percent of the application
baseline without restoring CONFIG operation.

The failure condition can therefore
survive application-level transport
destruction and recreation.

### 29.3 Current recovery results

| Level | Observed result |
| --- | --- |
| 1 | CONFIG recovery unsuccessful |
| 2 | CONFIG recovery unsuccessful |
| 3 | Not yet qualified |
| 4 | Inconsistent recovery |
| 5 | Successful in observed recovery tests |

Wi-Fi interface reinitialization remains
a candidate recovery experiment.

The CP 11 Wi-Fi enabled property must
not be presumed to perform a physical
radio reset.

No additional automatic recovery
implementation has been authorized.

## 30. Controlled Hardware Comparison

The original Pico 2 W remains the only
production hardware specimen qualified
against the characteristic Gremlin.

An individual hardware defect has not
been eliminated.

A replacement Pico 2 W was ordered on
December 9, 2026.

The replacement will be installed in
the existing Clonker hardware assembly.

The original Pico will remain available
for immediate rollback and comparative
testing.

### 30.1 Controlled variables

Preserve:

- CircuitPython 11.0.0.
- Initial heap setting of 196608 bytes.
- Disabled native web workflow.
- Production application.
- Configuration and pairing credentials.
- Transport policies and throttling.
- Existing battery and power circuitry.
- Physical controls and OLED.
- Home network and controlled devices.

Expected differences:

- Individual Pico 2 W hardware.
- Factory MAC address.
- Hostname: clonker-pico2.
- Independent DHCP address reservation.

### 30.2 Deployment baseline

The original CP 11 deployment was
backed up before hardware replacement.

All 173 files were verified against
the source filesystem using SHA256.

Zero file mismatches were identified.

The CP 11.0.0 UF2 and SHA256 manifest
were preserved.

The earlier CP 10.3.1 rollback baseline
remains intact.

### 30.3 Qualification workload

The replacement hardware will undergo:

- Integrated functional regression.
- Repeated CONFIG page refreshes.
- Repeated configuration saves.
- Den WSS Picture Cycle execution.
- Extended idle and subsequent execution.
- Normal battery-powered operation.
- Flight Recorder review.

CONFIG remains a particularly valuable
reproduction workload because it does
not require external device communication
or TLS.

### 30.4 Interpretation

Failure reproduction on both boards
would strengthen the case for a shared
software, electrical or environmental
condition.

Failure reproduction restricted to the
original board would strengthen the
individual hardware defect hypothesis.

Differences in failure frequency may
indicate hardware variation or timing
sensitivity.

A successful initial replacement test
will not independently establish
long-term reliability or root cause.

## 31. Replacement Hardware Results

December 9–10, 2026.

The full CONFIG Gremlin was reproduced
on the replacement Pico 2 W running
CircuitPython 11.0.0.

Failure reproduction occurred under:

- Battery-powered operation.
- USB-only operation with the battery
  disconnected.
- CONFIG-only workloads.
- No external device communication.
- No active TLS connections.

The individual defective Pico and
battery power supply hypotheses are
substantially weakened.

Shared hardware design, platform
software and environmental conditions
remain possible contributors.

## 32. CONFIG Blocking-Write Experiment

C1 introduced configurable blocking
writes to the CONFIG server through
the existing shared TCP send helper.

| Recorder | Write timeout | Successful refreshes |
| --- | ---: | ---: |
| FR99 | 0.0 seconds | 2 |
| FR100 | 1.0 seconds | 15 |

Both experiments reproduced the
characteristic approximately
10-second native TCP send stall.

A configured one-second socket
timeout did not bound the observed
native send execution time.

Blocking writes are not an established
correction.

The one-second timeout was retained
during subsequent subtraction
experiments to preserve comparability.

## 33. Production Workload Subtraction

### 33.1 Investigation rationale

Previous standalone networking
experiments had not reliably
reproduced the complete production
Gremlin.

The production CONFIG workload,
however, provided repeatable failure
reproduction without TLS or external
device communication.

The investigation shifted from
adding standalone workload complexity
to subtracting production application
processing.

The HTTP workload, response sizes,
transmission pacing and native
socket behavior were preserved
where practical.

### 33.2 Isolation controls

The following permanent developer
isolation controls were introduced:

device_config.py:

- RUNTIME_REVALIDATION_ENABLED
- JSON_CONFIG_COPY_ENABLED
- REVISION_CACHE_ENABLED

web.py:

- CONFIG_RESPONSE_CACHE_ENABLED

Configuration load and save validation
remain mandatory.

Independent copies of active
configuration data remain mandatory.

### 33.3 Automated reproduction

A workstation-side CONFIG workload
generator was introduced:

`firmware/tests/host/config_refresh_test.py`

Each iteration requests:

- GET /
- GET /api/clock
- GET /api/config

The utility verifies response
completion and reports request
durations and received body sizes.

The test stops on the first failure.

This established automated
reproduction against the production
application without requiring
manual browser refreshes.

It does not constitute a standalone
reproduction independent of Clonker.

### 33.4 Experimental results

| Recorder | Experiment | Successful refreshes | Failure |
| --- | --- | ---: | --- |
| FR101 | S1 | 39 | Yes |
| FR102 | S2 | 100 | No |
| FR103 | S2 automated | 73 | Yes |
| FR104 | JSON copy restored | 100 | No |
| FR105 | JSON copy restored | 12 | Yes |
| FR106 | S3 automated | 62 | Yes |
| FR107 | S4 automated | 300 | No |

FR101 and FR102 used manual browser
refreshes.

Subsequent experiments used the
automated workstation utility.

Failure frequency remains variable.

Individual successful runs do not
establish a permanent correction.

### 33.5 Runtime JSON processing

Steady-state JSON operations per
complete CONFIG refresh:

| Experiment | JSON operations |
| --- | ---: |
| S1 — JSON copying | 5 |
| S2 — Recursive copying | 3 |
| S3 — Cached revision | 2 |
| S4 — Cached payload | 1 |
| S5 — Clock serialization removal | 0 |

Counts apply after applicable cache
initialization.

S5 remains unimplemented.

The remaining S4 JSON operation
serializes the clock response.

JSON processing has not been
established as the root cause.

### 33.6 Configuration construction performance

Representative successful CONFIG
response construction times:

| Experiment | Build time |
| --- | ---: |
| S1 | 431.5 ms |
| S2 | 365.0 ms |
| S3 | 62.6 ms |
| S4 | 1.2 ms |

S3 eliminated repeated canonical
configuration serialization and
FNV-1a revision calculation.

S4 additionally eliminated repeated
configuration copying, response
dictionary construction, JSON
serialization and UTF-8 payload
allocation on cache hits.

Observed S4 construction time
was approximately 99.7 percent
lower than S1.

These optimizations have independent
production value.

## 34. Native Failure Signature

### 34.1 Persistence after subtraction

FR105 and FR106 reproduced
substantially identical native
TCP failure timing despite
significantly different application
processing workloads.

| Diagnostic | FR105 | FR106 |
| --- | ---: | ---: |
| Failed response build | 455.9 ms | 73.5 ms |
| Maximum native send | 9997.8 ms | 9997.7 ms |
| Response size | 10310 bytes | 10310 bytes |
| Reported successful sends | 2 | 1 |
| EAGAIN events | 0 | 0 |

The application-level construction
time reduction did not eliminate
the native send stall.

The approximately 10-second
execution duration remains consistent
with the previously identified
native TCP retry-loop hypothesis.

### 34.2 Apparent false-success condition

The native socket send operation
can report a positive byte count
following the prolonged stall.

The independent workstation HTTP
client can subsequently report an
incomplete response or timeout.

A positive native send return value
does not independently establish
successful data delivery.

The suspected native retry-loop
false-success mechanism remains
unconfirmed.

Native instrumentation or a minimal
independently verified reproduction
is required for stronger attribution.

### 34.3 Python heap observations

FR106 retained substantial available
Python heap memory following failure.

Representative measurements:

- Baseline free heap: 195552 bytes.
- Post-failure monitored free heap:
  188464 bytes.
- Final free heap: 158464 bytes.
- Maximum recorded GC duration:
  approximately 14.95 milliseconds.
- Maximum physical polling gap:
  approximately 10000.76 milliseconds.

These observations do not support
persistent Python heap exhaustion
as a necessary failure condition.

They do not exclude fragmentation,
transient allocation pressure or
native network resource exhaustion.

## 35. S4 Qualification Results

FR107 completed:

- 300 successful CONFIG refreshes.
- 900 successful HTTP transactions.
- 1789.5 seconds of automated testing.
- Zero observed refresh failures.

CONFIG response size remained
10310 bytes including HTTP headers.

The normal CONFIG response required
11 native send calls.

Retained CONFIG response construction
times were approximately
1.1–1.2 milliseconds.

S4 represents the strongest
successful CONFIG stress test
recorded to date.

It does not establish elimination
of the Gremlin.

### 35.1 Important experimental distinction

The CONFIG payload cache removes
repeated dynamic response preparation.

It does not eliminate persistent
storage access from the complete
CONFIG refresh workload.

The HTML response continues to
stream from flash.

The active configuration was already
RAM-resident before S4.

Consequently, the successful S4
experiment does not independently
establish persistent storage I/O
as a failure trigger.

Storage access, allocation behavior
and network servicing must be
investigated independently.

### 35.2 Memory trade-off

S4 retains an approximately 10 KB
encoded CONFIG payload while the
CONFIG server is active.

This increases retained memory
consumption while eliminating
repeated large payload allocations.

Both retained memory and transient
allocation behavior may be relevant
to failure reproduction.

## 36. Standalone Storage and Allocation Laboratory

### 36.1 Objective

Develop a minimal standalone
CircuitPython experiment capable
of reproducing the complete
production Gremlin.

The experiment must not depend on:

- Clonker application modules.
- JSON processing.
- HTTP.
- TLS.
- OLED or physical controls.
- External consumer devices.

The intended result is a portable
reproduction suitable for external
CircuitPython developer investigation.

### 36.2 Experimental hypotheses

Investigate possible relationships
between:

- Persistent flash filesystem reads.
- Repeated large Python allocations.
- Allocation and object lifetime.
- Garbage collection.
- Native TCP resource availability.
- Background network servicing.

These are investigative hypotheses,
not established failure mechanisms.

### 36.3 Workload modes

All modes transmit identical
deterministic payload content.

Mode A — Flash streaming:

Repeatedly read the payload from
persistent storage into a reusable
chunk buffer and transmit each chunk.

Mode B — Cached RAM:

Read the payload once into RAM
and repeatedly transmit the same
immutable payload.

Mode C — Repeated file loading:

Read the complete file into a
newly allocated payload before
each transmission.

Mode D — Repeated RAM allocation:

Allocate and populate a new
payload from a RAM-resident source
before each transmission.

| Mode | Repeated flash reads | Large repeated allocations |
| --- | --- | --- |
| A | Yes | No |
| B | No | No |
| C | Yes | Yes |
| D | No | Yes |

Mode B serves as the primary
control workload.

### 36.4 Initial experimental parameters

Proposed initial values:

- Payload size: 10192 bytes.
- TCP send chunk: 1024 bytes.
- Send interval: 50 milliseconds.
- Iteration count: 1000.
- Socket timeout: 1.0 seconds.
- Configurable iteration pause.
- Configurable connection lifetime.
- Explicit inter-iteration GC disabled.

These values approximate relevant
production CONFIG transmission
characteristics.

The standalone workload will not
initially reproduce the complete
three-request CONFIG refresh sequence.

Accelerated workloads will follow
baseline pacing experiments.

### 36.5 Independent receiver verification

A minimal workstation TCP receiver
will independently verify:

- Actual received byte counts.
- Payload content integrity.
- Complete iteration delivery.
- Receiver-side timeouts.
- Connection termination.

The Pico test will record:

- Iteration number.
- Native send return values.
- Maximum native send duration.
- Partial sends and exceptions.
- Available Python heap.
- Selected workload mode.

A positive native send return value
must not be treated as proof of
successful delivery.

### 36.6 Experimental discipline

Use identical payload content,
chunk sizes and pacing across modes.

Cold power-cycle the Pico between
independent qualification runs.

Avoid changing multiple unrelated
parameters simultaneously.

Repeat both successful and failed
workloads to assess reproducibility.

Record the complete runtime version,
board type and test parameters.

The approximately 10-second native
stall and independent delivery
failure remain primary reproduction
criteria.

### 36.7 Cross-platform qualification

If reliable standalone reproduction
is established, investigate:

- Pico 2 W with CircuitPython 11.
- Pico 2 W with CircuitPython 10.3.1.
- Pico 2 W with MicroPython.
- Other CircuitPython Wi-Fi platforms.

Cross-platform comparisons must
account for differences in runtime,
network implementation and hardware.

The objective is to narrow the
failure mechanism without premature
platform attribution.

## 37. E12 — Standalone TCP Laboratory Results

The four workload modes defined in Section 36 were exercised
with fresh TCP connections, 1024-byte chunks and 50 ms pacing.
Explicit inter-iteration garbage collection remained disabled.

| Mode | Completed connections | Outcome |
| --- | ---: | --- |
| B — Cached RAM | 1000 | Completed |
| A — Flash streaming | 1000 | Completed |
| C — Whole-file loading | 1000 | Completed |
| D — RAM allocation and copying | 776 | EINPROGRESS |
| D — Repeated without reboot | 1000 | Completed |
| Total | 4776 | No classic Gremlin |

The completed connections accounted for 47,760 payload sends
and 48,676,992 independently verified payload bytes.
The interrupted D run reported OSError(119), EINPROGRESS.
This is not the characteristic ten-second send failure.

The standalone tests did not establish flash access, repeated
large allocation or RAM copying as sufficient triggers.
They did not reproduce the full production Gremlin.

### 37.1 S4 extended qualification

FR107 and FR108 together completed 600 CONFIG refreshes,
1,800 HTTP transactions and approximately 37.8 MB of traffic
in 59 minutes and 34 seconds without an observed failure.

The cached response optimization remains valuable independently
of its possible effect on native networking reliability.
The proposed S4 add-back experiments remain deferred.

## 38. LG Allocation and Polling Investigation

LGO1 cached device resolution. LGO2 cached pointer payloads.
LGO4 prepared static SSAP request components. LGO3 introduced
a registration cache subsequently superseded by LGO8.

LGO5 reduced unnecessary receive polling and timeout operations.
Observed empty receive exceptions per 1000 LG polls decreased
from 282.4 in FR114 to 58.0 and 59.6 in FR115 and FR116.
This is approximately a 79 percent reduction, not proof of a
corresponding reduction in native resource consumption.

LGO7A reduced WebSocket upgrade response allocations by avoiding
full response copies and header splitting and releasing temporary
buffers earlier. Remaining LGO7B–E work was deferred.

FR109 reproduced the classic stall after a cold battery-powered
idle period, on the first device operation. FR112 and FR113
also captured upgrade-send failures before LG registration JSON
processing. FR110 and FR111 completed successfully after immediate
and delayed operation. Idle time alone is not a sufficient trigger.

FR115 and FR116 recorded successful SSAP acknowledgments and
pointer transmissions without native failures. Occasional silent
first Picture Cycle behavior remains a separate diagnostic question:
a transport acknowledgment does not prove a visible TV response.

## 39. N1 — Native Heap Source Investigation

CircuitPython 11 on RP2 uses a native TLSF heap from which Python
GC heap areas and native allocations obtain memory. The lwIP
allocation wrapper uses port_malloc(size, true) and port_free().

Relevant CP 11.0.0 source locations:

- supervisor/port_heap.h — native heap interface.
- ports/raspberrypi/supervisor/port.c — native allocator and largest free block.
- ports/raspberrypi/lwip_src/lwip_mem.c — lwIP allocation wrapper.
- main.c — initial Python heap allocation.
- py/gc.c — split heap expansion and reclamation.
- py/modgc.c — reported free memory.
- py/circuitpy_mpconfig.h — split heap configuration.

CIRCUITPY_HEAP_START_SIZE specifies the initial Python heap,
not a hard upper limit. Automatic expansion can request additional
areas from the native heap. An additional area can be reclaimed
when it becomes entirely empty; the initial area is retained.

With automatic split heaps enabled, gc.mem_free() includes
free space in existing GC areas plus the largest potential new
split allocation. It is not a direct measurement of native free
memory, contiguous Python allocation capacity or total physical
free memory. Earlier historical heap labels should be interpreted
with this qualification.

The source review establishes a plausible interaction between
Python allocation history and native networking resources.
It does not establish that this interaction triggers the Gremlin.
No direct native allocator telemetry was collected.

## 40. E13 — Heap and TCP Experiments

Manual allocation experiments demonstrated changes in reported
combined allocated/free memory consistent with split heap expansion
and reclamation. E13.3 showed a temporary retained expanded-area
signature; the automated E13.4 variants did not reproduce it.

E13.4 and its B variant each completed 70 verified TCP transfers
without a classic stall. Both returned to their initial combined
memory readings after cleanup.

E13.5 tested three initial heap sizes, using 30 fresh connections
per size and a verified 1024-byte payload per connection.

| Initial heap | Completed | Maximum native send |
| ---: | ---: | ---: |
| 196608 | 30/30 | 0.732418 ms |
| 131072 | 30/30 | 0.732419 ms |
| 262144 | 30/30 | 0.701901 ms |

Across E13.4 and E13.5, 230 transfers delivered 235,520 verified
bytes. No classic Gremlin was reproduced. E13.5 did not exercise
the large allocation cycle. The optional fourth heap-size test
was skipped and the production setting of 196608 restored.

These results do not exclude native allocation pressure in the
more complex production workload.

## 41. R-Series — CONFIG Allocation Failure Isolation

A distinct failure emerged when CONFIG was entered after successful
Den WSS activity with both connections retained.

| Capture | Observation |
| --- | --- |
| FR117 | CONFIG JSON allocation failure after WSS failure |
| FR118 | First CONFIG refresh failed after successful Den WSS |
| FR119 | Failure persisted with LGO3 registration cache disabled |
| FR120 | CONFIG serialized successfully; native send stalled |
| FR121 | Failure isolated to GET_CONFIG_JSON_DUMPS |

CONFIG-only and Sunroom WS comparison runs each completed 100
refreshes. Sunroom connection retention at the first CONFIG request
was not independently verified.

FR121 recorded MemoryError allocating 9824 bytes, with reported
free memory of 97596 bytes in the failure diagnostic. Both WSS
connections were healthy. This reading is not a measurement of
contiguous available memory immediately before serialization.

FR120 instead recorded a completed 10310-byte response build
followed by a native send stall of approximately 9997.9 ms.

These are distinct observed failure paths. Fragmentation, split
heap behavior and transient allocation pressure remain plausible
contributors, not demonstrated causes of the native TCP stall.
A targeted pre-serialization GC experiment was deferred in favor
of reducing LG allocation requirements.

## 42. LGO8 — Registration and Runtime Payload Preparation

LGO8A replaced runtime registration manifest construction with
static byte components. FR122 completed six CONFIG refreshes before
a native WSS control send stalled; no JSON allocation failure
was recorded.

LGO8B consolidated the manifest representation, shared the builder
with assisted pairing and eliminated serialization of controlled
ASCII request identifiers. FR123 completed 100 CONFIG refreshes
in 602.6 seconds with both WSS connections retained, 18 successful
PING/PONG exchanges and no native failure or JSON allocation error.

Run-exit reported free memory increased from 41040 bytes in FR121
to 71184 in FR122 and 104144 in FR123. These are observations,
not controlled measurements of memory saved by individual changes.

LGO8C/E moved static SSAP command and escaped client-key preparation
to configuration load/save. Prepared data and the adapter cache
are published through the existing activation lifecycle. Runtime
request identifiers remain fresh. Assisted pairing retains a
fallback for newly obtained keys.

LGO8D passes incoming byte payloads directly to json.loads(),
verified on CP 11.0.0. Parsing still allocates Python objects.
No new forced GC, heap setting or pacing policy was introduced.

## 43. Final Native Failure Evidence

| Capture | Role and stage | Native send | Requested/reported bytes |
| --- | --- | ---: | ---: |
| FR124 | Pointer runtime send | 5199.28 ms | 59/59 |
| FR125 | Pointer protocol PONG | 9997.68 ms | 35/35 |
| FR126 | Pairing upgrade send | 9997.744 ms | 151/151 |
| FR127 | Pointer upgrade send | 9997.744 ms | 151/151 |

FR124 followed two successful Picture Cycles. The third was
abandoned and both WSS connections retired. The shorter stall
was not classified as the classic Gremlin.

FR125 completed 66 CONFIG refreshes before the host timed out
on refresh 67. The native WSS stall occurred during background
protocol servicing, with no failed user command. The last completed
CONFIG response was 10310 bytes, built in approximately 1.2 ms.
The WSS stall is the likely explanation for the host timeout;
a CONFIG allocation failure was not recorded.

FR126 failed during Den assisted pairing before registration.
FR127 followed successful pairing and Test Remote activity;
the subsequent physical Picture Cycle failed during pointer setup.
Both captures recorded approximately one additional second of
receive timeout following the native send stall.

FR123 and FR125 together completed 166 CONFIG refreshes without
recorded JSON allocation failure. This does not guarantee that
allocation failures cannot recur.

The repeated native timings remain consistent with Section 28's
retry-loop hypothesis. Positive reported byte counts are not proof
of delivery. Neither the actual native error sequence nor the
suspected false-success path has been directly instrumented.

## 44. Chapter 21 Final Qualification and Disposition

December 11, 2026.

CircuitPython 11.0.0 is accepted as the production baseline.
Sunroom WS, assisted pairing on both televisions, two changed
configuration saves with new client keys, and normal operation
in both rooms passed functional qualification. Den WSS and
combined CONFIG stress remain subject to the known native stall.
The user reported only WSS Gremlin occurrences during final
normal operation, with no other observed timeout types.
Earlier plain TCP CONFIG failures remain part of the evidence.

Retained production policies:

- CIRCUITPY_HEAP_START_SIZE = 196608
- RUNTIME_REVALIDATION_ENABLED = False
- JSON_CONFIG_COPY_ENABLED = False
- REVISION_CACHE_ENABLED = True
- CONFIG_RESPONSE_CACHE_ENABLED = True
- CONFIG write timeout = 1.0 seconds
- WSS_WRITE_TIMEOUT = 1.0
- WSS_IDLE_RETIREMENT = False
- Existing WSS and CONFIG send throttling.
- S1–S4 and completed LG optimizations.
- Shared cooperative transports, dispatcher and Dumb Queue.

The individual Pico defect and battery supply hypotheses are
weakened by reproduction on replacement hardware and USB-only
operation. The full Gremlin remains unreproduced in standalone
experiments. No external defect report has been submitted.

## 45. Chapter 22 — Resource Retirement and Native Activity Reduction

December 11, 2026.

Chapter 22 investigated unnecessary resource retention,
native networking activity and adapter maintenance.

The accepted CircuitPython 11.0.0 production platform,
initial heap setting, write timeout policies and send
throttling remained unchanged.

The objective was to improve application resource
management independently of the unresolved native
networking Gremlin.

### 45.1 Selective WSS resource retirement

The LG adapter now supports selective retirement of
its WSS control and pointer connections upon:

- Departure from the owning room during RUN mode.
- Entry into CONFIG mode.

Outstanding application work defers retirement.

CONFIG retirement is transition-driven rather than
continuously enforced during CONFIG operation.

The existing WSS time-based idle retirement remains
disabled.

Production settings:

| Setting | Value |
|---|---|
| WSS_ROOM_RETIREMENT | True |
| WSS_CONFIG_RETIREMENT | True |
| WSS_IDLE_RETIREMENT | False |

The transition-driven retirement switches permit
restoration of retained WSS behavior for diagnostic
comparison and CONFIG stress testing.

Denon persistent TCP, Roku persistent HTTP and ordinary
LG WS retention policies remain unchanged.

### 45.2 FR132 — Room-departure retirement

FR132 demonstrated successful retirement of both
LG WSS connections when leaving their owning room.

Recorded results:

- Control close reason: room_changed.
- Pointer close reason: room_changed.
- Shared SSL context releases: 1.
- Successful Roku requests: 138.
- Successful Denon commands: 14.
- WSS receive attempts: 641.
- Empty WSS receive attempts: 638.
- Native failure fingerprints: 0.
- Connection close errors: 0.
- Abandoned application operations: 0.

For comparison, FR131 recorded 3,092 WSS receive
attempts during approximately 234 seconds of operation.

FR132 recorded 641 receive attempts during
approximately 372 seconds of operation.

The observed reduction was approximately 79 percent
despite the longer recording duration.

These recordings are not controlled comparisons.

The result demonstrates successful resource retirement
and reduced exposure to unnecessary retained-session
maintenance.

It does not establish a reduction in the probability
of encountering the underlying native defect.

### 45.3 FR133 — CONFIG-entry retirement

FR133 demonstrated successful retirement upon entering
CONFIG without changing the selected room.

Recorded results:

- Control close reason: config_entered.
- Pointer close reason: config_entered.
- Shared SSL context releases: 1.
- WSS receive attempts: 733.
- Empty WSS receive attempts: 730.
- Native failure fingerprints: 0.
- Connection close errors: 0.
- Abandoned application operations: 0.

Subsequent CONFIG browser activity completed
successfully.

Selective retirement eliminates the unnecessary
maintenance of the retired WSS sessions during
ordinary CONFIG activity.

It does not eliminate the possibility of independent
native TCP failures affecting the CONFIG server.

### 45.4 FR134 — Gremlin after clean resource retirement

FR134 provided important evidence concerning the
persistence of the native failure condition.

The user performed a successful Den Picture Cycle,
selected Sunroom, exercised Roku navigation and
returned to Den.

Subsequent Den Picture Cycle attempts encountered
the existing native WSS Gremlin.

Returning to Sunroom and then selecting Den again
did not restore WSS operation.

The original WSS control and pointer connections
had already been retired successfully.

Recorded results:

- Original control and pointer close reasons:
  room_changed.
- SSL context creations: 3.
- SSL context releases: 3.
- Connection close errors: 0.
- Successful Roku requests: 67.
- Native WSS failure fingerprints: 2.
- Gremlin occurrences: 2.
- Received PINGs: 0.
- Transmitted PONGs: 0.

The final failure fingerprint identified the WSS
control-channel upgrade transmission stage.

| Measurement | Recorded value |
|---|---:|
| Native TCP send duration | 9,997.714 ms |
| Native TCP requested bytes | 151 |
| Native TCP returned bytes | 151 |
| Subsequent native receive duration | 1,001.221 ms |
| Native receive error | ETIMEDOUT (116) |
| TLS write duration | 11,000.06 ms |
| TLS write error | ETIMEDOUT (116) |
| Raw socket writable | True |
| Wi-Fi connected | True |
| RSSI | -59 dBm |
| Free Python heap at failure | 147,528 bytes |

The positive native send return value does not
independently establish successful delivery.

Failure recovery and garbage collection restored
free Python heap to approximately 183 KB.

The user confirmed that power-cycling the Clonker,
without power-cycling the LG television, restored
operation.

### 45.5 Implications of FR134

The native failure condition can recur after:

- Successful retirement of the original TCP sockets.
- Retirement of the original WebSocket sessions.
- Release of the original SSL context.
- Subsequent creation of new SSL contexts.
- Return to the affected room.
- Continued successful Roku communication.

The recorded failure did not require WebSocket
PING/PONG traffic.

The failure also occurred with substantial free
Python heap.

These observations weaken explanations requiring:

- A permanently retained individual WSS socket.
- A permanently retained individual SSL context.
- Background PONG transmission as a necessary trigger.
- Immediate exhaustion of the Python heap.
- Complete loss of Wi-Fi connectivity.

They do not exclude these factors as possible
contributors under other circumstances.

The evidence strengthens the hypothesis that a
failure condition can persist beyond the lifetime
of an individual application connection.

Power-cycling the Clonker restores its native
networking environment, but also changes the
connection state observed by the remote endpoint.

The exact defective component remains unidentified.

No definitive distinction between CircuitPython,
lwIP, CYW43 driver, Wi-Fi firmware and remote-endpoint
interaction has been established.

### 45.6 Demand-driven WSS receive processing

LGO9A avoids unnecessary runtime control-channel
JSON parsing when no application response is pending.

Required WebSocket protocol processing remains intact.

LGO10A revised WSS receive pacing:

| Receive service | Previous | Revised |
|---|---:|---:|
| Active control response | 20 ms | 20 ms |
| Idle control | 100 ms | 500 ms |
| Pointer | 100 ms | 500 ms |

With both connections established and idle, the
nominal scheduled receive-service frequency decreases
from 20 to 4 services per second.

This is an 80 percent reduction in scheduled idle
receive-service frequency.

It is not necessarily an equivalent reduction in
native socket calls or radio activity.

FR140 demonstrated successful Picture Cycles,
correct PING/PONG processing and clean CONFIG-entry
retirement.

The user confirmed responsive operation.

### 45.7 Connectivity and transport overhead investigations

LGO10B examined the Pico CircuitPython 11.0.0
implementation of wifi.radio.connected.

The inspected CircuitPython implementation delegates
to CYW43 TCP/IP link-status reporting.

The inspected upstream CYW43 implementation derives
that status from existing network-interface and
Wi-Fi connection state.

No direct radio transaction or network packet
transmission was identified in the inspected path.

The exact CYW43 revision incorporated into the
production build was not independently verified.

No additional connectivity caching was introduced.

LGO10C reviewed shared TCP, TLS and WebSocket
transport maintenance.

The Pico socket timeout setter was verified to
update the socket timeout field without directly
initiating network activity.

The corresponding SSL timeout implementation was
not independently verified.

Existing cooperative scheduling gates, native
operation boundaries, send throttling and transport
ownership were retained.

Native readiness polling remains disabled for
LG WSS runtime receive processing.

Neither investigation justified a production change.

### 45.8 Adapter idle fast paths

LGO10D introduced an LG WSS idle fast path that
bypasses ordinary maintenance when no setup,
transmission, response processing, buffered frame
inspection or scheduled receive service is required.

FR141 recorded:

- Idle fast-path bypasses: 102,679.
- Full runtime polls: 725.
- Successful Picture Cycles: 2.
- Received PINGs: 6.
- Transmitted PONGs: 6.
- Native failure fingerprints: 0.

Approximately 99.3 percent of the combined counted
full-poll and idle-bypass paths used the fast path.

This calculation excludes earlier returns associated
with the absence of established connections.

LGO10E introduced a Roku adapter idle fast path
when no volume hold, physical button hold or
retained idle HTTP socket requires maintenance.

Denon's existing no-resource and receive-deadline
fast paths were retained without modification.

These changes reduce unnecessary application
maintenance execution.

They are not native recovery mechanisms.

### 45.9 FR142 — Native failure after idle optimizations

FR142 reproduced the native WSS Gremlin after
implementation of both adapter idle fast paths.

An initial Den Picture Cycle completed successfully.

A subsequent SSAP launcher transmission failed.

Unlike earlier PONG-associated failures, this
failure involved an application transmission.

| Measurement | Recorded value |
|---|---:|
| Native TCP send duration | 9,997.804 ms |
| Native TCP requested bytes | 156 |
| Native TCP returned bytes | 156 |
| Native TCP send error | None reported |
| TLS write duration | 10,019.53 ms |
| TLS write error | ETIMEDOUT (116) |
| Raw socket writable | True |
| Wi-Fi connected | True |
| RSSI | -35 dBm |
| Free Python heap at failure | 112,912 bytes |

Additional recorded evidence:

- Received PINGs: 4.
- Transmitted PONGs: 4.
- Native WSS failure fingerprints: 1.
- Gremlin occurrences: 1.
- Successful Roku HTTP requests: 19.
- Roku HTTP failures: 0.
- Maximum physical polling gap: approximately 10.125 s.

The native TCP send returned the requested byte
count after approximately ten seconds.

The TLS operation exceeded its application deadline.

The reported positive native send result does not
establish successful delivery.

This remains consistent with the previously
documented native retry-loop and conditional
false-success hypotheses.

Neither hypothesis has been conclusively verified
through native instrumentation.

### 45.10 FR142 — Failure cleanup

Following the failure:

- Both WSS connections closed with reason
  runtime_failure.
- The shared SSL context was released.
- No connection close errors were recorded.
- No abandoned SSAP responses remained.
- No queued application work remained.

Recorded free Python heap:

| Cleanup stage | Free bytes |
|---|---:|
| Before failure cleanup | 110,272 |
| After resource retirement | 168,304 |
| After garbage collection | 180,400 |

The recorded increase was 70,128 bytes.

The cleanup demonstrates substantial recovery of
Python-managed resources.

It does not establish recovery of every underlying
native networking resource.

### 45.11 Failure persistence and selectivity

The Chapter 22 evidence demonstrates that the
Gremlin can occur during both:

- Fresh WSS connection establishment.
- Application transmission on established WSS
  connections.

Successful Roku HTTP communication can coexist
with the WSS failure condition.

This does not establish that the underlying defect
is exclusive to WSS or TLS.

Earlier plain TCP CONFIG failures remain part of
the investigation evidence.

Likewise, successful Python resource cleanup does
not establish that all native networking state has
returned to its original condition.

No automatic Wi-Fi recovery, native stack reset
or additional application recovery policy was
introduced during Chapter 22.

### 45.12 Recorder capture integrity

FR134 was repeatedly retrieved during several
subsequent attempted recordings.

The user discovered a disconnected yellow wire
at the boot-mode switch.

Following hardware correction, FR139 confirmed
successful capture of a fresh Flight Recorder
snapshot.

The repeated copies of FR134 must not be counted
as independent Gremlin occurrences or independent
experimental results.

## 46. Chapter 22 — Disposition and Carry-forward

The following production improvements are retained
for their independent engineering benefits:

- Demand-driven runtime JSON parsing.
- Selective WSS room-departure retirement.
- Selective WSS CONFIG-entry retirement.
- Revised WSS idle receive pacing.
- LG WSS idle fast path.
- Roku idle fast path.
- Existing Denon receive maintenance fast paths.

No demonstrated Gremlin cure has resulted from
these improvements.

The existing CircuitPython 11.0.0 production
baseline remains accepted with its documented
native networking limitation.

### 46.1 Outstanding application qualification

- Sunroom Roku volume hold and braking regression.
- Repeated WSS retirement and reacquisition.
- Outstanding-work retirement deferral.
- CONFIG Test Remote regression.

### 46.2 Outstanding native investigation

- Native allocator and retry-loop instrumentation
  (E11.1/E11.2).
- Independent reproduction of the complete
  production Gremlin.
- CONFIG Failure Fingerprinter integration.
- Independent packet capture.
- Level 3 Wi-Fi recovery qualification.
- Alternative runtime and platform comparisons.
- CircuitPython 11 maintenance monitoring.
- Upstream CYW43, lwIP and Pico networking
  maintenance monitoring.

### 46.3 Other deferred engineering work

- CONFIG JSON construction.
- S5 clock serialization.
- LGO7B–E frame and transport buffer ownership.
- First-runtime-SSAP silent behavior diagnostics.
- Assisted pairing initiation blocking the
  CONFIG handler.

### 46.4 Python execution context and PYSTACK

The subsequent GH-22B and GH-22C laboratory
investigations established a separate native TLS
failure fingerprint involving execution context.

Unlike the original TCP Gremlin, GH-22C produces
an immediate native TLS EINVAL rather than a
prolonged TCP send stall and ETIMEDOUT.

The GH-22C failure was reproduced using ordinary
nested Python functions and was sensitive to
PYSTACK capacity.

Controlled reversal results:

- 2048 bytes: FAIL.
- 4096 bytes: PASS.
- 2048 bytes: FAIL.

The production settings.toml baseline now includes:

- CIRCUITPY_HEAP_START_SIZE = 196608
- CIRCUITPY_PYSTACK_SIZE = 8192

The enlarged PYSTACK mitigates the reproduced
GH-22C laboratory failure.

However, the original production TCP Gremlin
subsequently recurred with the enlarged PYSTACK.

Consequently:

- PYSTACK enlargement is retained for its
  independently demonstrated benefit.
- GH-22C is not considered a reproduction of
  the complete original TCP Gremlin.
- Adequate free GC heap does not establish
  adequate PYSTACK or native memory capacity.
- The original native networking failure
  mechanism remains unresolved.

### 46.5 Platform resource investigation

Chapter 23 expands the investigation of
CircuitPython interpreter and native platform
resource limits using the dedicated clonker-dev
Pico 2 W.

The initial platform source audit also identified
an outstanding question concerning CircuitPython
Web Workflow resource consumption.

Setting CIRCUITPY_WEB_API_PORT to 0 has been
used to suppress normal Web Workflow access.
Complete suppression of its native listener
has not yet been demonstrated.

The CP 11.0.0 source explicitly prevents HTTP
Web Workflow startup when CIRCUITPY_WEB_API_PASSWORD
is omitted.

The example configuration now comments out that
password setting. Production deployment and
resource-consumption effects remain to be verified.

Related reference documents:

- PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md
- CIRCUITPYTHON_PLATFORM_TUNING.md

Chapter 22 is closed.

The native networking investigation remains open.

No additional automatic recovery policy or platform
migration has been authorized.

The application is now more selective about the
resources it retains and the maintenance it performs.

The native failure remains observable despite those
improvements.

The next native investigation should continue to
distinguish failure triggers, persistent failure
conditions, resource ownership and the underlying
failure mechanism.

## 47. Chapter 25 — Diagnostic Architecture and Persistent Failure State

Date: December 15, 2026

### 47.1 Diagnostic architecture qualification

Chapter 25 replaced dynamically retained diagnostic message
strings with preallocated structured event storage, permanent
message IDs and deferred descriptive message rendering.

Controlled target-hardware measurements demonstrated
substantial reductions in transient diagnostic allocation.

Three comparative GH23A v9 laboratory runs completed:

| Run | FR | Serial | Pictures | Roku commands | Result |
| --- | --- | --- | ---: | ---: | --- |
| F9 #1 | ON | OFF | 180 | 120 | PASS |
| F9 #2 | ON | OFF | 180 | 120 | PASS |
| F #1 | ON | ON | 180 | 120 | PASS |

All 900 workload operations succeeded without recovery attempts.

The new diagnostic architecture has been deployed to production
with Flight Recorder capture enabled and serial rendering disabled.

Production snapshot persistence, reconstruction and native
failure fingerprint preservation were successfully demonstrated.

Reduced allocation churn is established for the measured paths.
Reduced heap fragmentation and improved native TLS memory
availability have not been directly demonstrated.

See DIAGNOSTIC_ARCHITECTURE.md for detailed qualification results.

### 47.2 Production GH23A recurrence

Following production deployment, Den Picture Cycle again
abandoned at the top of the LG Quick Settings menu.

The Flight Recorder confirmed:

- Transport: wss.
- Role: pointer.
- Stage: tls_wrap.
- Exception: MemoryError.
- Native elapsed time: 47 ms.
- Free Python heap: 108064 bytes.
- Wi-Fi connected: True.
- Raw socket writable: True.
- Raw poll flags: 4.
- Remaining deadline: 9821 ms.

This is the GH23A failure fingerprint, not the original
approximately ten-second native TCP send ETIMEDOUT Gremlin.

Production activity included an active Denon TCP connection
in addition to Roku and LG activity. The recent comparative
laboratory workloads did not include equivalent Denon command
traffic. Its significance remains unestablished.

### 47.3 Persistent production failure state reconfirmed

The operator reconfirmed the following behavior on the
Chapter 25 production firmware:

- Subsequent Den Picture Cycle attempts can repeatedly
  abandon at the top of Quick Settings.
- The condition persists across supervisor.reload().
- Physical DFRobot power-off/power-on usually restores
  successful Den Picture Cycle operation.
- Sunroom WS Picture Cycle remains consistently reliable.

Individual GH23A failures have been reproduced in standalone
laboratory testing, including immediate recurrence.

However, the predictable persistent production failure state,
including persistence across software reload, has not been
reproduced in the standalone laboratory.

Native fingerprints were not captured for every successive
post-reload attempt. Identical failure identity across all
attempts therefore remains unconfirmed.

### 47.4 Native reset implications

Earlier CircuitPython 10.3.1 source investigations identified
differences between the native cleanup paths associated with
supervisor.reload() and microcontroller.reset(), including
limitations concerning CYW43 wireless subsystem reset.

The operator recalls that microcontroller.reset() previously
failed to recover the persistent failure condition.

The existing manual reboot selection remains:

    USE_SUPERVISOR_RELOAD = True

No new microcontroller.reset() recovery experiment was
performed during this Chapter 25 checkpoint.

The earlier native reset findings should be requalified
against the deployed CircuitPython 11.0.0 source.

Persistence across Python reload weakens an explanation
based exclusively on Python heap fragmentation.

Retained native TLS, socket, lwIP or CYW43 subsystem state
remains a candidate explanation, not an established cause.

Physical power-cycle recovery does not independently identify
which native subsystem is responsible.

### 47.5 Investigation disposition

Chapter 25 achieved its diagnostic architectural objectives.

The following remain distinct investigative targets:

- Original approximately ten-second native TCP Gremlin.
- GH22C execution-context-sensitive TLS EINVAL, mitigated
  by increased PYSTACK capacity.
- GH23A pointer WSS TLS MemoryError.
- Persistent production failure state and its recovery
  requirements.

A common underlying mechanism has not been established.

Preserve the new diagnostic architecture and continue normal
production operation with Flight Recorder capture enabled.

Prioritize evidence concerning failure persistence, reset
boundaries and differences between production and standalone
execution environments.

No additional automatic recovery policy, transport changes
or platform migration is authorized by this checkpoint.

## 48. Chapter 26 — Automated Gremlin Reproduction Breakthrough

December 15, 2026.

### 48.1 Architectural changes preceding reproduction

Three independently qualified allocation improvements
are now present in the production application:

- Chapter 25 structured diagnostic capture.
- Chapter 26 preallocated 16-slot Dumb Queue.
- Chapter 26 preallocated OLED rendering workspaces.

These changes reduce selected sources of transient
Python allocation and object churn.

Neither GH23A nor the classic native TCP stall
has been eliminated.

The observed failures do not require dynamically
allocated queue task containers.

The architectural improvements should be retained
for their independently demonstrated benefits.

### 48.2 Full Application Driver

The investigation has established a new laboratory
execution environment that invokes the actual
production application scheduler with virtual
GPIO and I2C interfaces.

Unlike previous adapter-isolation experiments,
the Full Application Driver preserves production
physical-control interpretation, Custom Action
selection, OLED rendering, scheduling, configuration
and device adapter execution.

The actual configured network devices are used.

Reference implementation:

    firmware/tests/system/test_app_driver.py

Reference scenario: G1D.

Detailed workload, qualification and numerical
results are maintained in:

    firmware/tests/TRANSPORT_FAILURE_LAB.md
    Section 27.

### 48.3 Reproduction results

The initial six G1D runs produced:

- Three classic runtime native TCP send stalls.
- One classic native TCP send stall during
  pointer WebSocket upgrade.
- Two pointer TLS-wrap MemoryError failures.

All six runs failed their Picture Cycle.

All nine preceding Roku requests succeeded
in each run.

The queue remained at a peak depth of one.

No Denon command traffic or cross-room activity
was necessary.

This is the first controlled automated
full-application reproduction series of the
characteristic production TCP Gremlin.

### 48.4 Runtime versus upgrade failure

The runtime failures occurred during the
third pointer command, ENTER.

The native TCP send stalled for approximately
9997.7 ms before returning all 59 requested bytes.

The subsequent TLS deadline check generated
OSError 116.

G1D run 6 reproduced the same characteristic
stall duration during pointer WebSocket upgrade.

The native TCP send stalled for 9997.804 ms
before returning all 151 requested bytes.

A native receive error was also recorded.

The resulting exception was not marked as
a Clonker-generated deadline.

The approximately ten-second native stall
must be distinguished from the mechanism
that ultimately reports ETIMEDOUT.

The characteristic stall occurs across different
payload sizes and protocol stages.

Neither the ENTER command nor an established
pointer WebSocket session is required.

The underlying native mechanism remains unknown.

### 48.5 Starting-condition correlation

The initial G1D reproduction series exhibited
a striking starting-condition correlation.

Physical power cycle followed by STARTUP:

- Run 3: GH23A.
- Run 5: GH23A.

REPL_RELOAD:

- Run 1: classic runtime TCP stall.
- Run 2: classic runtime TCP stall.
- Run 4: classic runtime TCP stall.
- Run 6: classic upgrade TCP stall.

Both cold-start GH23A failures reported
92288 bytes of free heap and a 48 ms
TLS-wrap failure duration.

The power-cycle runs did not reproduce the
classic TCP stall in this initial series.

However, physical power cycling did not restore
successful G1D Picture Cycle operation.

This differs from the previously observed
production tendency for power cycling to
restore normal operation.

The difference must be investigated rather
than silently reconciled.

### 48.6 Possible relationship between GH23A and the Gremlin

The operator proposed that GH23A might be
a precursor to the classic TCP Gremlin.

The observed STARTUP versus REPL_RELOAD
correlation makes this a useful hypothesis.

It is not yet established that:

- GH23A creates persistent native resource damage.
- GH23A is necessary for a later TCP stall.
- REPL reload retains the specific state
  responsible for the TCP stall.
- Both failures have a common root cause.

The initial G1D runs were not a randomized
or independently controlled reset experiment.

Python allocation history, native resource
retention, endpoint state and execution timing
remain potential explanatory variables.

The earlier CP 10.3.1 reset-path investigation
requires requalification against CP 11.

### 48.7 Revised investigative strategy

The previous investigative bottleneck was
the inability to reliably reproduce the
classic production TCP stall in laboratory tests.

That bottleneck has now been substantially
removed by the Full Application Driver.

The next objective is not additional
uncontrolled stress testing.

The next objective is controlled subtraction
from the reproducible full-application context.

Preserve G1D unchanged.

Create separate G2-series scenarios that
remove one workload or execution component
at a time.

Retain the ability to compare cold-start
and REPL-reload behavior.

Maintain independent GH23A and classic
TCP stall classifications.

The eventual objective remains a minimum
reproducer suitable for native platform
investigation and, if warranted, submission
to CircuitPython maintainers.

A full-application reproducer is a major
investigative milestone, but not yet a
platform defect attribution.

No new production recovery policy is
authorized by this checkpoint.

## 49. Chapter 26 — Timing-sensitive TLS failure isolation

**Date:** December 16, 2026

Detailed experimental procedures and measurements:
TRANSPORT_FAILURE_LAB.md, Section 28.

### 49.1 Revised failure signature distribution

Three additional G1D reference runs reproduced
GH23A under both REPL-reload and physical
power-cycle conditions.

Cumulative G1D results:

- Nine runs.
- Four classic native TCP stalls.
- Five GH23A pointer TLS MemoryErrors.
- Zero successful Picture Cycles.

The original starting-condition correlation
documented in Section 48 did not persist.

REPL reload no longer consistently produces
the classic TCP stall.

Physical power cycling does not consistently
restore successful operation under G1D.

Driver revisions introduced additional
allocation-layout differences despite preservation
of the original G1D workload.

The specific failure signature is not invariant.

### 49.2 Progressive removal of suspected triggers

The G2 subtraction series progressively removed
activity from the G1D reference workload.

| Scenario | Removed activity | Result |
| --- | --- | --- |
| G2A | Exploratory encoder activity | 2 GH23A |
| G2B | Roku navigation | 1 GH23A |
| G2C | Remaining Roku HOME | 2 GH23A |
| G2D | Extended initial idle | 2 PASS |

GH23A is reproducible without:

- Roku command activity.
- Persistent Roku HTTP connection reuse.
- Denon command activity.
- Room transitions.
- Exploratory Custom Action encoder activity.

These are not necessary conditions for GH23A.

Their potential contribution to the classic
TCP stall has not been excluded.

The G2C workload retains the complete production
scheduler and one LG Picture Cycle, selected
through virtual physical controls.

Production physical-control processing,
OLED rendering, adapter maintenance and
memory monitoring remain active.

### 49.3 Initial idle as a discriminating variable

G2C and G2D execute the same operation sequence.

The initial selection delay differs:

    G2C: 50010 ms
    G2D:  2000 ms

Both retain the 90-second observation window.

Using the same driver revision:

    G2D run 1: PASS
    G2C run 2: GH23A
    G2D run 2: PASS

G2C run 2 and G2D run 2 reported identical
initial heap measurements:

    Initial free heap: 385872
    Before main:       151632
    Main baseline:     137408

G2C consistently establishes the SSAP connection
and successfully transmits Quick Settings.

The subsequent pointer TLS establishment
fails with MemoryError within approximately
48 ms.

Reported free heap at failure:

    G2C run 1: 94848 bytes
    G2C run 2: 94688 bytes

G2D successfully establishes both encrypted
connections and completes the Picture Cycle.

Both connections remain active during the
observation window, including successful
WebSocket ping/pong activity.

This is strong evidence of an association
between initial idle duration, or accumulated
application execution during that interval,
and the observed GH23A failure condition.

It is not proof that elapsed time itself
causes the failure.

Identical initial free heap does not establish
identical allocation history, fragmentation,
native allocator capacity or execution context
at TLS establishment.

### 49.4 Revised hypothesis boundaries

The current results do not establish that:

- Successful early communication repairs
  an unstable native networking stack.
- Native networking resources progressively
  deteriorate with uptime.
- GH23A necessarily precedes a classic stall.
- Both signatures have a common root cause.
- The reported Python free heap represents
  native contiguous allocation availability.
- CircuitPython is independently defective.
- Clonker TLS lifecycle management is defective.

G2D demonstrates successful early connection
establishment and continued connection viability.

It does not demonstrate successful establishment
of another encrypted connection after extended
idle.

Successful SSAP establishment alone is
insufficient to prevent GH23A in G2C.

The failure occurs during establishment of
the second encrypted connection.

This distinction warrants focused investigation
of simultaneous TLS resource requirements,
connection lifecycle and execution boundaries.

### 49.5 TLS session and context lifecycle hypothesis

Distinguish three independent reuse mechanisms:

1. Persistent TCP/TLS connection reuse.
2. SSL context reuse.
3. Negotiated TLS session resumption.

SSL context reuse does not establish TLS
session resumption.

Clonker uses persistent encrypted connections
and SSL context reuse.

Whether the current CircuitPython and mbed TLS
build implements or exercises session caching,
session tickets or session resumption remains
unverified.

Prior reports concerning desktop Python and
OpenSSL provide investigative leads, not
evidence of an equivalent defect on Pico 2 W.

Investigate the actual CircuitPython source
and Clonker implementation for:

- Native TLS context allocation and ownership.
- Negotiated session-state retention.
- Simultaneously active encrypted connections.
- SSL context sharing.
- Partial TLS initialization failure cleanup.
- Native versus Python memory allocation.
- Resource retirement and cleanup ordering.
- Resource retention across interpreter reloads.

Candidate controlled experiments:

- Independent SSL contexts for SSAP and pointer.
- Deliberate SSAP retirement before pointer
  TLS establishment.
- Early connection establishment followed by
  explicit retirement and later reconnection.

These experiments change resource requirements
and potentially allocation layout.

Interpret results accordingly.

### 49.6 Cooperative execution-boundary hypothesis

The successful standalone F-series experiments
exercise production dispatcher, adapter and
transport modules.

They do not execute the complete production
main scheduler.

The full application introduces additional
physical-control processing, OLED rendering,
memory monitoring and other scheduled services.

Consequently, identical transport modules
do not guarantee identical execution context
at each native networking call.

The TLS wrap operation itself is synchronous
from the application's perspective.

However, TCP establishment, TLS establishment,
WebSocket upgrade and first transmission may
span separate cooperative execution intervals.

Potential intervening activity includes:

- Python allocations.
- Garbage collection.
- Other adapter maintenance.
- Physical-control processing.
- OLED rendering.
- Performance and memory monitoring.

A particular combination of operation ordering,
resource lifetime and execution context may
expose a latent native networking defect.

The earlier GH22C PYSTACK-sensitive EINVAL
failure demonstrates that native networking
behavior has previously been sensitive to
the surrounding Python execution environment.

It does not establish the mechanism responsible
for GH23A or the classic TCP stall.

The current hypothesis is that preventing
intervening application execution across
selected networking stages may eliminate
or reduce the observed failure condition.

This hypothesis remains untested.

### 49.7 Application blocking versus socket blocking

These are distinct experimental variables.

Application-level blocking:

    Execute selected networking stages without
    returning to unrelated application services.

Native socket blocking:

    Configure native socket operations to wait
    for completion or timeout.

An application-level blocking sequence may
still use nonblocking native sockets.

CircuitPython internal background processing
may continue while the application remains
inside a blocking sequence.

Existing Clonker blocking-send controls were
introduced during earlier transport experiments.

They have not eliminated the outstanding
failure signatures.

Do not assume that changing native socket
mode is equivalent to eliminating application
scheduler interleaving.

### 49.8 Proposed BL-series investigation

Preserve G1D, G2C and G2D as reference controls.

First audit the actual source-level execution
boundaries and resource ownership across:

- Production main scheduler.
- Dispatcher.
- LG adapter.
- WebSocket implementation.
- TCP transport.
- TLS transport.

Then use the G2C workload to evaluate
progressively grouped networking operations.

Provisional experimental scopes:

| Test | Blocking scope |
| --- | --- |
| BL1 | TCP establishment + TLS establishment |
| BL2 | BL1 + WebSocket upgrade |
| BL3 | BL2 + first WebSocket transmission |
| BL4 | Complete SSAP-to-pointer establishment |

Exact scopes remain subject to the source audit.

Preserve existing native socket modes where
practical during the initial experiments.

Retain bounded deadlines, native failure
fingerprinting and current recovery policies.

Prefer an isolated diagnostic toggle with
existing production behavior as default.

If a blocking variant succeeds, progressively
narrow its scope to identify the relevant
execution boundary.

Repeat reference controls and promising
variants before attributing causality.

A successful blocking experiment would
identify a potentially useful workaround.

It would not independently establish the
underlying native defect.

### 49.9 Deferred early-communication experiment

G2E remains planned.

Perform an early successful Picture Cycle,
retain an extended idle interval, then
execute another Picture Cycle.

Subsequent variants may explicitly retire
the existing encrypted connections before
the second cycle.

Distinguish protection associated with:

- Earlier successful communication.
- Retained encrypted connection state.
- Avoidance of subsequent TLS establishment.
- Accumulated application execution.

G2E is temporarily secondary to the
execution-boundary investigation.

### 49.10 Long-term production architecture

If synchronous connection establishment
improves stability, consider a hybrid model:

- Synchronous connection establishment.
- Cooperative runtime communication.
- Persistent connection retention.

Measure the resulting transaction latency,
physical polling gaps, encoder responsiveness,
OLED responsiveness and queue latency.

Nonblocking networking primarily improves
application responsiveness and concurrency.

It does not necessarily reduce individual
network transaction latency.

After root-cause isolation, requalify existing
experimental networking defenses individually:

- Blocking/nonblocking socket modes.
- TCP send throttling.
- Readiness checks.
- Explicit garbage collection.
- Connection retention and retirement.
- Recovery policies.

Do not retain an experimental workaround
solely because it was introduced during
the Gremlin investigation.

Retain independently qualified improvements.

The objective is the simplest stable
networking architecture with the best
measured application responsiveness.

### 49.11 Current disposition

The full-application laboratory now provides
both reproducible failure and successful
reference workloads.

Cumulative G1D/G2 results:

- Sixteen runs.
- Four classic native TCP stalls.
- Ten GH23A failures.
- Two successful Picture Cycles.

GH23A and the classic TCP stall remain
independent failure classifications.

No BL experiment has yet been implemented
or executed.

No new production transport or recovery
policy is authorized by this checkpoint.

The next objective is identification of
the execution boundary or resource condition
that distinguishes successful and failing
TLS establishment.

---

## 50. Chapter 26 — Module initialization sensitivity

**Date:** December 16, 2026
**Platform:** Pico 2 W / CircuitPython 11.0.0 alpha
**Status:** Reproducible initialization-sensitive GH23A
**Primary experiment:** MI1
**Laboratory reference:** TRANSPORT_FAILURE_LAB.md, Section 29

### 50.1 Unexpected BL1 experimental result

The initial BL-series experiment introduced
a diagnostic BL1_SYNC_TCP toggle in websocket.py.

The objective was to investigate whether
cooperative execution boundaries between
TCP and TLS establishment contributed to
the observed transport failures.

However, successful G2C Picture Cycles occurred
with the diagnostic toggle both enabled
and disabled.

The experimental REPL invocation explicitly
imported websocket before importing the
Full Application Driver.

This introduced an additional variable:
module initialization order.

The successful results could not be attributed
specifically to synchronous TCP establishment.

Subsequent physical power-cycle experiments
with BL1 disabled produced both successful
and failing outcomes.

The failing outcome reproduced GH23A.

Further BL-series implementation was suspended
to isolate the initialization variable.

### 50.2 Historical TCP module observation

Earlier production investigations included
an observation that recopying tcp.py sometimes
appeared to restore normal operation.

At the time, this observation could not be
reliably separated from:

- Filesystem modification.
- Automatic interpreter reload.
- Python module reinitialization.
- Garbage collection.
- Allocation placement.
- Native networking resource cleanup.

The BL1 results renewed interest in this
historical observation.

A controlled experiment was designed to
change the initialization sequence without
recopying any source files.

### 50.3 MI1 — Minimal initialization intervention

MI1 explicitly imports the TCP module before
importing the Full Application Driver.

Experimental invocation:

    from clonker.net import tcp; from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Normal control invocation:

    from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

The G2C workload remains unchanged.

Both conditions retain:

- Full production application scheduling.
- Virtual GPIO and I2C.
- Extended initial idle execution.
- Four Custom Action encoder detents.
- One Picture Cycle.
- No Roku activity.
- No Denon activity.
- No room transitions.
- Ninety-second observation interval.

No early TCP connection is deliberately
established by the experimental invocation.

No transport algorithm is intentionally changed.

The experimental intervention is the explicit
early import of the TCP module.

### 50.4 Reproducible outcome reversal

| Run | Early TCP import | Result |
| --- | --- | --- |
| MI1 #1 | Yes | PASS |
| MI1 #2 | Yes | PASS |
| G2C control #1 | No | GH23A |
| MI1 #3 | Yes | PASS |
| G2C control #2 | No | GH23A |

All five runs produced their predicted outcomes.

All five used REPL reload.

No intervening physical power cycles or source
modifications occurred during the sequence.

All three MI1 runs successfully established
the pointer WSS connection and completed
all six pointer transmissions.

Both normal G2C controls failed during
pointer TLS establishment.

The repeated outcome reversals establish
a reproducible association between the
selected initialization sequence and GH23A
under the tested conditions.

This is substantially stronger evidence
than an isolated successful recovery.

It is not yet a reliability qualification.

### 50.5 Failure fingerprint consistency

Both normal G2C controls reproduced the
established GH23A failure fingerprint.

| Measurement | Control #1 | Control #2 |
| --- | --- | --- |
| Native exception | MemoryError | MemoryError |
| Failure stage | tls_wrap | tls_wrap |
| Failure duration | 48 ms | 49 ms |
| Free heap at failure | 94704 | 94672 |
| Raw poll flags | 4 | 4 |
| Remaining deadline | 9815 ms | 9817 ms |
| Failed command | DOWN | DOWN |

The SSAP Quick Settings transmission
succeeded in both cases.

The first pointer command was not transmitted.

The failures occurred before successful
pointer WebSocket establishment.

The failures were not generated by Clonker's
application deadline enforcement.

The failures were not classic ten-second
native TCP send stalls.

The consistent fingerprint indicates that
the control runs continue to exercise
the previously identified GH23A mechanism.

### 50.6 Total free heap is not sufficient

The three successful MI1 runs reported
the same application baseline free heap:

    137200 bytes

The two failing normal G2C controls reported:

    137360 bytes

The failing application environment therefore
reported 160 bytes more free Python heap
than the successful environment.

This weakens the hypothesis that GH23A
is caused simply by insufficient total
free Python heap.

It does not exclude memory-related causes.

Potential distinctions include:

- Allocation placement.
- Contiguous allocation availability.
- Heap fragmentation.
- Garbage collection timing.
- Native allocator state.
- TLS allocation requirements.
- Module dependency initialization.
- Python execution-stack context.

The reported free-heap measurements do not
describe the complete allocator state.

The largest available contiguous allocation
has not been measured.

The allocator responsible for the failing
TLS allocation has not yet been identified.

### 50.7 Reinterpretation of the idle-duration evidence

Section 49 established that shortening
the initial idle interval could change
a failing G2C workload into a successful
G2D workload.

MI1 now demonstrates that the original
extended G2C idle interval can be retained
while obtaining successful operation.

Extended initial idle execution is therefore
not sufficient by itself to produce GH23A.

The accumulated application execution during
that interval may interact with an earlier
initialization or allocation condition.

Potential mechanisms include:

- Temporary allocation accumulation.
- Garbage collection scheduling.
- Allocation topology established at startup.
- Different module dependency loading order.
- Native resource initialization differences.

These remain hypotheses.

The successful MI1 runs also demonstrate
that deliberately establishing an early
network connection is not necessary to
avoid GH23A under the tested conditions.

The earlier G2D observations remain valid.

Their causal interpretation must now
include initialization sensitivity.

### 50.8 Original standalone laboratory distinction

The original standalone adapter-isolation
tests demonstrated substantially better
transport reliability than the full
production application environment.

In this investigation, standalone refers
to the pre-FAD adapter-isolation tests,
including the F-series.

It does not refer to the Full Application
Driver merely because that driver is
invoked from the REPL.

The Full Application Driver executes the
production application scheduler with
virtualized physical hardware.

The original standalone laboratory uses
production transport and adapter modules
without the complete application environment.

The original standalone laboratory and
production application can therefore differ
in several important respects:

- Module initialization order.
- Dependency loading order.
- Persistent Python object population.
- Allocation placement.
- Garbage collection timing.
- Scheduler execution.
- Physical input and OLED processing.
- Diagnostic execution context.

Using identical transport source code
does not guarantee identical execution
or allocation context.

The successful MI1 intervention makes
module initialization order a particularly
important comparison.

The actual import sequences must be
established through source inspection.

Do not assume that the original standalone
laboratory naturally reproduces MI1 until
that relationship has been verified.

### 50.9 Reconsideration of persistent native failure state

Earlier production observations suggested
that the Pico could enter a persistent
failure condition requiring a physical
power cycle for recovery.

The controlled MI1 sequence demonstrates
that GH23A can be avoided following a
failing run without a physical power cycle.

It can also be reproduced again following
a successful run.

The outcome can be reversed through a
changed initialization sequence following
interpreter reload.

A persistent hardware failure condition
is therefore not necessary to explain
these particular GH23A observations.

This does not establish that interpreter
reload resets every native networking
resource.

It does not exclude persistent native
resource conditions in other scenarios.

It does not invalidate earlier production
recovery observations.

Different failure signatures may involve
different resource states or mechanisms.

### 50.10 Relationship to the classic Gremlin

The classic Gremlin remains characterized
by an approximately ten-second native
TCP send stall.

The MI1 sequence did not reproduce that
failure signature.

MI1 has demonstrated reproducible avoidance
of GH23A under the controlled G2C workload.

It has not demonstrated avoidance of the
classic Gremlin.

A common underlying initialization or
allocation mechanism remains possible.

That relationship is not established.

Future qualification must retain the
distinction between:

- GH22C execution-context-sensitive EINVAL.
- GH23A pointer TLS MemoryError.
- Classic native TCP send stall.
- Other transport and application failures.

The frozen G1D mixed workload remains
important because it previously reproduced
both GH23A and the classic Gremlin.

MI1 qualification against G1D is a
future experimental objective.

### 50.11 Revised hypothesis priorities

The current evidence supports prioritizing
the initialization and allocation investigation
before extending the BL-series.

Primary investigation:

    Module initialization and allocation context.

Secondary investigation:

    Accumulated application execution and
    garbage collection behavior.

Retained investigation:

    Cooperative transport execution boundaries.

Additional retained investigation:

    TLS context, session and native
    resource lifecycle.

The priority change does not establish
that any particular mechanism is responsible.

It reflects the relative strength of the
current experimental evidence.

The initialization intervention has now
produced repeated, controlled outcome
reversals without changing the workload.

The synchronous TCP intervention has not
yet been independently qualified.

### 50.12 CircuitPython source investigation

Inspect the CircuitPython source corresponding
to the actual laboratory firmware build.

Trace the implementation of:

1. Python module import and initialization.
2. Dependency loading and module caching.
3. Python object allocation during imports.
4. Garbage collection during initialization.
5. Python-managed heap allocation.
6. Native TLS context allocation.
7. Native TLS session allocation.
8. TLS handshake allocation.
9. Native allocator failure handling.
10. Translation of allocation failures
    into Python MemoryError.

Determine which allocation domains are
involved in the failing TLS operation.

Determine whether the TLS implementation
requires large contiguous allocations.

Determine whether module initialization
can influence the relevant allocator state.

Determine whether interpreter reload
reinitializes the relevant resources.

Distinguish verified source behavior from
general assumptions about MicroPython,
CircuitPython, desktop Python or mbedTLS.

The exact native allocation failure must
not be inferred solely from the Python
exception name.

### 50.13 Clonker initialization inventory

Compare the actual initialization sequences
of the following environments:

- Original standalone adapter-isolation lab.
- Normal Full Application Driver.
- MI1 Full Application Driver.
- Normal production application.

Identify the first import of tcp.py and
each relevant dependency.

Identify modules loaded before and after
the TCP module.

Identify persistent objects allocated
during module initialization.

Identify significant garbage collection
boundaries.

Identify any network resource creation
performed during module initialization.

Determine which differences are intrinsic
to the application and which are introduced
by the laboratory invocation.

This inventory should precede additional
broad architectural changes.

### 50.14 Subsequent MI-series experiments

Preserve MI1 as the current reference
initialization intervention.

Candidate experiments include:

- Early import of individual TCP dependencies.
- Alternative transport import sequences.
- Controlled garbage collection boundaries.
- Minimal allocation perturbations.
- Initialization-order comparison with
  the original standalone laboratory.
- MI1 after physical power cycling.
- MI1 with the frozen G1D workload.
- Production-equivalent initialization tests.

These are candidate experiments, not
approved implementation changes.

Select subsequent experiments based on
the source investigation.

Preserve one-variable-at-a-time comparisons.

Avoid broad preloading of transport modules
merely to obtain successful results.

The objective is to identify the responsible
mechanism rather than discover an unexplained
favorable memory arrangement.

### 50.15 BL-series disposition

Retain the diagnostic BL1_SYNC_TCP toggle.

Suspend further BL-series implementation
pending the initialization investigation.

Future BL comparisons must use identical
module import sequences for both the
experimental and control conditions.

Application-level synchronous execution
and native socket blocking mode remain
separate experimental variables.

The possible hybrid architecture described
in Section 49 remains a design option.

It is not an approved production direction.

No evidence currently establishes that
cooperative scheduling between TCP and TLS
establishment is the cause of GH23A.

### 50.16 Production disposition

Retain the independently qualified:

- Structured diagnostic architecture.
- Preallocated Dumb Queue.
- Optimized OLED implementation.
- Existing transport pacing policies.
- Existing bounded recovery policies.

Do not introduce a production early-import
workaround based solely on MI1.

Do not change production blocking policy.

Do not change production recovery policy.

Do not increase heap or stack reservations
without identifying the relevant allocation
or execution constraint.

After the underlying mechanism is understood,
requalify defensive settings and recovery
measures against the established failure
reproducers.

### 50.17 Investigation checkpoint

The controlled MI1 sequence produced
five predicted outcomes in five runs.

Three early-TCP-import runs passed.

Two normal G2C controls reproduced GH23A.

The extended initial idle interval remained
unchanged.

No early network connection was deliberately
established.

No intervening source modification or
physical power cycle was required.

The investigation has progressed from
reproducing the failure to reproducibly
influencing its occurrence through a
minimal initialization intervention.

The precise mechanism remains unresolved.

The classic Gremlin remains unresolved.

The next objective is to identify why
module initialization changes the outcome
of native TLS establishment.

**Initialization sensitivity established.**

**Root cause not yet established.**

**Find the mechanism, not merely the favorable arrangement.**

## 51. Chapter 27 — The Anatomy of the Gremlin

December 16, 2026.

### 51.1 Investigation objectives

Chapter 26 established reproducible GH23A outcome
reversals through early TCP module initialization.

Chapter 27 investigated whether the favorable
initialization condition could be extended,
disrupted and subsequently restored.

The objectives were:

- Compare actual Clonker module import sequences.
- Identify initialization dependencies.
- Isolate additional early module imports.
- Investigate sensitivity to ordinary Python
  memory allocations.
- Identify a minimal production design candidate.

Preserve the deployed laboratory firmware throughout
the controlled MI-series experiments.

### 51.2 Module initialization inventory

Source-level dependency traversal identified
different module initialization sequences in:

- Production application startup.
- Original standalone adapter-isolation laboratory.
- Normal Full Application Driver.
- Full Application Driver with MI1 initialization.

Normal production and FAD encounter tcp.py after
initialization of several diagnostic and system
modules through the application dependency chain.

MI1 moves TCP module initialization ahead of
the normal Clonker application dependency chain.

The tcp.py module directly imports only time
and errno.

Early TCP module import does not deliberately
establish network connections, create socket pools
or establish TLS contexts.

The original standalone adapter laboratory follows
a different dependency traversal, including a
different initialization context for tcp.py.

Module entry order is not equivalent to exact
allocation order.

Module parsing, compilation, dependency loading,
persistent object creation and temporary allocations
may all influence subsequent allocation conditions.

The independent boot_history.py implementation
was excluded from this investigation.

### 51.3 Experimental controls

Retain the existing G2C workload:

- Extended initial idle interval.
- Four final Custom Action encoder detents.
- One Den Picture Cycle.
- 90-second observation window.
- No Roku commands.
- No Denon commands.
- No room transitions.
- FR capture enabled.
- Serial rendering disabled.
- INFO severity.

Use a fresh PuTTY REPL interpreter for each run.

No intervening physical power cycles or deployed
laboratory source modifications were required
during the controlled comparison.

### 51.4 MI1 — Early TCP module initialization

REPL invocation:

    from clonker.net import tcp; from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Chapter 26 established three successful MI1 runs
and two failing normal G2C controls.

Chapter 27 added another successful MI1 run.

Cumulative MI1: four PASS in four runs.

Normal G2C controls: two GH23A in two runs.

MI1 remains the smallest repeatedly successful
initialization intervention.

### 51.5 MI2 — Early TCP and TLS initialization

REPL invocation:

    from clonker.net import tcp, tls; from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Both runs failed with GH23A during pointer TLS wrap.

| Measurement | Run 1 | Run 2 |
| --- | ---: | ---: |
| Initial free heap | 377344 | 377344 |
| Heap before main | 151408 | 151264 |
| Application baseline | 137056 | 137040 |
| Free heap at failure | 94384 | 94336 |
| TLS failure elapsed | 48 ms | 48 ms |
| Result | GH23A | GH23A |

SSAP successfully transmitted Quick Settings
before pointer establishment failed.

Moving additional transport modules earlier
does not necessarily improve reliability.

### 51.6 MI3 — Early TCP, TLS and WebSocket

REPL invocation:

    from clonker.net import tcp, tls, websocket; from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Both runs failed.

| Measurement | Run 1 | Run 2 |
| --- | ---: | ---: |
| Initial free heap | 308976 | 308976 |
| Heap before main | 151504 | 151504 |
| Application baseline | 137280 | 137280 |
| Failure stage | upgrade_send | tls_wrap |
| Final exception | ETIMEDOUT | MemoryError |

Run 1 reproduced the characteristic native TCP
send stall, including a 9998.26 ms maximum send
and approximately 22 seconds of TLS operation time.

Run 2 reproduced GH23A with 94544 bytes free
heap and a 49 ms TLS wrap failure.

Identical sampled startup heap measurements
did not predict which failure signature occurred.

Early WebSocket initialization is not selected
for production qualification.

### 51.7 MI4 — Early TCP and select initialization

REPL invocation:

    from clonker.net import tcp; import select; from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Both runs passed.

| Measurement | Run 1 | Run 2 |
| --- | ---: | ---: |
| Initial free heap | 380864 | 380864 |
| Heap before main | 151392 | 151392 |
| Application baseline | 137168 | 137168 |

Both runs completed all six pointer transmissions,
with one pointer connection and five reuses.

No native transport failures occurred.

Early select import alone, when added to MI1,
did not reproduce the MI2 failure condition.

The additional early TLS module initialization
therefore remains a relevant experimental variable.

### 51.8 MI5 — Retained Python allocation

REPL invocation:

    from clonker.net import tcp; import select; mi_pad = bytearray(3520); from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

The bytearray is deliberately retained throughout
application execution.

The allocation does not deliberately perform
network operations or initialize TLS resources.

Both runs failed.

| Measurement | Run 1 | Run 2 |
| --- | ---: | ---: |
| Initial free heap | 377392 | 377392 |
| Heap before main | 147872 | 147872 |
| Application baseline | 133648 | 133648 |
| Failure stage | upgrade_send | upgrade_send |
| Native TCP send | 9997.804 ms | 9997.804 ms |
| Failure elapsed | 11008 ms | 10183 ms |
| Final error code | 116 | -9984 |
| Raw poll flags | 4 | 5 |

The final exception in run 2 was:

    OSError(-9984, 'MBEDTLS_ERR_X509_CERT_VERIFY_FAILED')

Both runs exhibited the characteristic approximately
ten-second native TCP send stall.

The final exceptions differed and must not be
classified as identical ETIMEDOUT exceptions.

Compared with MI4, the application baseline free
heap decreased by exactly 3520 bytes.

An ordinary retained Python allocation was
sufficient to reverse the favorable observed
MI4 outcome in both MI5 runs.

This does not establish whether total available
memory, contiguous allocation availability,
allocation placement or another indirect effect
was responsible.

### 51.9 MI6 — Temporary allocation and reclamation

REPL invocation:

    from clonker.net import tcp; import select; mi_pad = bytearray(3520); del mi_pad; import gc; gc.collect(); from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

MI6 repeats the MI5 allocation, deletes its
reference and explicitly performs garbage
collection before importing FAD.

Result: PASS.

| Measurement | Result |
| --- | ---: |
| Initial free heap | 380832 |
| Heap before main | 151248 |
| Application baseline | 136896 |
| SSAP transmissions | 1 |
| Pointer transmissions | 6 |
| Pointer connection opens | 1 |
| Pointer connection reuses | 5 |
| Native transport failures | 0 |
| GPIO transitions | 18 of 18 |

Successful operation was restored after releasing
the additional allocation and performing GC.

The application baseline remained 272 bytes
below the successful MI4 baseline.

MI6 introduces an explicit garbage collection
operation and therefore does not independently
isolate allocation reclamation from GC timing
or subsequent allocation placement.

MI6 has one successful observation and has not
been independently replicated.

### 51.10 Cumulative controlled results

| Scenario | PASS | GH23A | TCP stall |
| --- | ---: | ---: | ---: |
| Normal G2C controls | 0 | 2 | 0 |
| MI1 | 4 | 0 | 0 |
| MI2 | 0 | 2 | 0 |
| MI3 | 0 | 1 | 1 |
| MI4 | 2 | 0 | 0 |
| MI5 | 0 | 0 | 2 |
| MI6 | 1 | 0 | 0 |
| Total | 7 | 5 | 3 |

Fifteen controlled runs.

These totals include the original Chapter 26
MI1 comparison and its two normal G2C controls.

Earlier G-series and standalone isolation
experiments are not included in these totals.

### 51.11 Interpretation

Established experimental observations:

- Early TCP module initialization repeatedly
  suppresses GH23A under G2C conditions.
- Early TLS initialization reverses the observed
  favorable MI1 outcome.
- Early select initialization does not reproduce
  the MI2 failure condition.
- A retained Python bytearray allocation can
  reproduce the characteristic native TCP stall.
- Releasing that allocation and performing GC
  restored successful operation in MI6.
- Identical sampled free heap measurements can
  accompany different native failure signatures.

The investigation now establishes sensitivity
to both module initialization and ordinary
Python allocation conditions.

The relationship extends beyond GH23A to the
characteristic classic TCP send stall.

However, a shared underlying mechanism has
not been established.

Do not infer that:

- Heap fragmentation has been proven.
- A particular contiguous allocation failed.
- Python heap exhaustion caused the TCP stall.
- A CircuitPython allocator defect is established.
- The certificate verification error is necessarily
  evidence of an actual certificate problem.
- GH23A and the classic Gremlin share one root cause.
- MI1 constitutes a permanent production fix.

### 51.12 CircuitPython source investigation

Continue examination of the installed CircuitPython
11.0.0 build dated December 8, 2026.

Relevant source areas:

- Python module loading and compilation.
- Persistent module and class object allocation.
- Garbage collection and allocation placement.
- Native allocation interfaces.
- mbedTLS allocation and error propagation.
- Native socket send and receive behavior.
- CYW43 and lwIP resource ownership.
- TLS context and encrypted socket lifetimes.

Determine the actual allocation domains involved
in TLS establishment and native networking.

Investigate the propagation of mbedTLS error
-9984 during pointer WebSocket upgrade.

Do not assume that Python gc.mem_free() measures
all native memory resources or the largest
available contiguous allocation.

### 51.13 Production design disposition

This section supersedes the prohibition on
production early-import qualification in
Section 50.16.

Select MI1 as the leading production candidate.

Design a minimal explicit early TCP module
import at the production startup boundary.

Preserve the normal dependency chain and all
existing transport implementations.

Do not introduce:

- Early TLS or WebSocket initialization.
- Artificial retained memory allocations.
- Additional explicit garbage collection.
- Changes to native socket blocking policy.
- Changes to reset or recovery policy.
- Changes to heap or PYSTACK reservations.

The production startup environment differs
from the laboratory REPL environment.

Successful translation of MI1 into production
must therefore be established experimentally.

Qualify under:

- Physical power-cycle startup.
- Supervisor reload.
- Extended idle periods.
- Repeated Den Picture Cycles.
- Sunroom activity followed by Den Picture Cycle.
- Normal Roku and Denon operation.
- Extended daily production use.

Preserve the frozen laboratory firmware and
existing G1D, G2C, G2D and MI-series references.

Suspend additional MI-series allocation
experiments and further BL-series implementation.

Production qualification and source-level
root-cause investigation may proceed independently.

### 51.14 Chapter 27 checkpoint

The investigation has progressed from failure
reproduction to controlled outcome reversal,
allocation-induced native TCP stalls and
successful operation following reclamation.

A minimal production initialization candidate
has been identified.

The underlying mechanism remains unresolved.

**Initialization sensitivity established.**

**Allocation sensitivity established.**

**Production qualification authorized.**

**Root cause not yet established.**

---

**Preserve the Monster. Isolate the Gremlin.**

**Minimum Viable Gremlin.**

**Identify the trigger. Understand the mechanism.
Recover only as necessary.**
