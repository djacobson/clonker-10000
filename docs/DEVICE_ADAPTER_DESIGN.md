# The Clonker 10000
## Device Adapter Design & Engineering Guidelines

> Encapsulate the complexity, not multiply it.

Clonker Designed by David Jacobson

---

## 1. Purpose

This document establishes the architectural boundaries, engineering
principles and reliability expectations for Clonker device adapters.

It complements ARCHITECTURE.md, which describes the overall system,
and FIRMWARE_NETWORK.md, which records networking implementation
details, experiments and runtime findings.

This document was introduced during Chapter 16 as the LG webOS
adapter became the primary engineering reference for future complex
device adapters.

## 2. Design Philosophy

A device adapter is a container for device-specific network transport,
protocol encoding, authentication, pairing, device timing, connection
management and associated protocol helpers.

Adapters encapsulate proprietary device behavior behind a common
execution and lifecycle contract.

Increasing device protocol complexity should not require increasing
complexity elsewhere in the Clonker.

The fundamental architecture remains:

**One Monster. One Dumb Queue™.**

Adapters must not introduce independent command execution queues,
Custom Action sequencing engines or physical control policies.

Keep implementations straightforward, measurable and maintainable.
Introduce shared abstractions only when demonstrated requirements
justify them.

## 3. Architectural Responsibilities

### 3.1 Dispatcher

`actions.py` owns shared command execution, sequencing, Custom
Actions, queue management and cancellation.

The dispatcher does not implement proprietary device protocols.

### 3.2 Device Adapter Router

`devices/device_adapters.py` acts as the device adapter router
and lifecycle coordinator.

Its responsibilities include:

- Resolving configured devices and commands.
- Selecting the appropriate device adapter.
- Coordinating adapter readiness and execution.
- Coordinating adapter polling and cancellation.
- Managing adapter lifecycle during configuration activation.
- Providing access to adapter-specific pairing capabilities.

The router should not absorb proprietary transport implementations
or device-specific protocol details.

### 3.3 Individual Device Adapters

Individual adapters own:

- Device-specific network transport.
- Protocol encoding and response interpretation.
- Authentication and session establishment.
- Proprietary pairing operations and pairing helpers.
- Device-specific timing requirements.
- Socket and TLS resource ownership.
- Connection reuse and expiration.
- Protocol-specific hold capabilities.
- Asynchronous response tracking, where required.
- Transport failure handling and recovery.
- Bounded, credential-safe diagnostics.

Outstanding response metadata is not an execution queue.

### 3.4 Physical Controls

Physical control behavior, button timing, hold recognition and
captured control ownership remain outside individual adapters.

Adapters implement the protocol capabilities necessary to support
those behaviors.

### 3.5 Configuration and Pairing

The configuration engine owns persistent device configuration
and credentials.

The CONFIG server and browser editor own generic pairing session
orchestration and user interaction.

Individual adapters own the proprietary pairing protocol.

Pairing must not implicitly save or activate a configuration.

## 4. Evolution of Device Complexity

The original Clonker device implementations benefited from relatively
straightforward local network protocols.

| Device | Transport | Characteristics |
|---|---|---|
| Roku | HTTP/ECP | Simple requests, native button holds |
| Denon | TCP | Text commands, persistent volume transport |
| Older LG webOS | WS/SSAP | Authenticated WebSocket communication |
| Newer LG webOS | WSS/SSAP | TLS, authentication, multiple connections |
| Future devices | Device dependent | Potentially encrypted and authenticated sessions |

The LG webOS adapter represents an important transition from
relatively simple network communication to complex network resource
management.

Its implementation exercises:

- TLS context creation and reuse.
- Certificate trust configuration.
- Authenticated persistent connections.
- Multiple concurrent sockets.
- WebSocket framing.
- Asynchronous response correlation.
- Temporary pairing sessions.
- Device-specific timing and deadlines.
- Recovery from partially established connections.

Future device adapters may require similar capabilities or additional
cryptographic and authentication mechanisms.

The LG adapter is therefore the primary candidate for establishing
validated complex-adapter engineering patterns.

This does not imply that every future adapter should inherit LG-specific
protocol behavior or implementation complexity.

## 5. Resource Ownership

Every acquired network resource must have an identifiable owner.

This includes raw sockets, encrypted socket wrappers, SSL contexts,
protocol sessions, receive buffers and temporary pairing resources.

Resource acquisition must account for partial initialization.

A connection that fails during establishment must be recoverable
without requiring successful completion of its initialization sequence.

Ownership transfers should be explicit.

Retiring an application reference does not necessarily establish
that all underlying native networking resources have been released.

Resource cleanup should not depend exclusively on eventual garbage
collection when explicit retirement is available.

## 6. Defensive Engineering

The following principles apply to all device adapters.

### 6.1 Cleanup Before Diagnostics

Diagnostics must never prevent resource cleanup.

Essential failure evidence may be captured before cleanup when
practical, but diagnostic failures must not bypass cleanup attempts.

Avoid unnecessary string construction, container creation and
other allocations during low-memory recovery.

### 6.2 Independent Resource Retirement

Failure to retire one resource must not prevent attempts to retire
other resources.

This is particularly important for adapters maintaining multiple
connections or partially initialized transport objects.

### 6.3 Preserve the Primary Failure

A secondary cleanup or diagnostic exception should not obscure
the original transport failure.

Cleanup failures should be recorded separately when practical.

### 6.4 No Uncertain Replay

A command that may have reached a device must not be automatically
replayed simply because its response was lost or its connection failed.

Failures must propagate through the established dispatcher contract.

### 6.5 Bounded Recovery

Recovery should avoid unbounded retries, indefinite waiting and
uncontrolled allocation.

Do not introduce autonomous recovery queues inside adapters.

