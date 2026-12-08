Chapter 19 — Recovery Checkpoint

December 7, 2026

Established findings

* CircuitPython 10.3.1, Pico 2 W.
* FR67 captured five approximately 10-second native TCP stalls in the plain HTTP Config Server.
* FR68 confirmed a 10,004.03 ms native TCP send beneath TLS using TCPProxy.
* TLS is not a necessary condition for the Gremlin.
* Suspected native defect: lwip_tcp_send() in CircuitPython’s Raspberry Pi socketpool implementation contains an ERR_MEM retry loop with 50 ms delays and a 200-iteration limit.
* Exact native resource exhaustion mechanism remains unconfirmed.

E9.4 — The Naked Gremlin

firmware/tests/e9d_tcp_pressure.py

Latest successful standalone experiment:

* 53,022 send attempts.
* 18,696 successful one-byte sends.
* 34,326 retry responses.
* Three Baby Gremlin stalls of approximately 50.6 ms.
* Lenovo received exactly 18,696 bytes.
* No observed byte-count discrepancy.
* Approximately 363 KB free Python heap during the experiment.

Git history reviewed through commit 0acf32d.

Preserve E9.4 unchanged.

Working hypothesis

Native TCP segment and packet-buffer resources, rather than payload bandwidth or Python heap exhaustion, are the leading suspects. Aggregate activity across multiple sockets may contribute.

E9.5 — The Gremlin Tamer

New experimental file:
firmware/tests/e9e_tcp_send_throttle.py

Compare fixed and adaptive cooperative send pacing.

Agreed production component name: TCPSendThrottle.

Design requirements:

* Shared transmission admission policy.
* Transmission only; no receive or connection throttling.
* No blocking sleeps.
* No additional queue or poller.
* Independent of TCPProxy diagnostics.
* Preserve existing transport deadlines and recovery.
* Preserve Clonker responsiveness.
* Timing parameters must be experimentally justified.

Shared TCP architecture

* TCPConnector: connection establishment.
* TCPProxy: optional native socket diagnostics.
* TCPSendThrottle: proposed preventive transmission regulation.

Native TLS remains inside shared TLSStream for Den LG WSS. Raw TCP interception beneath TLS has already been demonstrated using TCPProxy. Throttle integration must preserve TLS retry semantics.

Resume point

Initial simulated-clock TCPSendThrottle prototype supplied in conversation. Push and qualification not yet confirmed.

Next: qualify prototype, compare pacing policies, and determine appropriate shared transport integration.

No production throttle changes made yet.






TCPSendThrottle — Selective Participation

TCPSendThrottle must be optional and selectable by transports, potentially at the operation level.

Do not impose universal throttling.

Preserve the existing responsiveness of Denon persistent TCP volume and Roku persistent HTTP volume unless experimental evidence demonstrates a need for protection.

Prioritize qualification with LG WSS and the Config HTTP Server, where native TCP stalls have been confirmed.

Investigate generic HTTP commands and Roku navigation separately.

Maintain a shared throttle mechanism, independent TCPProxy diagnostics, and selective participation.

Existing adapter-specific adaptive pacing remains unchanged.

The objective is targeted prevention of native TCP stalls with minimal impact on otherwise reliable, latency-sensitive operations.
