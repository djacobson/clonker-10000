# Custom Makers — Design Philosophy

*Architectural reflections and future directions · December 2026*

## Purpose

Custom Makers projects explore the intersection of physical controls, embedded computing and network-connected devices. The goal is to build useful, responsive, reliable products whose operation is intuitive even when their implementation is not.

This document captures engineering principles and lessons from the development of the Clonker 10000, discussions about the Twinkler, and consideration of future products. It is a living philosophy, not a specification, roadmap or commitment to a particular architecture.

## 1. Keep the product simple. Contain the complexity.

The [Clonker 10000](https://github.com/djacobson/clonker-10000) is a simple product operating in a complicated ecosystem. Its purpose is to translate a small, well-defined vocabulary of physical controls into equivalent actions on network-connected equipment.

Volume, mute, power, navigation, playback and other Fundamental Actions represent human intentions. They should remain independent of manufacturer protocols, authentication mechanisms and transport implementations. Recipes and Custom Actions extend this vocabulary without requiring the product to become a general-purpose automation platform.

A modern universal remote has exchanged a database of infrared codes for an ecosystem of independently designed network services. A HOME command might be an HTTP request on one device and an authenticated WebSocket message on another. The human intention remains the same.

Distinguish three kinds of complexity:

| Complexity | Examples |
| --- | --- |
| Inherent product complexity | Physical controls, room selection, recipes and Custom Actions. |
| Inherited integration complexity | Manufacturer-specific protocols, pairing, authentication, timing and recovery behavior. |
| Accidental platform complexity | Resource exhaustion, runtime limitations and workarounds that contribute no direct product capability. |

Adding support for more manufacturers can increase engineering complexity dramatically without making the product itself more complicated. Keep that complexity behind stable abstraction boundaries. Avoid allowing the requirements of one manufacturer to redefine the product's fundamental vocabulary.

## 2. Physical controls must earn their intelligence

A physical control should feel like a physical control. A volume knob should respond promptly, reverse direction naturally and stop when the user stops turning it. A button should behave predictably. The user should not have to understand the underlying network protocol.

Responsiveness is not the same as hard real-time computing. A network remote generally needs low and consistent latency, not guaranteed microsecond deadlines. Wi-Fi and the target equipment impose timing constraints that even a real-time operating system cannot eliminate.

Measure perceived responsiveness as well as transport performance. Avoid unnecessary queues, communication hops and processing delays. Do not confuse architectural sophistication with a better user experience.

**A volume detent has no business taking an international sightseeing tour.**

## 3. Choose the platform for the responsibility

No single computing platform is inherently right for every Custom Makers product.

| Platform | Principal appeal | Principal trade-off |
| --- | --- | --- |
| CircuitPython | Accessible Python development, hardware APIs and rapid iteration | Constrained runtime resources and networking facilities |
| MicroPython | Python with greater embedded programming control | Different APIs, integration work and platform-specific behavior |
| FreeRTOS with a native SDK | Predictable scheduling, low-power potential and low-level control | More responsibility for integrating the application and its supporting services |
| Linux with CPython | Mature networking, process isolation, service recovery and a broad software ecosystem | Greater power, memory, storage and startup requirements |

FreeRTOS is primarily a real-time kernel, not a miniature Linux distribution. A vendor SDK such as ESP-IDF can provide a much broader environment around it. Linux provides a full operating system and can relieve an application of considerable infrastructure responsibility.

A microcontroller remains an attractive choice when the product is battery-powered, starts instantly and has a bounded set of responsibilities. Linux becomes attractive when complex networking, multiple protocols, service isolation and recoverability dominate the engineering effort.

Do not migrate platforms merely because a more powerful one exists. Establish the actual limitation, investigate it and weigh the cost of working around it against the cost of migration. A single unresolved defect is not proof that an entire platform is unsuitable.

The Clonker's socket reliability investigation is an example: reproduce the defect independently, distinguish symptoms from root causes, and evaluate alternatives against evidence rather than frustration.

## 4. Self-contained products have genuine value

A self-contained controller is attractive because it can be installed, operated and understood as one product. It requires no companion server, no additional appliance and potentially no external account.

The current Clonker embodies this approach: physical controls, configuration, dispatching, recipes, device adapters and networking reside on the handheld controller.

This simplicity of deployment is a legitimate product virtue. It should not be discarded casually just because a distributed architecture is technically attractive.

## 5. A base station is an architectural option, not an obligation

A permanently powered local service could assume responsibilities that are awkward for a battery-powered controller:

- Complex device protocols, authentication and TLS.
- Persistent connections and shared device state.
- Recipes, automation and coordinated actions.
- Configuration, diagnostics and software updates.
- Reusable integrations for multiple physical controllers.

A handheld could then become a lightweight client speaking a small, well-defined application protocol. It might not even need to know which manufacturer produced the target equipment.

This can improve battery endurance and reduce handheld complexity, especially if a low-power radio protocol is appropriate. These benefits depend on implementation and must be measured.

However, distribution does not eliminate complexity. It introduces discovery, pairing, authentication, protocol compatibility, reconnect behavior, duplicate-command handling and another potential point of failure. It also creates installation and support obligations.

A base station is most compelling when several products can share its capabilities, or when a particular integration is genuinely better hosted elsewhere.

## 6. Direct when practical. Delegate when beneficial. Cloud only when necessary.

A distributed architecture need not be all-or-nothing. A controller could support three execution paths:

| Path | Illustrative use |
| --- | --- |
| Direct: controller → device | Latency-sensitive volume, mute and navigation |
| Delegated: controller → local service → device | Complex authenticated protocols or coordinated multi-device actions |
| External: controller or service → cloud | Capabilities that inherently require an internet service |

Choose execution paths deliberately, preferably through explicit configuration rather than elaborate automatic routing. Preserve clear ownership of command ordering and device state; competing queues or simultaneous controllers can introduce new failure modes.

A base station does not imply cloud dependency. Local operations should remain local whenever practical. Performance-critical controls should not be routed through the internet merely because the infrastructure exists.

## 7. Graceful degradation is a product requirement

Lutron's lighting products illustrate an important principle: smart capabilities should enhance a physical product, not undermine its fundamental usefulness. A physical wall switch should still operate its load when supporting network infrastructure is unavailable.

For future Custom Makers products, identify essential functions and their minimum dependencies. Where practical, a base station failure should remove only the capabilities that depend on it. A cloud outage should not prevent an inherently local operation.

A Wi-Fi remote cannot directly control network equipment if the necessary local network is unavailable. Graceful degradation means minimizing avoidable dependencies, not promising independence from essential ones.

A smart product should earn its complexity.

## 8. Build a service, not another home server business

A hypothetical Custom Makers service could support a family of controllers without becoming a general-purpose home automation platform.

Separate the software from its deployment:

- **Development:** an existing Linux machine, such as a Raspberry Pi 4 home server.
- **Dedicated appliance:** a small, permanently powered device, potentially a Pi Zero 2 W in a compact enclosure.
- **Software-only distribution:** a package or container installed on an existing compatible server.

The same application could potentially support all three. Develop the service first; validate its resource requirements before choosing appliance hardware.

A dedicated appliance should not require routine Linux administration. Automatic startup, recovery, secure provisioning, updates and accessible diagnostics would be part of making it a usable product. These are real engineering and support costs, not incidental packaging details.

There is no obligation to manufacture or maintain somebody else's home server. A narrow service supporting one or two products may be entirely sufficient.

## 9. Integrate with established ecosystems without surrendering product identity

Home Assistant is a valuable existing ecosystem with a broad collection of device integrations and automation capabilities. A future Custom Makers service could use it as a foundation, integrate with it as an optional peer, or operate independently.

An optional peer integration is particularly appealing when Custom Makers needs direct control over latency-sensitive execution paths while benefiting from Home Assistant's broader capabilities elsewhere. This is a candidate architecture, not a settled decision; actual performance and maintenance costs should guide the choice.

Similarly, a private application vocabulary does not require inventing a private transport protocol. HTTP, WebSockets or MQTT may be appropriate. Evaluate latency, ordering, authentication, reconnect behavior and stale-command handling before choosing.

Do not reinvent a general-purpose platform merely to support a few well-defined products.

## 10. Learn from software that endures

[Network UPS Tools (NUT)](https://networkupstools.org/) is an especially relevant example. Originating in 1996 on BSD/OS, it evolved into a system of hardware-specific drivers, a common network service and independent clients. Its protocol is documented in [RFC 9271](https://www.rfc-editor.org/rfc/rfc9271.html).

Decades later, the same architectural model accommodates tiny Linux computers attached to UPSs, monitoring equipment over USB and making its status available across a local network. The original developers did not need to anticipate that hardware for their architecture to remain useful.

The lessons are straightforward: isolate hardware-specific complexity, establish stable interfaces, keep clients independent of implementation details, and retain a clear product purpose. Longevity is not necessarily achieved by expanding scope. It can come from solving a well-defined problem consistently and adapting the implementation as technology changes.

## 11. Preserve architectural boundaries as products evolve

The Clonker's Fundamental Actions, device adapters, shared transports, dispatcher, Dumb Queue™, recipes and diagnostics provide useful separation of concerns. Those boundaries can remain valuable whether an implementation runs on a microcontroller, Linux or a combination of both.

Prefer shared mechanisms where they genuinely simplify implementations. Preserve device-specific behavior where manufacturers differ. Do not force all devices into a uniform transport or pacing model merely for architectural symmetry.

Avoid premature abstractions for hypothetical future platforms. Preserve the useful design concepts without assuming that every existing implementation detail must survive a migration.

## Closing principles

- Keep the product simple; contain the complexity.
- Protect the meaning of Fundamental Actions from implementation details.
- Favor responsiveness, reliability and recoverability over unnecessary sophistication.
- Direct when practical. Delegate when beneficial. Cloud only when necessary.
- Make supporting infrastructure additive wherever practical.
- Choose computing platforms according to their actual responsibilities.
- Measure before optimizing, reproduce before diagnosing, and establish evidence before migrating.
- Build narrowly focused products that can remain useful for years.

These principles are intended to guide future design discussions, not constrain experimentation. The best architecture is the one that serves the product and its users without creating unnecessary obligations for either its owner or its maker.