## 7. Memory Efficiency

CircuitPython adapters operate within a constrained memory environment.

Normal operation should minimize unnecessary allocation and copying,
particularly along frequently executed command and polling paths.

Prefer:

- Bounded receive buffers.
- Reusable storage where practical.
- Minimal temporary object creation.
- Connection reuse when appropriate.
- Existing configuration and adapter caches.
- Bounded response metadata.
- Explicit retirement of unused resources.
- Inexpensive disabled instrumentation.

Avoid speculative optimization that complicates ownership or reduces
protocol correctness.

Garbage collection strategies must be supported by measurement.
Explicit collections should not be removed solely because they
appear theoretically unnecessary.

The configured initial GC heap size is an environmental baseline,
not a substitute for correct resource ownership.

## 8. Timing and Cooperative Execution

Adapters participate in the Clonker's shared cooperative execution
environment.

Normal maintenance and response polling should perform bounded work
and return promptly.

Connection establishment, TLS negotiation and transmission may
require bounded blocking operations where the runtime does not
provide practical cooperative alternatives.

An application deadline does not necessarily guarantee that a
native networking call will return within that deadline.

Distinguish intended application timing from observed runtime
behavior.

Document known blocking limitations and validate their practical
impact on physical control responsiveness.

### Transport Liveness and Application Activity

Transport liveness and application activity are distinct concepts.

Protocol maintenance traffic should not unintentionally extend
application-driven resource retention policies.

Adapters may encounter background protocol traffic such as:

- WebSocket PING and PONG frames.
- Heartbeat messages.
- Unsolicited device notifications.
- Subscription events.
- Protocol-level acknowledgments.

Required protocol maintenance must continue while a connection
remains active, but does not necessarily represent application use.

Connection retention policies should explicitly define which
activities renew resource lifetime.

Successful application commands, associated responses and
dependent connection activity may justify continued retention.

Protocol maintenance alone should not defeat an intended
application idle expiration policy.

Retention policies may differ by transport according to:

- Connection establishment cost.
- Authentication and TLS negotiation cost.
- Retained memory and native networking resources.
- Background polling overhead.
- Device-side connection lifetime.
- Observed reliability and recovery behavior.

Prefer simple, bounded retention policies supported by
measurement rather than speculative optimization.

The LG webOS WSS adapter illustrates this distinction:
automatic PONG responses maintain protocol compliance without
renewing the application idle window, while successful pointer
commands renew the lifetime of their dependent control connection.

Diagnostic counters should distinguish protocol maintenance
from application traffic without producing unnecessary event
history or interfering with protocol execution.

## 9. Authentication and Pairing

Credentials must remain under configuration ownership.

Adapters may retain credentials as required for active protocol
sessions, but must not independently persist them.

Temporary pairing sessions must have bounded lifetimes and explicit
cleanup paths.

Pairing helpers should integrate with the generic Clonker Assisted
Paste Utility™ architecture where appropriate.

Credentials and credential-bearing responses must not enter ordinary
logs or Flight Recorder diagnostics.

## 10. Holds and Repetition

Prefer native device hold and release capabilities when available
and experimentally verified.

When native capabilities are unavailable, application-managed
repetition must integrate with the existing physical control and
dispatcher architecture.

Preserve captured device ownership throughout a hold.

Avoid accumulating repeat backlogs or introducing adapter-local
execution queues.

## 11. Diagnostics

Diagnostics should support investigation without materially changing
the behavior being investigated.

Useful diagnostic categories include:

- Connection acquisition and retirement.
- Transport setup stages.
- Numeric network error codes.
- Operation duration.
- Memory before and after failure recovery.
- Outstanding response counts.
- Connection reuse and expiration.
- Cleanup failures.

Diagnostic storage must remain bounded.

Ordinary transport snapshots must not contain credentials.

Disabled diagnostic instrumentation should avoid unnecessary work
and allocation where practical.

## 12. Adapter Qualification

New adapters and significant transport changes should be evaluated
against normal operation and controlled failure conditions.

Qualification should consider:

- Successful connection establishment.
- Repeated connection reuse and retirement.
- Connection refusal and timeout.
- Partial initialization failure.
- Authentication rejection.
- TLS negotiation and certificate failures, where applicable.
- Interrupted or incomplete protocol responses.
- Device and room switching.
- Wi-Fi interruption and recovery.
- Memory endurance.
- Physical control responsiveness.
- Pairing cancellation and timeout.
- Existing adapter and dispatcher regression behavior.

Distinguish source-supported engineering conclusions from hypotheses
and experimentally validated behavior.

The Clonker Test Kitchen Sink™ provides a home for focused,
independent experiments before production integration.

## 13. CircuitPython Runtime Considerations

Complex adapters must account for the behavior of the underlying
CircuitPython networking implementation.

Relevant layers may include:

- CircuitPython socketpool.
- CircuitPython SSL bindings.
- mbedTLS and associated cryptographic services.
- lwIP.
- Wi-Fi hardware and firmware.
- Garbage collection and native resource allocation.

Runtime-specific defensive workarounds should be supported by source
analysis, controlled experiments or both.

Record detailed findings and version-specific limitations in
FIRMWARE_NETWORK.md.

Do not assume that Python-level memory recovery establishes complete
native networking resource recovery.

## 14. Generalization and Future Development

The LG webOS adapter provides an opportunity to establish engineering
patterns for future complex adapters.

Develop and validate those patterns within the existing architecture
before introducing shared transport frameworks.

Separate findings into:

- Universal adapter engineering principles.
- CircuitPython-specific runtime considerations.
- Device-specific protocol requirements.

Extract reusable implementation code when multiple adapters
demonstrate a genuine shared requirement.

Do not generalize merely in anticipation of future complexity.

---

**Less sleek. More CLONK.**
