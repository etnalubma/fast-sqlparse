# Python-owned successor objects with selective native acceleration

Status: accepted, 2026-11-04; implementation and final Linux acceptance
delivered through S15. The [S15 report](../successor-s15-acceptance.md) records
the final decision and evidence.
Issue #54 clarification, 2026-11-06: this ADR retains the accepted architecture
following Phase 0. Its original statement that production implementation was not
authorized reflects the status at that time; authorization was subsequently
recorded in #60 and #65.

The expanded sqlparse contract exposes mutable child lists, parent relationships,
Python class checks, retained token identity, and custom filters. We will initially
own attributed Python token classes and supporting components, preserving their
behavior in the `fast_sqlparse` namespace, and accelerate selected internal stages
only where compatibility experiments and end-to-end measurements justify it.

## Considered options

- **Continue delegating to upstream:** inexpensive API exposure, but insufficient
  ownership of an unmaintained dependency's grouping, formatting, and fallback
  behavior. Delegation may remain during transition, not at full successor release.
- **Rust-owned replacement tree and filters:** potentially more native computation,
  but Python identity, direct mutation, extension behavior, and conversion overhead
  create substantial compatibility uncertainty before benefit is demonstrated.
- **Owned Python object model with selected Rust stages:** chosen to establish
  broad maintainable compatibility first while reusing the native scanner and
  evidence infrastructure. It does not promise every operation will be faster.

## Consequences

Upstream and successor objects/configurations remain separate families; migration
includes custom-extension imports. When split switches to the owned lexer, it no
longer observes upstream lexer customization; the transition and configuration
migration must be documented. Full successor release removes the upstream runtime
dependency but retains a pinned development reference. Some supported
customizations may remain Python-only. A future Rust-owned tree requires new
evidence and an explicit architecture decision because changing the object model
can repeat significant compatibility work.

## Feasibility checkpoint clarification

The [issue #54 synthesis](../sqlparse-full-surface-assessment.md) recommends a
conditional go for staged ownership and independence, with no-go for shipping the
current reference-backed parsing prototype. Its seven-input matches use upstream
objects/grouping; input/customization mismatches, full-stream materialization and
higher measured memory prevent treating it as a production contract. Promising
exploratory timing does not establish owned-successor performance.

The first compatible successor may therefore use owned Python parsing and
formatting, retaining existing native split acceleration. A production bridge is
an optional later optimization outside that release's critical path. Compare it
against the owned baseline with compatible input/configuration routes, structural
and mutation observations, actual execution evidence, and end-to-end time/memory
before selecting an interface or shipping it. Retaining Python-owned objects does
not select a zero-copy/span interface or imply that Rust scanning removes Python
allocation costs. No Rust-owned tree redesign is approved.

The individually supported extension APIs, including direct grouping passes,
normal `NameAliasMixin` subclassing and `OutputFilter._process`, make preserved
Python class identity and behavior explicit. The foundation checkpoint verified
separate families and configuration while split still observed upstream state;
its results informed re-estimation and the continuation decision in #65.
The accepted 12–24 engineer-week compatibility/independence envelope is provisional,
with optional acceleration separately estimated. The assessment recommendation
did not itself authorize implementation or ticket publication; #60 and #65
recorded subsequent implementation decisions.

See the [specification](../sqlparse-successor-spec.md) and
[feasibility plan](../sqlparse-successor-plan.md) for contract and exit gates.
