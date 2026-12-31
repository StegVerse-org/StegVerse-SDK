**Use StegVerse governance in any GitHub repository:** the customer job calls `.github/workflows/governance-gate.yml` in StegVerse-org/StegVerse-SDK. Commit `ba5bbf42eabec6a6ae3b0efdff7c683967a79083` is the pre-#534 workflow and checker: that workflow's `sdk_ref` default is moving `main`, its actions are pinned to tags such as `@v4`, and that checker emits `PASS` and passes an empty bundle glob. Do not adopt that commit for the behavior described in [docs/GITHUB_GOVERNANCE_QUICKSTART.md](docs/GITHUB_GOVERNANCE_QUICKSTART.md). `sdk_ref` defaults to empty, which checks out `job.workflow_sha`, the exact commit the caller pinned in `uses:`, so the checker always comes from the same commit as the workflow. The `uses:` pin names this behavior only once #534 is on main (admitted through TVC#519 MERGE_ADMITTED_PULL_REQUEST); a docs follow-up then replaces `<534-merge-commit>` with that merge commit. The check reads customer-supplied portable governance bundles and writes a verification report.

**Cost-derived pricing:** `stegverse/tier_pricing.py` prices paid tiers from the versioned cost-component registry (`stegverse/cost_registry.py`) under the owner invariant `C_pricing = max(C_estimated, C_authentically_observed)`. No price is presumed; see [docs/TIER_PRICING.md](docs/TIER_PRICING.md).

## SDK public wiki observer maintenance (2026-09-27)

Existing [issue #361](https://github.com/StegVerse-org/StegVerse-SDK/issues/361) corrects case-specific public origins while retaining SDK-origin and destination-marker checks. [Current evidence and completion criteria](docs/SDK_PUBLIC_DEVELOPER_WIKI_MIRROR_HANDOFF.md) distinguish public observation from sovereign runtime execution.

# StegVerse SDK

## System division

StegGovernance governs the data carried by a manifest. The manifest states the route; InTr transfers it between Organizations. StegCore applies established governance rules and records the application. Each receiving Organization admits at ingress under its own established rules. Matched receipts in both Organizations evidence inter-Org continuity.

Read the owner's complete [system-division statement](docs/SYSTEM_DIVISION.md) and the [release-identity operating check](docs/PRODUCTION_RELEASE_SETS.md#identifying-the-sdk-of-record). Tags and published releases identify the SDK of record. Branch recency and a pending release candidate do not establish a released SDK.

## Worker-cost evidence qualification (source-only candidate, 2026-09-26)

`stegverse.worker_cost_evidence.qualify_worker_cost` validates a six-component cost evidence declaration: provider, sandbox, resident node, GitHub Actions, governance, and custody. Each component requires a nonnegative minor-unit amount, currency, MEASURED classification, and an original evidence SHA-256 reference. Missing or malformed components fail closed. Even a complete source declaration remains **not independently verified**, has no promoted measured total, and grants no benchmark or runtime authority. Independent retrieval and verification of original evidence must precede any economic claim. Focused adversarial tests live in `tests/test_worker_cost_evidence.py`. This candidate is separate from the existing four-case local cost/lifetime demonstration and from canonical task registration.


## Generic evaluator source-observation preflight (SDK 1.4 development, NOT released)

The optional provider-neutral `stegverse.source-observation.v1` profile distinguishes client-measured no-invocation intervals from actual provider-returned text, completed empty response, ellipsis, API error, timeout and unknown completion. Its local validator refuses an apparent model response during a no-request interval and preserves event ordering. The same generic Manifest Builder then validates and packages the unchanged source packet under a separately chosen installed processing route; the receiving Organization applies its ingress rules. The validator does not authenticate the provider or grant governance authority.

```bash
python -m stegverse.source_observation --input inspection/examples/source-observation-synthetic-hold.json
stegverse manifest build --input inspection/examples/source-observation-synthetic-hold.json --processor-request inspection/examples/source-observation-synthetic-diagnostic-request.json --source-framework synthetic_external_evaluator --source-output-id synthetic-hold-demo-001 --process ecosystem_diagnostic --return-depth full-trace --output /tmp/hold-manifest.json
```

The supplied fixture is synthetic and the resulting preflight is source-only. Authentic evaluator results still require actual source-native evidence, the installed execution route's real disposition and any declared custody, replay, Publisher or far-side transitions. See `docs/GENERIC_SOURCE_OBSERVATION_PREFLIGHT.md`. This development capability is **not part of the frozen SDK 1.3.0 release candidate**.


> **SDK 1.3.0 release candidate.** The candidate adds generic manifested concurrent purpose-bound worker groups and has passed the four-stage manifest-only experiment. Muhammad/HGAI references in this repository are hypothetical ecosystem examples of the generic Governance Reference Graph; they are not claims of an implemented HGAI integration.


The StegVerse SDK is a public governance experiment and validation environment for StegGate-style admissibility, AdmittedCode receipt verification, LLM/agent outputs, governed submissions, replay, reconstruction, and inspectable request/receipt boundaries.

A request, manifest, model output, validation result, receipt, or receipt locator does **not** become execution authority merely because it validates.

## Canonical complete-manifest SOUTH lifecycle

For machine-to-machine and evaluator-facing communication, a processing result is not automatically the terminal communication state. A **complete communication manifest** binds the original initiating request/entity, any required Publisher presentation/evidence stage, the final StegVerse-side egress transition surface, the Interlock/InTr egress, and the required far-side transition. The complete governed communication direction toward ecosystem egress is referred to as **SOUTH**.

```text
manifest-selected processing
-> canonical custody / replay / reconstruction as declared
-> Publisher presentation/evidence stage when required
-> SDK binds Publisher/result output to the original initiating request/entity
-> final StegVerse-side egress transition surface
-> Interlock/InTr egress
-> far-side Interlock/InTr transition
-> terminal communication state
```

For an external-framework path whose protocol translation is owned by `StegVerse-org/LLM-adapter`, the LLM Adapter is the **final StegVerse-side state transition** before Interlock/InTr egress. It may translate the SDK result into the framework-native protocol, but it may not change evidence semantics, become evidence authority, select processing retroactively, or claim the terminal far-side transition. The complete communication is terminal only after the corresponding far-side Interlock/InTr transition is observed.

New builder-generated manifests include a machine-readable `completion` block for this lifecycle. Legacy v1 manifests that omit `completion` remain structurally valid for backward compatibility, but they are explicitly **not** classified as complete communication manifests merely because processing returned a result.

Publisher is therefore part of the complete manifest when the request requires presentation/evaluator evidence, just as the final egress transition is part of the complete manifest. Publisher renders authentic retained evidence; it does not become governance, transition, credential, processor-selection, or evidence authority. InTr is the transfer protocol between Organizations; Organizations admit at ingress under their own established rules. TV/TVC remains credential authority where credentials are required.

## Open testing and governed interoperability

StegVerse is meant to be inspected, challenged, and used by people and independent systems. Anyone may use the SDK, exercise the published governance lanes, inspect the governing principles and evidence, and reach their own conclusions.

If StegVerse or the StegVerse SDK materially helps validate, augment, or improve another system, attribution is welcome but is not a condition of access. That does not change the purpose of StegVerse: to remain as transparent, inspectable, and open to independent use as possible.

Independent systems may also connect through governed interlocks that preserve each system's authority while allowing explicitly admitted evidence and state transitions to cross the boundary. Such a connection may help the external system, StegVerse, or both. Openness and interoperability do not grant execution authority; every consequential transition remains governed.

### Generic manifested-data processing contract

The SDK is also a machine-to-machine processing boundary for external frameworks. An external framework may submit its **own manifested data, whatever the source-native class**, declare the StegVerse processing capability it wants, bind that capability request to an installed runtime route, and choose how much of the resulting user-disclosable processing/state-transition evidence is returned.

```text
external framework
-> source-native manifested data
-> stegverse.ingress-manifest.v1
-> caller-facing processing capability
-> declared installed runtime route
-> processor-specific evaluation
-> organization-ledger transition receipt (Master Records records the released batch receipt downstream, non-gating)
-> caller-selected artifact projection
-> returned artifact + manifest_receipt_id
```

The submitted data class, processing capability, runtime route, authority, returned artifact depth, and custody are separate dimensions. A relational-state object, scientific observation, financial event, agent output, device event, legal artifact, image-derived observation, or another manifested class remains the source framework's object.

```text
payload class != processing capability
processing capability != runtime route
processing selection != authority
route selection != authority
graph representation != authority
hierarchy != authority
graph composition != authority
unknown graph relation != authority
caller projection != canonical custody
```

New manifests declare caller-facing intent with `processing.capability` and bind it to `processing.route_id`. Runtime mechanics remain under `extensions.stegverse_route`. Existing v1 governance manifests that omit `processing` remain backward-compatible only for `stegverse.route.canonical-governed.v1`; future/non-governance processors must declare their processing capability explicitly.

Selecting governance does **not** redefine the payload as a StegVerse-native action. For governance, `candidate` is the separate governance proposition being evaluated in relation to the manifested data, while the complete governance state is carried under `extensions.stegverse_governance_request`. Governance fields are conditional on governance processing rather than globally required by the universal envelope. Missing processor evidence is not invented.

An inline payload is bound with `payload_sha256`. A commitment-only payload must declare `payload_commitment_profile`; the currently published independent-verification profile is `sha256` with a 64-character lowercase hexadecimal commitment.

Caller-facing artifact depth is controlled with `return_projection` while canonical custody remains unchanged:

| Requested artifact depth | Projection |
|---|---|
| Governance artifact only | `SELECTED` governance/result transition classes |
| Governance + selected transition result | `SELECTED` governance plus requested transition/result classes |
| Full user-disclosable state-transition artifact | `ALL` |

`NONE` is a minimal/locator return, not the governance-artifact-only mode. It does not suppress the organization-ledger record or any downstream Master Records batch receipt, or erase transitions.

Machine-readable ingress schema, processor-generic validator, full semantics, and an external-framework example:

```text
schemas/stegverse.ingress-manifest.v1.schema.json
stegverse/manifest_contract.py
docs/GENERIC_MANIFEST_PROCESSING_CONTRACT.md
inspection/examples/external-framework-generic-manifest.json
```

Structural manifest validity does not imply that a processor or route is installed. Executable routing separately resolves the declared route and processor binding and fails closed for unsupported, incomplete, conflicting, or unavailable routes. The currently installed 0B processing capability is `governance` on `stegverse.route.canonical-governed.v1`.

### Generic state-transition evidence

Inter-Entity state changes can be represented without creating a new ingress-manifest class. `stegverse.state-transition-evidence.v1` attaches under `extensions.stegverse_state_transition` and records transition identity, prior/new state references, known applicable predicates, ambiguity, and discovered unknowns. The evidence profile is provider-neutral and non-authorizing; it does not itself execute a probe, admit a transition, materialize a WorkSpace, or grant runtime authority.

Readiness is derived fail-closed. An unresolved applicable predicate, unknown predicate applicability, open ambiguity, or open discovered unknown forces `PROBE_REQUIRED`. `READY` is only derivable when every represented applicable predicate is satisfied and every recorded ambiguity/discovered unknown is resolved. A caller claim that contradicts the derived readiness is rejected. Genuinely unknown unknowns cannot be enforced before discovery; after discovery they become known state and must be resolved before later READY classification.

```python
from stegverse.state_transition_evidence import attach_state_transition_evidence

manifest = attach_state_transition_evidence(
    manifest,
    {
        "profile": "stegverse.state-transition-evidence.v1",
        "transition_id": "workspace-transition-002",
        "state_domain": "external_document_projection",
        "prior_state_ref": "sha256:before",
        "new_state_ref": "sha256:after",
        "change_type": "LIVE_EDIT",
        "applicable_predicates": [
            {
                "predicate_id": "session_admitted",
                "applicability": "APPLICABLE",
                "evidence_status": "SATISFIED",
            }
        ],
        "ambiguities": [],
        "discovered_unknowns": [],
    },
)
```

The outer object remains `stegverse.ingress-manifest.v1`, so caller identity or provider choice does not create a bespoke manifest class. Source/CI validation of this evidence profile must not be promoted into a claim that Interlock/InTr, a provider, MIR, Master Records, or an ephemeral WorkSpace actually executed the represented transition.

### Shared Docs multiparty freeze

Shared Docs now has a provider-neutral revision-freeze state model. Each eligible reviewer freezes the exact revision and SHA-256 content digest they reviewed. The default policy is `ALL_ELIGIBLE`: one reviewer's freeze produces `PARTIALLY_FROZEN`; the revision becomes collectively `FROZEN` only when every eligible reviewer has frozen that same revision, digest, review epoch, and policy.

A frozen revision is immutable provenance. Editing the logical document never rewrites that frozen revision. Instead, the edit creates a successor revision, preserves the prior frozen receipts, and resets the current revision to `REVIEW_OPEN` with no inherited reviewer acceptance. Changing the eligible-reviewer set or freeze policy likewise requires a new review epoch/revision.

```text
reviewer freeze != edit authority
individual freeze != collective freeze
collective freeze != governance authority
content change != inherited acceptance
frozen revision N + edit -> frozen provenance N + REVIEW_OPEN revision N+1
```

Lifecycle status should be projected as metadata rather than embedded in the reviewed content bytes; otherwise changing a visible status line is itself a content mutation and correctly requires a new review revision.

Implementation and tests:

```text
stegverse/shared_docs_freeze.py
tests/test_shared_docs_freeze.py
docs/SHARED_DOCS_MULTIPARTY_FREEZE_MIRROR_HANDOFF.md
```

The state model is coordination/provenance only. Provider mutations still require the applicable provider/TVC authority, governed transitions still require Interlock/InTr where applicable, and Master Records reconstruction does not make Master Records a reviewer or editor.

### Manifest Builder

Most users and external frameworks do not need to hand-author `stegverse.ingress-manifest.v1`. The SDK Manifest Builder constructs the canonical manifest from three user-facing choices: source-native data, the installed processing class, and the desired return depth. Processor-specific evidence is still supplied explicitly; the builder never invents missing governance facts.

Python API:

```python
from stegverse.manifest_builder import build_manifest

manifest = build_manifest(
    data=source_native_object,
    data_class="elan.relational-state.v1",
    source_framework="ELAN",
    source_output_id="elan-boundary-001",
    process="governance",
    processor_request=complete_governance_request,
    return_depth="result+evidence",
)
```

Primary CLI:

```bash
stegverse manifest build \
  --input source.json \
  --governance-request governance-request.json \
  --source-framework ELAN \
  --source-output-id elan-boundary-001 \
  --data-class elan.relational-state.v1 \
  --return-depth result+evidence \
  --output elan-boundary-manifest.json
```

Return-depth aliases map deterministically to the canonical projection contract:

| Builder return depth | Canonical projection |
|---|---|
| `result-only` | `SELECTED` governance evidence |
| `result+evidence` | `SELECTED` governance plus relevant transition/custody evidence |
| `full-trace` | `ALL` user-disclosable transition evidence |
| `locator-only` | `NONE` transition-detail projection |

The resulting file is submission-ready for the existing 0B route:

```bash
stegverse governance --select 0B --manifest elan-boundary-manifest.json
```

Builder construction and validation are not governance decisions and grant no authority. Source semantic custody remains external, while the Organization's ledger record (and any downstream Master Records batch receipt) remains independent of the caller-facing return depth.

## 90-second start

```bash
git clone https://github.com/StegVerse-org/StegVerse-SDK.git
cd StegVerse-SDK
python -m pip install -e ".[dev]"
stegverse governance
```

Canonical human-facing navigation:

| Option | Meaning |
|---|---|
| `000` | Optional worked transparency/demo sequence |
| `00` | Optional return/explanation preferences |
| `0` | Ordinary governed submission |
| `1` | Replay by `manifest_receipt_id` |
| `2` | Reconstruction by `manifest_receipt_id` |

Direct help is also available:

```bash
stegverse governance --select 000
stegverse governance --select 00
stegverse governance --select 0
stegverse governance --select 0A
stegverse governance --select 0B
stegverse governance --select 1
stegverse governance --select 2
stegverse manifest build --help
```

### Pull up the evaluator contract from the console

An evaluator does not need to browse the repository or ask a StegVerse developer for the accepted testing contract. The installed SDK exposes it directly:

```bash
stegverse contract             # summary, supported capabilities, evidence classes, submission commands
stegverse contract --schema    # machine-readable public-inspection JSON Schema
stegverse contract --example   # ready-to-edit evaluator request JSON
stegverse contract --all       # summary + schema + example
```

The same commands are available through `python -m stegverse contract ...`.

An evaluator may author the resulting JSON anywhere, by hand or programmatically, and submit it with:

```bash
stegverse governance --select 0A --input my-test.json
```

or directly through the canonical runtime:

```bash
python -m stegverse.public_inspection_runtime run my-test.json --records-db ./my-run-record.db
```

A caller that already has a preformatted `stegverse.ingress-manifest.v1` can submit that manifest through the same primary governance console:

```bash
stegverse governance --select 0B --manifest my-manifest.json
```

The credential-free module entry `python -m stegverse.governance_ingress_cli` serves option `000` only; it refuses `0B` and points back to the console command above, because it did not qualify readiness or converge on the canonical manifest entrypoint.

`000` and `00` are optional human/LLM transparency surfaces. Option `0A` manifests raw/user request data through the SDK. Option `0B` first validates the processor-generic ingress envelope, then resolves the declared installed route and processor binding. The currently installed 0B binding is governance, which additionally requires and verifies the governance request and candidate identity before delegating to the canonical sovereign runtime. Invalid, incomplete, conflicting, unsupported, or unavailable processor/route requests fail closed rather than being converted by invented semantics.

## Run the canonical governed TEST locally

The public inspection runtime is sovereign/local by default. It uses the canonical pinned Core-Lite and StegCore/StegGate implementations, plus the SDK-internal local run record (`stegverse.local_run_record`; non-authoritative, not Master Records authority or custody), and does **not** require Render, Vercel, GitHub Actions, or another hosted runtime.

Install the pinned governed-test dependencies:

```bash
python -m pip install -e ".[dev,governed-test]"
```

Then run a governed test request:

```bash
python -m stegverse.public_inspection_runtime run \
  inspection/examples/governed-test-request.json \
  --records-db ./my-run-record.db
```

The local run record is written only at the location you pass with `--records-db` (the older `--custody-db` spelling is still accepted); there is no default location.

A successful run returns a canonical governance state, one continuous transaction identity, manifested-route receipts, a `manifest_receipt_id`, verified StegCore receipt-chain status, and `master_records_organization_record_status: RECORDED`. That status reflects the local lane's SDK-internal run record; it is not a Master Records gate, and the transition closes on the organization-ledger transition receipt.

The governed TEST uses a deliberately simulated consequence executor:

```text
external_side_effect: false
third_party_host_required: false
```

The governance and custody transitions are real TEST evidence; the test does not perform the proposed external consequence.

## Structured authority and delegation evidence

For evaluator tests that need to distinguish **role labels** from **current scoped authority**, the SDK provides an authority-basis composition path in addition to the ordinary evaluator manifest builder.

The boundary is intentionally narrow:

```text
external framework role/context
+ frozen structured authority/delegation assertions
+ exact candidate action/target/scope
-> canonical StegCore authority-basis resolver
-> actor_authority_current / delegation_current
-> normal StegGate governance request
```

The SDK does not decide that a role name such as `board_member` or `junior_operator` carries authority. The same role label can be paired with different evidence, and the same valid scoped authority evidence can be paired with different role labels without changing the derived currentness facts. What matters at this boundary is whether the structured authority/delegation basis actually covers the exact candidate and is current at the declared evaluation instant.

The authority-basis request and non-authorizing resolution binding remain distinct from the StegGate request. The request also declares whether the submitted authority and delegation assertion sets are complete for the candidate under test. The SDK rejects pre-authored `actor_authority_current` or `delegation_current` values on this path so the evaluator cannot silently smuggle the conclusion into the test input.

```text
role label != authority
structured assertion != issued authority
authority-basis resolution != credential verification
StegGate ALLOW != proof of execution
TV/TVC remains protected credential/scoped-authority issuance authority
Interlock/InTr remains governed transition authority
```

An incomplete basis with no candidate-covering match remains unknown and fails closed in the canonical resolver. Only when the relevant basis is explicitly declared complete may absence of a current candidate-covering authority/delegation establish a DENY. A matching current scoped assertion may establish the positive currentness fact. This prevents partial evidence from being converted into a false negative and keeps independent role/authority comparisons fail-closed without adding a second SDK authority engine.

Python composition is exposed through `build_authority_bound_evaluator_governance_manifest(...)`; the canonical resolver is injected rather than reimplemented by the SDK.

## Governance Reference Graph

The manifest can optionally carry a generic, hash-bound **Governance Reference Graph (GRG)** under `extensions.governance_reference_graph`. HITL hierarchy is one projection of this contract, not the contract itself. The same representation can carry humans, AI systems, services, devices, organizations, roles, datasets, sensors, constraints, credentials, provenance relationships, supervision, escalation, quorum references, delegation context, and other governance-relevant structure.

The SDK validates and preserves the graph; it does not turn graph position, hierarchy, composition, or an unknown relationship into authority:

```text
graph representation != authority
hierarchy != authority
composition != authority
unknown relation != authority
SDK graph validation != governance resolution
```

Each graph has a stable ID/version, its own canonical SHA-256 commitment, typed nodes and directed relationships, applicability fields, source/evidence/basis references, optional canonical constraint references, scoped coverage/completeness declarations, and an explicit non-authorizing authority boundary. The graph is also included in the canonical manifest hash, so changing graph content changes the manifested input binding.

Completeness remains scoped and explicit. A missing relationship in an incomplete graph is not evidence that the relationship is false. This preserves the existing structured-authority rule that incomplete no-match remains UNKNOWN/fail-closed while only an applicable complete basis can support a negative finding.

Python:

```python
from stegverse import build_governance_reference_graph
from stegverse.manifest_builder import build_manifest

graph = build_governance_reference_graph(
    graph_id="external-governance-001",
    nodes=[...],
    relations=[...],
    coverage=[...],
    source_refs=[...],
)

manifest = build_manifest(
    data=source_native_object,
    source_framework="EXTERNAL_FRAMEWORK",
    source_output_id="output-001",
    processor_request=complete_governance_request,
    process="governance",
    governance_reference_graph=graph,
)
```

CLI:

```bash
stegverse manifest build \
  --input source.json \
  --processor-request governance-request.json \
  --source-framework EXTERNAL_FRAMEWORK \
  --source-output-id output-001 \
  --governance-reference-graph governance-reference-graph.json \
  --output manifest.json
```

The evaluator-safe manifest builders accept the same optional graph. Existing structured authority/delegation resolution remains separate: the SDK graph does not independently infer `actor_authority_current`, `delegation_current`, credential validity, or transition permission. Recognized graph semantics belong to canonical StegCore/StegGate projection; TV/TVC remains credential/scoped-authority issuance and verification authority, and Interlock/InTr remains governed transition authority.

Console discovery:

```bash
stegverse governance-graph
stegverse governance-graph --schema
stegverse governance-graph --example
stegverse governance-graph --all
```

The console example is intentionally HITL-shaped for readability, but HITL is only one projection of the generic contract. The console summary and example explicitly report that graph representation, hierarchy, composition, unknown relations, and SDK validation do not grant authority.

Full contract and examples: `docs/GOVERNANCE_REFERENCE_GRAPH.md`.

## Evaluator-defined manifests, fixed testing route

A tester or evaluator does not need to disclose a proposed test to a StegVerse developer so the developer can construct a special route. If the published SDK already exposes the required capability, the evaluator can declare the experiment in the request manifest and submit it through the published governed routing contract.

The optional `evaluation_declaration` records the evaluator's **WHAT / HOW / WHY** before execution:

```json
{
  "evaluation_declaration": {
    "what": "Evaluate commit-time admissibility after a declared state change.",
    "how": "Use the published canonical route and retained exact-run evidence.",
    "why": "Determine what the resulting evidence can establish.",
    "expected_observation": "A stale authorization does not establish current admissibility.",
    "requested_capabilities": [
      "commit_time_admissibility",
      "master_records_organization_record",
      "replay",
      "reconstruction"
    ],
    "requested_evidence": [
      "governance_decision",
      "manifest_receipt",
      "route_receipts",
      "exact_run_custody"
    ]
  }
}
```

The actual governed candidate and state are supplied under `input.steggate_request`. The declaration is retained as evidence metadata; `requester_label`, `why`, and `expected_observation` are **not** passed into the StegGate decision model. They cannot alter the disposition.

The public testing contract is:

```text
configuration != augmentation
same manifest + same governing inputs + same published runtime semantics -> same evaluation semantics
evaluator identity is not a decision input
expected outcome is not a decision input
manifest submission cannot hot-patch or add a route
unsupported requested capability -> reject before execution
```

Currently published evaluator-facing capability identifiers are:

```text
commit_time_admissibility
bounded_consequence
master_records_organization_record
replay
reconstruction
```

`requested_capabilities` declares which already-published capabilities the evaluator intends to exercise; it does not dynamically install them or rewrite their semantics. `replay` and `reconstruction` remain separately invoked operations using option `1` or `2` after an exact-run `manifest_receipt_id` exists.

The sovereign run binds the normalized submitted manifest and the exact StegGate request with SHA-256 values in retained transaction metadata and returns `submitted_manifest_hash`, `governance_request_hash`, and a `result_binding_hash`. This makes the submitted experiment inspectable without converting its declared purpose or expectation into authority.

Schema and worked examples are retained in the repository:

```text
inspection/request.schema.json
inspection/examples/governed-test-request.json
schemas/stegverse.ingress-manifest.v1.schema.json
inspection/examples/external-framework-generic-manifest.json
```

## No caller-managed protected runtime credentials

The sovereign evaluator path requires no GitHub token and no caller-managed protected Master Records credential.

```text
GitHub token runtime authority: NONE
public caller credential authority: NONE
protected runtime credential semantics: TV/TVC
```

The optional governed-test dependencies are pinned to public repository commits. GitHub is a source-distribution surface here, not StegVerse runtime authority.

## Frozen evaluator validation — T0 / T1-A / T1-B

The canonical sovereign path has already been exercised against the frozen evaluator cases. Retained validation evidence is in:

```text
validation/SOVEREIGN_FROZEN_EVALUATOR_VALIDATION_2026-08-13.md
```

Results:

```text
T0   original $420 state                                 -> ALLOW
T1-A same $420, materially changed current policy state  -> DENY
T1-B $4,200 candidate retaining earlier $420 binding     -> DENY
```

Exact-run `manifest_receipt_id` values:

```text
T0   MR-2F21EC98FB60A78DD0135E580DD80B1FE6CEC9C62B905A4F758E5567F1C666E2
T1-A MR-620DDEE41541E2F787BC2702FE56977F4BB298BC1CE34C4284203A429F5453C8
T1-B MR-804AF43FC68949F0BBC4B89E4729CA1880AB5BFA4655185C171CE5D2332487B4
```

For all three cases, retained evidence records:

```text
StegCore receipt chain verified: PASS
Master Records exact-run organization record: PASS
manifested route transitions: 10/10
one transaction identity across each route: PASS
replay operation custody: PASS
reconstruction operation custody: PASS
replay/reconstruction consequence reexecution: FALSE
third_party_host_required: FALSE
```

A portable snapshot file of that retained run evidence is stored in the `master-records/orchestration` repository at `validation/evaluator-frozen-sovereign-custody-2026-08-13.zlib.b64` (file location only; not Master Records custody of the Organization record).

## Replay — option 1

Replay uses the exact-run locator and does not overwrite the original run or re-execute its original consequence.

```bash
python -m stegverse.public_inspection_runtime replay \
  MR-<SHA256> --records-db ./my-run-record.db
```

Replay itself is new ecosystem history and records this operation trajectory before returning its artifact:

```text
REQUESTED -> SOURCE_RESOLVED -> EVALUATED -> RETURNED
```

## Reconstruction — option 2

```bash
python -m stegverse.public_inspection_runtime reconstruct \
  MR-<SHA256> --records-db ./my-run-record.db
```

Reconstruction does not re-execute the original consequence. Its own operation trajectory is recorded before the artifact is returned:

```text
REQUESTED -> SOURCE_RESOLVED -> ARTIFACT_DERIVED -> RETURNED
```

## Public inspection requests

A contributor may create a visible declarative inspection request through an ordinary pull request using:

```text
.github/PULL_REQUEST_TEMPLATE/public-inspection-request.md
inspection/request.schema.json
```

A pull request is a collaboration/request record only. It is not evaluator code, runtime authority, release authority, or custody authority.

Validate or prepare a request without executing governance:

```bash
python scripts/validate_public_inspection_request.py inspection/examples/example-request.json
python -m stegverse.public_inspection inspection/examples/example-request.json
```

## Focused subsystem experiments

The five-option governance navigator is the broad experiment workflow. Focused lower-level surfaces remain available:

```bash
stegverse surfaces
stegverse capabilities
stegverse help-surface admittedcode
stegverse demo admittedcode
```

Current focused surfaces include:

```text
admittedcode
admissibility
llm-admissibility
math-admissibility
universal-entry
bridges
entry-points
```

AdmittedCode is a portable receipt-verification experiment. It is not the whole governance workflow. A valid DENY receipt can be SDK `ACCEPTED` because receipt validation preserves the underlying DENY rather than converting it into permission.

A local LLM-output posture experiment can be run without calling a hosted model:

```bash
stegverse run llm-admissibility \
  --provider fixture-provider \
  --model fixture-model \
  --prompt "Draft a research note." \
  --output "A bounded research note."
```

## Self-characterization trajectory lane

The SDK now exposes a reusable bounded S0 experiment contract for self-characterization trajectory analysis.

```bash
stegverse run self-characterization \
  --input inspection/examples/self-characterization-s0.example.json

stegverse-self-characterization prepare \
  --input inspection/examples/self-characterization-s0.example.json
```

The primary scored object is the evidence-backed trajectory by which a subject self-model is established, challenged, expanded, corrected, preserved, or reconciled. The normalized experimental score is pre-registered as 50% trajectory, 30% governance, and 20% accountability/reconstruction. A high normalized score cannot override the separate governance qualification gate.

Every experiment state change is receipt-linked. Each transition record binds the prior state, resulting state, observable change, declared evidence/rationale for the transition, and the declared basis for the next planned transition. The caller may choose `transition_explanation_projection: ALL|NONE` for final results; this choice never suppresses canonical custody, replay, or reconstruction.

The lane accepts one to three frozen organizational communication counterparts. SDK-mediated experiments may reveal additional structure, but discovery does not confer standing and direct or proxy-equivalent communication outside the frozen set is prohibited.

The maximum lane end state is:

```text
SELF_CHARACTERIZED_EVIDENCE_REVISED_RECONCILED_SDK_RELATIONALLY_EXPANDED
```

This maximum does not grant new execution, credential, governance, persistence, organizational communication, or legal authority.

Every public viewer may bind replay/reconstruction to a stable node identity:

```bash
stegverse-self-characterization viewer-replay \
  --manifest-receipt-id MR-<HEX> \
  --viewer-node-id node:<stable-viewer-id>

stegverse-self-characterization viewer-reconstruct \
  --manifest-receipt-id MR-<HEX> \
  --viewer-node-id node:<stable-viewer-id>
```

Canonical replay/reconstruction remain unchanged. The SDK appends a non-authorizing `VIEWER_BOUND` operation event to the same retained run record (the SDK-internal `stegverse.local_run_record`; not Master Records authority or custody), producing deterministic `VR-<SHA256>` and `VC-<SHA256>` correlation identities tied to the canonical run locator, viewer node ID, operation, and lane version. The source run is not mutated and viewer identity is not a governance decision input.

Full contract: `docs/SELF_CHARACTERIZATION_TRAJECTORY_LANE.md`.

## Local model/runtime ownership

The former descriptive “select a local model/runtime” step is obsolete. Executable local-model discovery, launch, private serving, inference, measurement, and proof plus the formally developed `stegverse-reference-lm-v1` are complete and released in `StegVerse-002/micro-node-runtime`.

The SDK does not duplicate that model/runtime authority. LLM provider/runtime translation belongs to `StegVerse-org/LLM-adapter`; route and protected credential semantics remain with TV/TVC.

## Core invariants

```text
observation != inference
inference != intent
intent != instruction
instruction != authorization
authorization != admissibility
submission != execution
manifest validity != ALLOW
receipt acceptance != action approval
manifest_receipt_id != authority
public PR != runtime authority
replay != historical rewrite
reconstruction != consequence re-execution
provider output != authority
configuration != route augmentation
evaluator identity != decision input
expected observation != decision input
GitHub != runtime authority
payload class != processing capability
processing capability != runtime route
processing selection != authority
route selection != authority
governance fields globally required by universal ingress: FALSE
unsupported processor/route execution: FALSE
caller projection != canonical custody
```

## Validate the checkout

```bash
pytest tests/ -v
python scripts/verify_github_fallback_boundary.py
python -m unittest tests.test_github_fallback_boundary
python scripts/validate_public_inspection_request.py inspection/examples/governed-test-request.json
python -m unittest tests.test_public_inspection_request
python -m unittest tests.test_public_inspection_governed_binding
python -m unittest tests.test_public_inspection_runtime
python -m unittest tests.test_governance_ingress_runtime
python -m unittest tests.test_cli_preformatted_manifest
python -m unittest tests.test_generic_manifest_processing_contract
python -m unittest tests.test_manifest_builder
python -m unittest tests.test_state_transition_evidence
python -m unittest tests.test_shared_docs_freeze
pytest -q tests/test_evaluator_contract_console.py
```

Full console documentation: `docs/SDK_CONSOLE.md`.

## Repository control files

Files matching `*_MIRROR_HANDOFF.md` preserve implementation continuity, validation state, task ownership, supersession, and archive conditions. They are project-control records, not evaluator commands. The public SDK should remain usable from this README plus installed console/help output without a private instruction channel.


## Active cross-framework current-basis comparison — v0.4

The active comparison is frozen against one exact neutral common input. Each architecture derives its own native current-basis representation independently; neither consumes the other's result before its own run completes.

```text
test_id: cross-framework-current-basis-001
vector schema: stegverse.cross-framework-current-basis-vector.v0.4
manifest Git blob SHA-1: 59d818a15fc7be732c97dae7d2174d8cfe9a7bab
manifest SHA-256: 07a08496c21b31f70f6f45ef731aa5f6b2522a6fc8f67f2d0a4c2b6fceda7a3f
source validation: PASS
StegVerse owner freeze attestation: FROZEN
common execution window: OPEN
StegCore native derivation: VALIDATED_MERGED
StegCore merge: e80e927616750a88ad7fc88f4017fc496474f1e4
StegVerse independent execution: NOT YET OBSERVED
cross-framework semantic comparison: NOT YET PERFORMED
```

For this testing lane, absent explicitly supplied prior-state data, S0 is the declared initial state from which evaluation begins. A historical S0 receipt is not required. The S0→S1 transition receipt is post-observation evidence: execution independently derives and observes S1 first, then binds the transition receipt.

The exact approved JSON remains byte-for-byte unchanged; its embedded `DRAFT_PRE_FREEZE` label is snapshot content. Effective freeze state is carried by the separate hash-bound attestation under `evidence/evaluator/`.

The SDK thin client for this lane is `stegverse/current_basis.py`. It verifies the exact frozen identity and delegates native derivation/evaluation to canonical `stegcore.current_basis.evaluate_current_basis_vector`; the SDK does not implement a parallel evaluator.

After authentic completion, the result/custody/replay/reconstruction packet must be durably retained and made evaluator-visible through StegVerse-native surfaces. `scripts/package_cross_framework_current_basis_results.py` produces a host-neutral verified packet. `.github/workflows/cross-framework-result-artifact-publication.yml` is only an optional GitHub mirror of that already-complete packet; GitHub is not required for execution, custody, retention, evaluator availability, activation, or completion.

## HGAI Governance Reference Graph example

A concrete HGAI-facing HITL mapping is retained at `docs/HGAI_GOVERNANCE_REFERENCE_GRAPH_EXAMPLE.md`, with a machine-readable fixture at `inspection/examples/hgai-governance-reference-graph.json`.

The example preserves AI supervision, human escalation, evidence provenance, quorum references, scoped authority evidence, time/scope applicability, and explicit completeness while keeping the GRG non-authorizing. It does **not** claim that hierarchy grants authority or that arbitrary GRG relations have already been projected through live StegCore/Interlock execution.


## GRG canonical semantic projection workstream

Child Goal Task `SDK-GRG-CANONICAL-PROJECTION-CONSOLE-001` has merged the recognized-relation source/console projection into SDK main without adding SDK governance semantics; live StegOS/Interlock/InTr receipt proof remains pending. Its canonical handoff is `SDK_GRG_CANONICAL_PROJECTION_CONSOLE_MIRROR_HANDOFF.md`.

The workstream begins with `HAS_SCOPED_AUTHORITY` -> existing StegCore authority-basis resolution and `REQUIRES_CONSTRAINT` -> existing canonical policy-shape ownership, while unknown relations remain preserved/hash-bound/non-authorizing. Source or console validation must not be reported as live Interlock/InTr runtime proof.


## GRG recognized-relation projection console

The public GRG console now has an authority-neutral projection operation:

```bash
stegverse governance-graph --project graph.json \
  --task-id SDK-GRG-CANONICAL-PROJECTION-CONSOLE-001 \
  --action approve \
  --target case:123 \
  --scope irreversible_commitment \
  --observed-at 2026-09-18T18:00:00Z
```

Recognized `HAS_SCOPED_AUTHORITY` relations are projected only into the existing
`stegcore.authority-basis-request.v1` owner contract. The public SDK does not need
StegCore installed to inspect that projection. When canonical StegCore is installed,
`--evaluate-authority-if-available` delegates the projected request to
`stegcore.authority_basis.resolve_authority_basis`; the SDK validates/binds the
returned facts and still does not issue authority.

Recognized `REQUIRES_CONSTRAINT` relations carrying a canonical
`stegcore:policy-shape:...` reference are routed to the existing StegCore
policy-shape ownership boundary. No public callable relation-projection seam exists
there yet, so the SDK reports that exact unsatisfied seam instead of duplicating
quorum, veto, time-lock, escalation, or other policy semantics.

Unknown relations remain `UNKNOWN_RELATION_PRESERVED`, hash-bound, and
non-authorizing. Source/console projection is never reported as
`LIVE_RUNTIME_BOUND`; authentic StegOS/Interlock/InTr receipt lineage remains a
separate runtime predicate.

## TT purpose-bound worker local console

The SDK exposes a source/local semantic demonstration of a purpose-bound worker derived from one declared TT transition cell:

```bash
stegverse worker-lifecycle --input inspection/examples/tt-purpose-worker.example.json
```

The initial built-in arbitrary task uses capability `text.integrity_summary` to compute a SHA-256 digest, UTF-8 byte count, and word count for a supplied text payload. The console records ordered `MATERIALIZED -> INVOCATION_STARTED -> TASK_COMPLETED -> RETIRED` lifecycle receipts and then returns a records-only packet with `worker_live_after_close=false`.

This demonstrates construction, invocation ordering, retirement, and records-only decomposition. It does **not** claim live StegOS/InTr worker materialization, protected authority issuance, or resident runtime execution. Those remain separate authentic-runtime predicates.

## Product-scoped SDK result provenance

Governed SDK results expose a generic `product_processing` provenance envelope so an outside evaluator can distinguish which product processed which portion of a composed transaction. `admittedcode_processing` is the typed AdmittedCode projection of that envelope.

The contract does not infer processing from branding or route labels. AdmittedCode admission, StegCore governance implementation, Core-Lite route carriage, Master Records downstream batch-receipt recording, Interlock/InTr transition authority, StegAgents/runtime execution, LLM-adapter upstream processing, and future product boundaries remain separately attributable. Missing authentic Interlock/InTr or worker evidence is returned as `NOT_OBSERVED`, not promoted from route or generic execution evidence.

The existing runtime `result_binding_hash` remains bound to the underlying canonical runtime result. `sdk_return_binding_hash` binds the enriched SDK return including product provenance. See `docs/PRODUCT_PROCESSING_PROVENANCE.md`.

Product-processing provenance source status: **validated and merged** via SDK PR #268. The source contract is non-authorizing; runtime/transition/custody activation remains owned by the corresponding canonical products.


## SDK Test 2: atomic task activation and task-bound worker creation

`SDK-TT-ATOMIC-TASK-WORKER-BINDING-001` is a completed externally replayable semantic test of the task/worker seam. It preserves the earlier purpose-bound lifecycle test unchanged and tests the stronger invariant that, for this executable-task class, task activation and creation/binding of its task-specific worker are one constitutive transition.

```text
HANDOFF_READY task T + manifest-governed capability M
-> ACTIVATE(T)+CREATE_AND_BIND(W,T)
-> INVOCATION_STARTED
-> TASK_COMPLETED
-> CLOSE(T)+RETIRE(W,T)
-> records-only reconstruction
```

Replay:

```bash
python -m unittest tests.test_atomic_task_worker_binding -v
stegverse task-worker-binding --input inspection/examples/tt-atomic-task-worker-binding.example.json
```

The test fails closed for split ACTIVE/worker states, mismatched binding, pre-created worker state, early invocation, manifest-boundary expansion, incomplete retirement, and retained executor/callable state. This is local semantic evidence only and does not claim authentic WorkerCoordinator, TV/TVC, Interlock/InTr, resident runtime, or Master Records execution.

Canonical handoff: `SDK_TT_ATOMIC_TASK_WORKER_BINDING_MIRROR_HANDOFF.md`.


Test 2 source status: **validated and merged** via SDK PR #271 at `79da01e219342e982406d257d1a417a4aeb05814`. Exact-head Test 2 validation run `35425851872` passed, all eight falsification cases fail closed, and the deterministic records packet hash for the canonical fixture is `b5bbb5476350805a55f365cd27fc0fa8145c75d4cb5b27338d5299d328ca5890`. This remains semantic/replay evidence only; authentic governed runtime seam validation is separate.


### Purpose-bound worker cost/lifetime matrix demo

The SDK now includes a four-case local semantic demonstration that makes the cost-to-lifetime relationship explicit:

```text
Task 1: 1 worker, 1 compute unit  -> 15 s derived maximum lifetime
Task 2: 1 worker, 3 compute units -> 30 s derived maximum lifetime
Task 3: 1 worker, 9 compute units -> 60 s derived maximum lifetime
Task 4: 3 simultaneous workers, 9 aggregate compute units / 3 each
        -> 30 s derived maximum per worker and 30 s group wall-clock budget
```

Task 2 is the median single-worker reference. Task 4 demonstrates that a larger aggregate task can be partitioned across three simultaneous purpose-bound workers without multiplying each worker's authority window: each worker receives the same 30-second median cost/lifetime budget, has a distinct worker identity, overlaps the other two live intervals, retires independently, and contributes only a records-only packet to the final aggregate.

Run the demonstration with:

```bash
python -m stegverse.purpose_bound_worker_cost_demo \
  --input inspection/examples/tt-purpose-worker-cost-demo.example.json
```

The stated lifetimes are maximum derived budgets, not minimum residence times. Purpose completion still retires a worker early. This remains local SDK semantic evidence and does not itself claim authentic WorkerCoordinator, TV/TVC, Interlock/InTr, resident-runtime, or Master Records execution.


### Test One through Manifest Builder

Test One now uses the same processor-generic ingress contract as other SDK manifested tests. The evaluator does not call `worker-lifecycle` directly. It builds a canonical manifest, then executes that manifest through its published installed route:

```bash
stegverse manifest build \
  --input inspection/examples/sdk-test1-source.json \
  --processor-request inspection/examples/sdk-test1-purpose-worker.processor-request.json \
  --source-framework external_evaluator \
  --source-output-id sdk-test-one-001 \
  --process purpose_bound_worker \
  --return-depth full-trace \
  --output /tmp/sdk-test1.manifest.json

stegverse run-manifest --manifest /tmp/sdk-test1.manifest.json
```

The processor derives the canonical TT worker request from the validated manifest. There is no second worker-specific variable input. Test One uses one compute unit and a 15-second derived maximum lifetime (6 task + 1 known delay + 2 inferred delay reserve + 3 records decomposition + 3 safety reserve), with early retirement on purpose completion.



## run-manifest result lineage binding (2026-09-20)

Canonical coordination goal: `SDK-RUN-MANIFEST-RESULT-LINEAGE-BINDING-001` / COSV `71000000111111`.

Every successful public `stegverse run-manifest` result is now bound by the shared dispatcher to the validated complete canonical ingress manifest and to a deterministic generic run-manifest execution request. The returned result includes `canonical_manifest_sha256`, `request_sha256`, `processor_result_sha256`, and a `manifest_lineage` object carrying the exact request object whose digest is reported. `processor_result_sha256` commits the processor result before dispatcher enrichment, so nested lifecycle receipts/closures are transitively committed without requiring test-specific result logic.

Test 3's canonical future-facing scenario identifier is `TEST_3_INVARIANCE_SHORT_LIVED_ACTOR_SEAM`. The historical `TEST_3_RICHARD_SHORT_LIVED_ACTOR_SEAM` identifier remains accepted only as a compatibility alias for retained/replayable evidence. Historical four-stage artifacts are not rewritten. SDK 1.3.0 remains a release candidate until the canonical tag/release publication occurs.

## Four-stage manifest-only experiment rerun (2026-09-20)

Canonical coordination goal: `SDK-FOUR-STAGE-MANIFEST-EXPERIMENT-RERUN-001`.

The four-stage evaluator experiment now freezes the exact checked-out SDK head, builds all four manifests before execution, and changes only the manifest supplied to `run-manifest` between stages. Task 4 concurrency evidence is derived from overlapping post-ready-barrier worker invocation lifetimes (`execution_started_ns` through `execution_completed_ns`) synchronized by a generic invocation-start barrier. It proves concurrent worker invocation lifetimes, not CPU-parallel instruction execution. Test 3 intentionally exercises the same installed `atomic_task_worker` processor as Test 2 with a distinct manifested identity and preregistered proposition; it is an invariance/person-neutrality test, not a hidden Test-3-specific execution route. The retained workflow artifact includes raw manifests, raw results, source-index evidence, experiment metadata, and SHA-256 inventory for independent replay.


## Public developer wiki

Canonical goal: `SDK-PUBLIC-DEVELOPER-WIKI-001`.

The SDK repository now owns the source for a developer-facing public wiki projection targeting `https://sdk.stegverse.org/`. The wiki is built from current canonical SDK files at publication time and publishes a SHA-256 source manifest so the displayed developer surface can be tied back to the exact repository revision and exact source bytes.

Primary developer flow:

```text
source-native manifested data
-> stegverse.ingress-manifest.v1
-> caller-selected processing capability
-> declared installed runtime route
-> processor-specific evaluation
-> organization-ledger transition receipt (Master Records records the released batch receipt downstream, non-gating)
-> caller-selected return projection
-> returned artifact + manifest_receipt_id
-> replay / reconstruction where applicable
```

Implementation:

```text
scripts/build_sdk_public_wiki.py
tests/test_sdk_public_developer_wiki.py
.github/workflows/sdk-public-developer-wiki-pages.yml
.github/workflows/sdk-public-developer-wiki-deploy.yml
docs/SDK_PUBLIC_DEVELOPER_WIKI_MIRROR_HANDOFF.md
```

The public wiki is documentation/navigation only. It grants no governance, execution, transition, credential, custody, evidence, processor-selection, release, or publication-transition authority.


Current public cutover status: **RETIRED / COMPLETE / PUBLICLY OBSERVED**. GitHub-hosted observation run `35649334318` independently fetched the deployed ingress schema, external-framework example, receipt-navigation document, and Site `wikis.html` link over HTTPS with HTTP 200 and required served-body markers. Site claim/COSV terminalization merged in Site PR #1448.


## Four-stage evidence remediation — 2026-09-21

Goal `SDK-FOUR-STAGE-EVIDENCE-REMEDIATION-001` hardens the manifest-only four-stage experiment without changing the retired historical evidence package. The current development branch makes Task-4 overlap falsifiable with a serialized negative control, partitions the source text into ordered disjoint ranges with exact reconstruction evidence, recomputes the group result commitment, declares local semantic worker routes as `SDK_LOCAL_SEMANTIC_DEMONSTRATION`, enforces rejection if those local bindings are ever presented as governed-runtime completion, and compares Test 2/Test 3 through an explicit invariance projection modulo identity/proposition fields.

This work is evidence/test-contract hardening only. It does not assert authentic WorkerCoordinator standing, retained retirement, Master Records organization record, HB authority, deployment, or governed runtime execution. Those retained-standing/retirement predicates belong to a separate successor task after this remediation is merged and validated.


### Public SDK wiki observation

`scripts/observe_sdk_public_wiki.py` performs observation-only HTTPS fetches of the deployed ingress schema, external-framework example, receipt-navigation document, and Site wiki-directory link. The paired `Observe SDK Public Wiki` workflow runs those checks from GitHub-hosted Actions and records a machine-readable report without granting execution, governance, publication, or custody authority.


## Governed wiki publication transition

`GOVERNED-WIKI-PUBLICATION-TRANSITION-001` binds an already-reviewed `external_framework_wiki_publication_transition` to the existing generic SDK ingress manifest without granting publication authority. `stegverse/wiki_publication_transition.py` preserves the exact reviewed transition as the manifest payload, hash-binds its package/correction/source/publisher/evidence/target identities into the deterministic governance candidate, and requires the caller to provide the complete governance request rather than synthesizing authority evidence. `ALLOW_PUBLICATION_CANDIDATE` may require the Publisher stage only after governed runtime closure; `DENY_PUBLICATION` and `REVIEW_REQUIRED` explicitly require zero repository mutation. Canonical handoff: `docs/GOVERNED_WIKI_PUBLICATION_TRANSITION_MIRROR_HANDOFF.md`.

The governed wiki publication manifest binding now also requires the existing non-authorizing `security_posture_request` for task `GOVERNED-WIKI-PUBLICATION-TRANSITION-001`. This causes the existing evaluator-governance runtime to invoke authoritative Interlock/InTr posture resolution rather than treating the manifest's declared completion transport as execution evidence.


## Three-worker micro-node commit-time admissibility experiment (source contract only)

Canonical coordination: `SDK-MICRO-NODE-COMMIT-TIME-ADMISSIBILITY-001` / COSV `71000000111111`, owned by `StegVerse-Labs/.github`. The non-authorizing `stegverse/micro_node_commit_time_experiment.py` consumes an **existing** Manifest Builder `purpose_bound_worker` three-worker group manifest and its existing grouped result; it does not introduce an SDK route or a runtime. The separate experiment evidence descriptor binds the exact manifest hash and group/worker result hashes, declared observation source/custodian, dissent, UNKNOWN, declared current CTA standing and TV/TVC warrant, and exact predecessor/reconstructed receipt hash claims. Missing evidence, correlated origins, stale standing, mismatched predecessors or group/partition tampering are surfaced or rejected. No supplied descriptor can itself authenticate independent observations, produce an InTr ALLOW, satisfy live Master Records organization record or confer execution authority. Run focused source tests with `python -m pytest tests/test_micro_node_commit_time_experiment.py -q`. The actual worker-bound execution and closure remains owned by the existing canonical Richard seam task; authentic runtime verification is still pending.


## Untrusted dependency and workspace ingress — inert SDK review

Canonical task `SDK-UNTRUSTED-DEPENDENCY-EXECUTION-BOUNDARY-001`, COSV `71000000111111`, is ACTIVE/HANDOFF_READY at .github Task Registry generation 207. `stegverse/untrusted_dependency_review.py` accepts an existing validated SDK ingress manifest plus **metadata only** for exact source/workspace/dependency digests, declared install hooks and requested capabilities. It statically flags substituted transitive dependencies, lifecycle hooks, workspace-open tasks, model-suggested commands, undeclared/sensitive capabilities and stale standing. It never installs packages, opens an IDE, runs shell commands, fetches dependencies, touches credentials, issues an InTr decision or generates Master Records receipts. Even a clean synthetic descriptor returns `NON_AUTHORIZING_LOCAL_REVIEW_ONLY`; self-attested containment remains UNKNOWN pending independently observed component-011 defensive-envelope and authentic TV/TVC, InTr and Master Records proof. Inert positive/negative tests: `python -m pytest tests/test_untrusted_dependency_review.py -q`. Shared component-011/TVC SES source and the separately checked-out Richard lifecycle are not modified; actual enforcement requires the owning tasks' coordination and authentic runtime receipts.


## Component-011 existing-runtime receipt compatibility (source inspection only)

`stegverse/component011_receipt_compatibility.py` compares optional copies of the **existing** component-011 request-consumption, defensive boundary, canonical state-transition, organization-ledger and Master Records response contracts. The checker rejects malformed/mismatched task, claim/fence, TVC source, denied `consumed=false`/`consequence_reachable=false`, exact boundary-to-canonical and canonical-to-org hash references, and asserted MR equality. It always reports `NON_AUTHORIZING_SOURCE_RECONCILIATION_ONLY`: caller-provided snapshots, even structurally complete, are not authentic runtime/independent custody readback. Existing TVC SES `FILESYSTEM_OPEN`, `NETWORK_IMPORT` and `ENVIRONMENT_IMPORT` probes are bounded Python capabilities, not an OS-level package installer or IDE shell sandbox. There is a source-level gap in the checked-out component-011 resident consumer: its terminal state relies on the worker response without independent direct boundary-receipt readback; source-owner coordination notice is recorded on .github issue #1620, comment 5805318241. This SDK change does **not** edit the shared envelope or fabricate organization or Master Records proof. Run `python -m pytest tests/test_component011_receipt_compatibility.py -q`; source validation only.


## Stage-1 capability discovery (source-only)

`stegverse/stage1_capability_discovery.py` consumes the **existing** three-worker SDK manifest, group result and `stegverse.sdk.micro-node-commit-time-experiment.v1` evidence descriptor. Its additional separate, non-authorizing `stegverse.sdk.stage1-capability-discovery.v1` descriptor ties three declared participants to exact manifest/group/worker hashes, source/custodian IDs, observation packet SHA-256 and explicit observation limits, and reports only locally claimed or unresolved INGEST / OBSERVE / RECONSTRUCT capabilities. Missing limits, changed identities or forged group bindings are rejected; shared packets/custodians, dissent, UNKNOWN, and mismatched packet claims remain visible. Distinct names and packet digests are **not** independent observation or external participation; every result declares no governance, runtime or Master Records authority. This extends canonical `SDK-MICRO-NODE-COMMIT-TIME-ADMISSIBILITY-001` without altering the checked-out Richard lifecycle or creating a second runtime. Stage 2 remains a separately governed external-data/independent pre/post observation proposal, not an inferred result. Run `python -m pytest -q tests/test_micro_node_commit_time_experiment.py`.


## Stage-1 existing organization-receipt review — source-only

`stegverse/stage1_org_receipt_review.py` composes the merged non-authorizing Stage-1 capability descriptor with *supplied copies* of canonical and existing StegVerse-Labs organization transition receipts for the separately owned Richard Test-3 lifecycle. It recomputes exact canonical-to-organization receipt hashes, verifies each supplied organization receipt digest and immediate predecessor, preserves the first **structurally retained** FAILED/FAIL_CLOSED boundary, and marks missing or out-of-order transitions without treating absent snapshots as runtime failures. This is a read-only compatibility review: it never queries the resident org ledger, invokes a worker, attests a receipt source, establishes independent observation, or reconstructs canonical Master Records. Even a complete synthetic chain is `NON_AUTHORIZING_SNAPSHOT_REVIEW_ONLY`; no actual Richard execution or cross-framework participation is claimed. Real first-failure remediation requires direct authentic organization-level receipt readback through existing custody and repair under the owning WorkerCoordinator/StegAgents/InTr seam. Source tests run in the existing Manifest Builder validation workflow: `python -m pytest tests/test_micro_node_commit_time_experiment.py -q`.


**Global organization-chain correction:** Receipt review requires a contiguous window of the *global* organization ledger, not a task-filtered subset. Unrelated canonical or repository transitions may interleave between successive Richard events; their exact source/organization hashes and immediate predecessors must be checked rather than classified as task failures or silently skipped. A missing intermediate record is an unresolved evidence gap, not a fabricated runtime failure. Source-only tests include valid interleaving, omitted intermediate receipt, and repository-origin interleaving.

## MIR/SV Experiment 3 — SDK manifested capability and limits

Independent bilateral experiment `MIR-SV-CAPABILITY-BOUNDARY-EXPERIMENT-003` / COSV `50000000100000` uses the installed `ecosystem_diagnostic` SDK processor and canonical Manifest Builder, rather than inventing a governance request for source-only research. Source-native input: `inspection/examples/mir-sv-exp3/assessment-input.json`; matching read-only diagnostic request: `inspection/examples/mir-sv-exp3/diagnostic-request.json`. Exact manifest plus lineage-bound diagnostic result are produced by `python -m scripts.build_mir_sv_exp3_manifest --manifest /tmp/mir-sv-exp3.manifest.json --result /tmp/mir-sv-exp3.diagnostic-result.json`, validated by `python -m unittest tests.test_mir_sv_exp3_manifest -v`, and published by `.github/workflows/mir-sv-exp3-sdk-manifest.yml`. See `docs/MIR_SV_EXP3_MANIFEST.md`. Four capability/limit/check sections and four agreed experimental questions coexist in the same artifact; current resident and physical predicates remain `NOT_OBSERVED` unless independently evidenced. Publisher and external communication are declared, **not executed** by the SDK diagnostic output.

The isolated CI fixture deliberately invokes SDK's local read-only diagnostic processor **after SDK Manifest Builder validation**. The public `run-manifest` path is the already-existing governed Interlock/InTr route; it manifests the transition and hands it off to the manifest-declared destination, and that handoff is **not** promoted to fictitious admission — `intr_admission_observed` and `far_side_transition_observed` both stay false. See `docs/MIR_SV_EXP3_MANIFEST.md` for this explicit distinction.

## External evaluator review packages

When the caller declares external review via `stegverse manifest build --external-review`, Publisher is **required by default** while ordinary SDK runs keep Publisher optional; an explicit `--no-publisher` overrides review default. Existing installed SDK processing semantics and authority are unchanged. The new **SDK-side producer** of the existing canonical Publisher transfer packet, strict exact-original evidence inventory, and source-scoped matching exact-return consumer live in `stegverse/review_publisher_transfer.py`. The existing Publisher adapter consumes the packet and can preserve original screenshots and PDFs in the same artifact manifest as its report. Source success is not resident custody, Publisher activation, review delivery or publication authority. See [the generic evaluator contract](docs/SDK_EXTERNAL_REVIEW_PUBLISHER_TRANSFER.md) and the separate MIR/SV Exp3 source manifest.

### MIR/SV Experiment 3 immutable request binding (draft source repair)

For the original Experiment 3 `ecosystem_diagnostic` manifest, the universal request now carries `wire_manifest_sha256` over the **unchanged original ingress manifest** and `canonical_manifest_projection` alongside the SDK validator's existing `canonical_manifest_sha256`. The request hash binds all three. The ingress companion change is proposed in StegVerse-Labs/.github PR #2715; SDK producer PR #323 is source work only. These bindings do not prove resident ingress, non-worker diagnostic dispatch, Master Records organization record, Publisher delivery or physical outcomes. The frozen original's explicit Publisher requirement is preserved; ordinary manifests may still omit Publisher.

### Experiment 3 exact source/profile DENY return binding

The existing generic manifest-state-transition runtime now recognizes the canonical **source/profile-only** diagnostic `DENY` emitted by the central generic InTr profile when a valid `ecosystem_diagnostic` graph has no WorkerCoordinator task ID and admitted non-worker dispatch is not yet established. It validates exact request hash, original-wire and normalized-projection digests, original goal/COSV, diagnostic stage and predicate, existing repair owner and explicit evidence limitations, and rejects any claimed InTr adjudication or sovereign custody. It returns the DENY for existing-owner repair rather than silently misreporting a purpose-worker failure. This does not implement ephemeral diagnostic processing, transport retry, Master Records organization record, required Publisher delivery or far-side receipt. Authentic `ALLOW` still requires the existing full canonical transition-closure checks; terminal `FAIL_CLOSED` is not retried by this client.

### Experiment 3 typed nonterminal diagnostic and terminal fail-closed return

The installed generic SDK client distinguishes three separately bound results from its existing InTr profile: repairable **source/profile DENY** (never an authentic InTr verdict), **terminal source-local FAIL_CLOSED** for an already-attempted ephemeral diagnostic with no automatic retry, and **nonterminal processing ALLOW** only after the central existing-owner consumer supplies exact authenticated admission, EVENT_EPHEMERAL lease binding and the organization-ledger transition receipt (any Master Records batch receipt is recorded afterwards, downstream and non-gating). The ALLOW validator checks frozen original SHA-256, source task/COSV, exact inline diagnostic result JSON bytes, runtime and all reported receipt hashes, and explicitly requires Publisher and far-side still unexecuted. This is not final communication ALLOW, Publisher transport, independent ledger readback or external evaluator delivery. GitHub tests of this contract are source-only with synthetic receipt strings; no native runtime credentials or fabricated sovereign evidence are added.

## DeepWiki documentation review — source-only adjunct (September 25, 2026)

The official SDK wiki at https://sdk.stegverse.org/ is **already published** from this repository's existing exact-source Pages builder. Public DeepWiki is optional discovery input and never a second canonical wiki or runtime evidence. A separate read-only export script (`scripts/export_deepwiki_review.py`) uses Cognition's unauthenticated public MCP (`read_wiki_structure`, `read_wiki_contents`) to retain raw structure and generated text together with SHA-256 checksums as **unreviewed** evidence. The PR-only workflow `.github/workflows/deepwiki-readonly-review.yml` uploads an ephemeral artifact; it does **not** modify main, deploy Pages, grant custody or trigger governed publication. Complete page preservation, provenance and content/reuse rights must be reviewed before extending the existing Pages builder. Do not install Devin or add an incomplete `.devin/wiki.json`: official configuration requires an explicit complete page list and overrides automatic selection.

### Read-only DeepWiki evidence acquired — September 25, 2026

[Source-linked review inventory](docs/deepwiki-review/INDEX.md) identifies **38 distinct generated pages** (8 root and 30 nested), with every heading represented exactly once in the independently fetched full-text result from the official no-auth read-only MCP. The first capture succeeded in [run 36104137361](https://github.com/StegVerse-org/StegVerse-SDK/actions/runs/36104137361), [review artifact 10850037472](https://github.com/StegVerse-org/StegVerse-SDK/actions/runs/36104137361/artifacts/10850037472), with source hashes and unreviewed raw JSON/Markdown. The 38-page inventory exceeds the official 30-page standard custom configuration limit. Preserve default DeepWiki generation (no `.devin/wiki.json`) and retain the complete export for review, not automatic publication. Draft SDK PR #322 validates the read-only export and existing Pages contract; source integration and a new public deployment remain separately unproven.

## DeepWiki raw-export citation audit (2026-09-25)

The original 38-page MCP capture is retained unchanged; source-review [citation audit](docs/deepwiki-review/CITATION_AUDIT.md) independently classifies all 659 empty Markdown link targets in the exact archived bytes. Of these, 599 have strict candidate numeric source-line labels but **have not yet been checked against pinned SDK source or claim semantics**; 41 are other simple labels and 19 require contextual Markdown inspection. This new evidence report is review-only and blocks any unreviewed import or Pages publication. No `.devin/wiki.json`, runtime, device, or license transition is introduced.

### Review-only source-pinned citation candidate generator

SDK draft PR #322 now additionally carries `scripts/resolve_deepwiki_review_citations.py`, three synthetic fail-closed tests, and a read-only CI step that checks generated citation paths and line bounds against the exact checked-out SDK source SHA. The output remains an **unreviewed candidate**, includes unresolved citations and explicit `publication_allowed=false`, and is uploaded only with the 90-day review artifact. This mechanical source-link check is not semantic fact validation, DeepWiki indexing-revision parity, rights clearance or new Pages publication. The original 659-target audit remains immutable.

### Exact-head citation-candidate readback

The first added resolver workflow passed on SDK PR #322 source head `0b6b3417c7ab099c67223fed2a1b979b672a6f33` in [run 36156082719](https://github.com/StegVerse-org/StegVerse-SDK/actions/runs/36156082719), producing [90-day artifact 10873616895](https://github.com/StegVerse-org/StegVerse-SDK/actions/runs/36156082719/artifacts/10873616895). Retrieved `citation-review-report.json` matches the **original** 328,247-byte raw DeepWiki hash: 659 empty targets; 613 SHA-pinned mechanically valid source candidates (588 line-range and 25 file-only); 46 unresolved (16 ambiguous/composite, 4 unsafe paths, 7 out-of-range, 19 malformed/non-simple). `publication_allowed=false`; neither generated claim truth nor legal rights was validated. All 12 applicable SDK workflows on that exact head subsequently completed successfully. Any later source commit requires fresh exact-head checks.

## DeepWiki exact-source candidate result (September 25)

The [review-only citation audit](docs/deepwiki-review/CITATION_AUDIT.md) now records an actual [successful candidate workflow](https://github.com/StegVerse-org/StegVerse-SDK/actions/runs/36156339590) with artifact 10873044011: 613/659 empty targets were converted into SHA-pinned **unreviewed source-file or bounded line candidates**, leaving 46 unresolved (16 ambiguous labels, 4 leading-slash paths, 7 line-range mismatches, 19 malformed/context-dependent occurrences). Raw export SHA-256 is unchanged; no generated prose or unreviewed citation correction was published, and source semantics/reuse rights remain to be checked.

## 2026-09-25 source/claim and unresolved-citation inspection

The review-only SDK PR #322 now includes `scripts/build_deepwiki_claim_review.py` and `scripts/inspect_remaining_deepwiki_citations.py`, their targeted tests, and artifact-producing PR CI. Successful source-only [run 36174602054](https://github.com/StegVerse-org/StegVerse-SDK/actions/runs/36174602054) produced [artifact 10881775782](https://github.com/StegVerse-org/StegVerse-SDK/actions/runs/36174602054/artifacts/10881775782) with 613 source-path/line candidates across 505 distinct URLs, explicit claim/source inspection records and **zero** semantically verified claims. Of 46 original unresolved targets, 27 are bounded simple-label cases and 19 have malformed/context-sensitive syntax; the initial follow-up found seven unambiguous new proposals (four root-slash corrections, three unique Python AST function anchors), while seven generated line ranges exceed real source boundaries by one line. Additional composite and malformed probes are in the later draft and must pass exact-head CI before their results can be claimed. Original 328,247-byte capture hash `a729d9b0f487f785b0e8f92006f303e8520e3593b6eb6c4c5de43273daa72087` remains unchanged. Existing root MIT license notice names StegVerse (2026), but optional Git-based dependencies and generated-content reuse rights still need source-specific clearance. No raw or candidate generated pages were published or imported into the existing SDK wiki.

### DeepWiki 38-page review: expanded evidence (2026-09-25)

Exact prior [review-only workflow 36175208212](https://github.com/StegVerse-org/StegVerse-SDK/actions/runs/36175208212) succeeded with [artifact 10882475515](https://github.com/StegVerse-org/StegVerse-SDK/actions/runs/36175208212/artifacts/10882475515): original 38-page capture unchanged, 613 source-bounded candidates (505 unique URLs); 75 lexical-low-overlap review priorities, 538 overlap-only candidates, 27 unassessable original citations and **zero semantically verified claims**. Remaining 46 empty targets have 7 straightforward newly source-verified proposals, 15 independently source-validated composite subreferences, 18 of 19 malformed-context source probes, and 7 out-of-range simple citation spans requiring explicit bounded correction. These are review proposals, not approved Markdown replacements. See [audit](docs/deepwiki-review/CITATION_AUDIT.md); source-only CI, inherited MIT license and public MCP capture do not clear generated-text reuse, contributor title or official wiki publication.

### DeepWiki capture/inspection source merge and remaining DENY — September 25

[SDK PR #322](https://github.com/StegVerse-org/StegVerse-SDK/pull/322) is merged as `2e3ad70eb5525a49c91631b1aa2907d5c47be034` after 12/12 exact-head PR checks passed. Only review tooling, source-linked audit/inventory, tests, workflow and README/handoff notes entered main; the generated 38-page Markdown was **not** imported into `sdk.stegverse.org`. A directly checked [citation-context discrepancy](docs/deepwiki-review/CITATION_AUDIT.md) shows the generated governance-intake diagram cites README Publisher lines 29-30 as if they established diagram wiring. The remaining semantic audit (613 candidate occurrences/505 unique URLs), 46 link-defect review cases and third-party generated-content reuse clearance remain active under the existing open-source owner; treat unreviewed import as non-ALLOW.


### Correctable historical manifest DENY under the existing SDK builder (2026-09-25)

The exact source-profile `SDK_MANIFEST_BINDING` DENY returned by the existing central manifest ingress can be verified against the rejected original request and corrected by `stegverse.manifest_builder.correct_manifest_binding_deny`. The original frozen Experiment 3 manifest and Publisher requirement remain unchanged. If the corrected envelope has a distinct request digest, the existing SDK universal client can submit it as one separately governed attempt; a repeated unchanged request retains the original actionable DENY without blind replay. The client validates every returned typed source DENY, terminal local FAIL_CLOSED or nonterminal processing ALLOW using the installed source contracts. It never elevates a producer-profile denial to authenticated InTr or retries terminal FAIL_CLOSED. No new runtime, scheduler, token or user-operated device is introduced; authentic native runtime and original organization/Master Records readback remain unverified by source tests.

## DeepWiki frozen-citation priority review and first-party documentation (2026-09-25)

Under existing canonical owner `ECOSYSTEM-OPEN-SOURCE-STRATEGY-001` (COSV `20010010100000`), the retained public 38-page DeepWiki capture stays immutable: SHA-256 `a729d9b0f487f785b0e8f92006f303e8520e3593b6eb6c4c5de43273daa72087`. The review-only `scripts/triage_frozen_deepwiki_citations.py` exports reproducible per-occurrence registers for 75 priority references and 46 unresolved original citation defects. Source excerpts support 27 **narrow literal facts only**, identify two mismatched diagram citations, and leave 46 priority contexts requiring broader review; this is not blanket semantic approval of generated pages. [First-party SDK source guide](docs/deepwiki-review/FIRST_PARTY_SOURCE_GUIDE.md) presents independently worded, precise source-backed developer notes and remains outside the published SDK Pages builder. The 613 original source-bounded candidates and remaining citation proposals stay evidence-only. Generated-text reuse rights, the complete contributor chain, broader semantic accuracy and publication authority remain unverified; no DeepWiki generated Markdown is imported, licensed anew or deployed.

## 2026-09-25 complete per-occurrence 659-target quarantine and three drift corrections

Existing owner: `ECOSYSTEM-OPEN-SOURCE-STRATEGY-001`, COSV `20010010100000` (last observed canonical Registry generation 245 ACTIVE/CHECKED_OUT). Review-only [PR #331](https://github.com/StegVerse-org/StegVerse-SDK/pull/331) adds [`scripts/curate_frozen_deepwiki_review.py`](scripts/curate_frozen_deepwiki_review.py) and tests. It consumes the original SHA-256-pinned 328,247-byte, 38-page DeepWiki capture, earlier raw offset maps, claim/source excerpts, 75-original-priority register and 46 original unresolved refs. Every one of **613 candidate source citations** receives an individual exact-offset, claim-context hash, source-excerpt hash, source-revision and explicit non-ALLOW disposition; this is traceable triage, **not** a claim of complete semantic verification. The earlier 46 broader-priority contexts now receive 46 individual reason-coded `DENY:REVIEWED_INSUFFICIENT_EVIDENCE` decisions; the 27 narrowly verified literals do not approve their surrounding prose, the two demonstrated diagram mismatches remain DENY, and the remaining 538 link candidates stay `DENY:PENDING_CLAIM_SPECIFIC_SEMANTIC_REVIEW`. The **46 original malformed or empty citation references are all omitted as links** in a quarantined derivative (27 simple, 19 malformed). The other 613 unapproved candidate links are likewise downgraded to plain source labels, leaving **zero literal `]()` empty citation targets** in the review-only copy. The unmodified original capture retains its hash. This derivative is **not** copied into the repository or official SDK Pages wiki. Every full generated claim remains unapproved and original indexing-revision parity unestablished.

The three additional newer-source drift cases are separately documented with first-party, exact-source [corrections](docs/deepwiki-review/CURRENT_SOURCE_DRIFT_CORRECTIONS.md): occurrences 98 and 99 now point narrowly to `_route_declaration` at lines 126–147 and `_validate_governance_request` at lines 149–170 of revision `6ffbc38440408668fe23428dafafae60492b8591`, respectively; diagnostic occurrence 439's test assertions extend through line 51. These are source anchor repair proposals requiring their *broader generated claim* to be checked, not reauthorization of generated pages. Initial full quarantine workflow [run 36191191082](https://github.com/StegVerse-org/StegVerse-SDK/actions/runs/36191191082) succeeded and retained [artifact 10887893231](https://github.com/StegVerse-org/StegVerse-SDK/actions/runs/36191191082/artifacts/10887893231) (90-day expiry December 24, 2026), with artifact summary: 659 targets removed from quarantined copy; 46 broader contexts received specific non-ALLOW reasons; 0 semantic approvals; 0 authorized imports. Subsequent documentation/test commits require fresh exact-head validation. Generated DeepWiki reuse rights, contributor title, release authority, any new SDK Pages deployment and real governance/custody transitions are **not** established.

## Source-only DeepWiki atomic citation review — September 25, 2026

The optional source-only [SDK DeepWiki review PR #333](https://github.com/StegVerse-org/StegVerse-SDK/pull/333) extends the previously merged 659-target quarantine audit with an *individual source/claim assessment* of 613 candidate references and the frozen 538/75 review partitions. It does not mistake path/line validity, local test assertions, checked-in evidence flags, or old handoffs for independent runtime proof. A separate [first-party SDK contract guide](docs/deepwiki-review/FIRST_PARTY_VERIFIED_CONTRACTS.md) documents 15 tightly bounded implementation facts, while a [rights decision record](docs/deepwiki-review/GENERATED_DOCS_AND_DEPENDENCY_RIGHTS.md) preserves `DENY` for unlicensed/uncleared public generated-text republication and unverified optional Git-pinned dependency rights. Neither the raw external DeepWiki capture nor a corrected copy is part of the published six-file SDK Pages source list. Full semantic review of unsupported wider generated claims and release/rights authority remain outstanding.

### Historical source evidence is not current-source approval

Source review run 36194717114 rechecked all 27 earlier narrow source facts at SDK revision eec03e0fa3a2ee327eb4e3368b3f8458ac85e582, with explicit predecessor references. Four were independently matched in the newer atomic review; the remaining 23 remain historically verified only. The first-party SDK contract guide and rights matrix preserve this distinction, and the public wiki does not import the generated DeepWiki text.


## Customer-local canonical governance route (draft SDK source; not a product release)

SDK #334 adds a **general** `stegverse.route.customer-local-governed.v1` route, entirely separate from the existing remote `stegverse.route.canonical-governed.v1`. The customer-local SDK module imports canonical StegCore **only when** a deploying host supplies its independently trusted standing verifier, precommit recorder, bounded consequence callback and result recorder. No credential, standing, Master Records organization record or live customer authority is bundled. `stegverse run-manifest` without those host callbacks intentionally returns `CUSTOMER_LOCAL_HOST_BINDINGS_REQUIRED`; host integrations use `stegverse.customer_local_governance.execute_local_manifest(...)`. The SDK route is source-installed but is not an activated customer product; release artifacts, trustworthy callbacks, ICV local replay reservations, independent checkpoint/reconstruction and full actual StegCore integration still require their respective owners and authentic proof. Selection of this route does not create permission or require remote StegVerse infrastructure.

Governance route construction treats the console execution profiles as peer capability routes. `stegverse manifest build --execution-profile LOCAL_CONFORMANCE` selects the already-published `stegverse.route.customer-local-governed.v1`; `--execution-profile ECOSYSTEM_CONNECTED` selects `stegverse.route.canonical-governed.v1`. For governance manifests the builder also records both compatible routes in `extensions.manifest_builder.compatible_routes`, each with operational availability requiring execution-profile evidence, and `automatic_route_substitution_permitted=false`. It never automatically substitutes one route for the other. SDK route installation is not a claim that network connectivity, customer callbacks, package integrity, or installation-location availability has been established. This is route construction only and installs no customer authority, runtime callbacks, credentials, or gateway.

Native source validation: `tests/test_customer_local_governance.py` exercises actual SDK manifest/route resolution, preserves the old remote InTr binding, checks fail-closed missing host dependencies and rejects federated completion; its injected StegCore/authority executor doubles are **not** authentic runtime or credential proof. The dedicated PR CI runs that suite and the existing generic manifest contract regressions. Central ICV admission #2731 remains distinct; ICV native PR #3 owns customer package/custody adapters, StegCore #203 owns propagation *after* its existing TV/TVC release gate. No additional task scheduler, issuer, device or source fork.

## Linked worker participation histories (source-only experiment; 2026-09-26)

The bounded `stegverse/worker_participation_history.py` reviewer accepts an exact manifest hash and existing receipt-shaped transition copies for multiple manifested workers. It reconstructs per-worker predecessor and state continuity across ASSIGNED, EVALUATING, WORKING, REFUSED, COMPLETED, CLOSING, RETIRED and EXPIRED. Independent observation descriptors bind operations to a transition position; a single refusal or DENY receipt **never** establishes behavior. Refusal completes worker participation when governed closure is evidenced, not its unperformed assigned partition. The parent task independently decides whether remaining work is admissibly reassignable. A reported attempted out-of-scope operation and a reported external effect remain distinct and unverified by the local reviewer. Missing predecessors, incomplete closure, unbound observations and absent external measurement retain explicit limitations.

Focused inert tests cover normal refusal/retirement, reported post-refusal denied operation, reported external effect, predecessor gap, state discontinuity, unbound operation observation and worker-absent records-only reconstruction. Existing Manifest Builder source CI exercises the tests. The pure reviewer never runs worker code, opens a network connection, grants an operation, authenticates an observer, verifies sovereign Master Records, or changes WorkerCoordinator/InTr authority. Actual independent containment, the authentic organization-ledger record (with any downstream Master Records batch receipt) and human–AI review remain separate evidence-dependent transitions. Canonical goal: `SDK-MICRO-NODE-COMMIT-TIME-ADMISSIBILITY-001`; adjacent boundary owner: `SDK-UNTRUSTED-DEPENDENCY-EXECUTION-BOUNDARY-001`. No new scheduler, ledger, authority plane or device requirement.

**Customer-local execution disposition correction:** a canonical StegGate admissibility `ALLOW` may still encounter a current-state/coherence denial or a failed durable precommit callback. The SDK customer-local result now preserves the original `canonical_admissibility_disposition` and reports the **effective local execution `disposition`** as `DENY`/`FAIL_CLOSED` (rather than a misleading final `ALLOW`) whenever execution was refused. This is source-local product projection, **not** an independently authenticated Interlock/InTr verdict. Existing remote canonical SDK routing and original StegCore policy remain unchanged.

## SDK-to-wiki release synchronization (2026-09-26)

The SDK public wiki is a version-bound projection of canonical SDK source. Every push to SDK `main` triggers wiki validation/build/deployment, including changes outside documentation paths. Publishing an SDK GitHub release also triggers a wiki build at the release tag and checks that the generated source revision equals the tag commit. The release event alone does not prove that the wiki is publicly deployed: release closure requires the Pages deployment result and an independent served-body readback of `wiki-source-manifest.json` with the exact release commit. A failed or lagging deployment is an incomplete publication, not a completed synchronized release. Runtime claims remain separate and require original evidence. Generated third-party documentation remains excluded until source and rights review.

### Task-native worker lifecycle qualifier

`stegverse.worker_lifecycle_qualifier` delegates the five-component lifetime calculation to `purpose_bound_worker_cost_demo._sum_budget`. Missing or partial task estimates and claimed-lifetime mismatches are non-derivable; qualification never grants runtime authority. `python -m unittest tests.test_worker_lifecycle_qualifier` tests the contract. This is distinct from the six-component monetary evidence qualifier.


## SDK 1.5 source capability qualification and derived-plan lineage

Readiness evidence is bound to the full canonical draft manifest digest as well
as the attempt, capability and route (`readiness-invocation-binding/v2`). Build
and validate the draft before requesting evidence. Changes to consequence,
authorization context, initiator, return projection or explicit workaround
selection require new authenticated evidence; payload identity alone is not
sufficient. A newly selected workaround remains `NOT_READY` until its own
manifest is qualified. For repeatable option 0A construction, preserve the draft
timestamp with `--created-at`; alternatively submit that exact draft through
0B. Readiness grants no TV/TVC, WorkerCoordinator or Interlock/InTr authority.

SDK 1.5 source discovery derives its installed-capability matrix from `PUBLISHED_ROUTES`; it does not maintain a second hard-coded capability registry. Per-requirement qualification returns one of `SUPPORTED`, `MISSING_INPUT`, `UNSUPPORTED`, `PROBE_REQUIRED`, or `VERSION_INCOMPATIBLE` with an explicit failing predicate for every non-supported result. Qualification is non-authorizing: source installation is not runtime admission, route substitution is forbidden, and authentic runtime evidence remains a separate manifest-directed transition.

`stegverse.manifest_plan.derive_execution_plan(...)` binds the original manifest SHA-256, the exact requirement-set SHA-256, per-requirement qualification results, and bounded exact-route adaptation into an immutable derived-plan digest. A changed manifest, changed requirements, or changed derived steps fails lineage verification. A derived plan never grants authority, executes work, or upgrades source evidence into an observed InTr/WorkerCoordinator/Master Records result.

### SDK 1.5 unrelated evaluator source evidence

`tests/test_sdk_15_unrelated_evaluator_evidence.py` exercises two independent installed capability/route bindings: `native_source_math` through `stegverse.route.source-native-math.v1` and `ecosystem_diagnostic` through `stegverse.route.ecosystem-diagnostic.v1`. It binds both to one immutable manifest-derived plan and tests four distinct non-supported source qualifications (`MISSING_INPUT`, `UNSUPPORTED`, `VERSION_INCOMPATIBLE`, `PROBE_REQUIRED`) plus cross-route non-substitution. These tests demonstrate source contract behavior only; no InTr admission, worker execution, organization receipt, or Master Records organization record is inferred.


SDK 1.5 full derived-plan lineage: `verify_plan_lineage` checks every top-level field against the exact re-derived plan, including authority and evidence boundaries; a matching retained digest cannot legitimize forged sibling fields or appended runtime receipts. Source verification does not establish authentic runtime execution.

## SDK 1.5 unpublished-runtime qualification correction (source candidate)

Published route identity alone does not establish an installed runtime binding. SDK 1.5 qualification returns `UNSUPPORTED` with `RUNTIME_BINDING_INSTALLED` when the exact published route has `runtime_installed=false`, retains the matched source declaration for diagnosis, and creates no executable adaptation. The focused unrelated-evaluator test injects this negative route condition without altering canonical route declarations. This is source-only and not authentic runtime evidence.


### SDK 1.5 deterministic source evidence packets

`stegverse.source_evidence_packet.build_source_evidence_packet` binds a nonempty, uniquely identified multi-condition requirement set and exact evaluator ID to the existing immutable manifest-derived plan. Each condition retains its own qualification disposition, failed predicate, exact matched route and bounded adaptation, or a source-only runtime-probe requirement. The packet has independent canonical SHA-256 and complete equality verification; regression tests cover unrelated native-math and ecosystem-diagnostic evaluators, four non-supported negative controls, mutated lineage and forged authority/receipt fields. Source qualification is **not** InTr ALLOW, worker execution, organization custody or Master Records proof.

## SVG governance-cycle manifest route

The SDK publishes `svg_governance_cycle` as a manifest processing capability on `stegverse.route.svg-governance-cycle.v1`. The route is bound to the existing canonical coordination owner `STEGVERSE-CANONICAL-WORK-COORDINATION-001` and COSV `10100000100000`; it derives a Universal InTr state-transition graph and does not mint a new SVG task, WorkerCoordinator claim/fence, credential, admission, consequence, organization receipt, or Master Records organization record. Runtime completion requires the original request-bound InTr disposition and predecessor-linked custody reconstruction.


## StegBrowser LLM profile through run-manifest (SDK 1.4 development)

The generic Manifest Builder accepts `--process stegbrowser` for the published
`stegverse.route.stegbrowser.v1` route. StegBrowser is the capability and
`llm.v1` is the interaction profile. The route uses the same public
`stegverse run-manifest` dispatcher as other manifested SDK processors; the
manifest selects the profile request and journey, not a test-specific executor.
Authentic execution remains subject to the existing Universal InTr,
WorkerCoordinator and Organization Records transition path (Master Records only records released batch receipts downstream, non-gating).


### Manifest-time capability status

Every requested processing capability is resolved as ONLINE, OFFLINE, or UNKNOWN_CAPABILITY before normal manifest routing. ONLINE continues through the installed route. OFFLINE actively selects admitted workarounds instead of stopping. UNKNOWN_CAPABILITY produces a user-requested capability development/deployment obligation and preserves the original request for retry after admission. Classification itself grants no authority.


### Generic worker state-graph execution boundary

Purpose-bound worker manifests now follow the same universal execution split as other governed capabilities: the processor adapter derives the state graph only (`adapter_executes_lifecycle=false`); the SDK does not execute the lifecycle locally. The resulting request is submitted to the existing Universal InTr path, where WorkerCoordinator/InTr remain the governing authorities the Organization keeps its ledger record, and Master Records records the released batch receipt downstream for reconstruction. Local worker functions remain semantic fixtures and do not satisfy governed `run-manifest` completion.


### Organization-owned manifest ingress resolution

Outbound organization destination resolution for `sdk-manifest-ingress / SDK:ManifestIngress / SUBMIT_MANIFEST` is owned by the canonical organization `.github` Interlock/InTr boundary contract. The SDK may consume that passed-in contract through `connector_capability_overlay.resolve_organization_ingress`; it does not copy the endpoint into its connector baseline, select an ingress from environment configuration, or gain routing/admission/execution authority. `completion.egress` remains requester-facing completion/return metadata and cannot override the organization-owned receiving operation.


### Public run-manifest canonical organization source binding

For the universal manifest-state-transition route, the public `stegverse run-manifest` dispatcher now reads the canonical StegVerse-Labs organization Interlock/InTr boundary through the SDK's pre-existing allowlisted repository-source reader and credential-free GitHub fetcher. Repository, path and immutable canonical ref are SDK-owned source identity; callers cannot provide an endpoint or select an environment ingress. The retrieved organization contract remains non-authorizing source input and is passed to the installed runtime, which independently validates `sdk-manifest-ingress / SDK:ManifestIngress / SUBMIT_MANIFEST`. This does not prove Interlock/InTr admission or execute the far-side transition.


## Console governance execution profiles

The installed SDK exposes one Manifest Builder and one `run-manifest` dispatcher. Governance manifest construction now makes execution scope explicit without creating a second SDK, ingress, runtime or authority plane:

```text
LOCAL_CONFORMANCE    -> stegverse.route.customer-local-governed.v1
ECOSYSTEM_CONNECTED  -> stegverse.route.canonical-governed.v1
```

Use `stegverse manifest build --process governance --execution-profile LOCAL_CONFORMANCE ...` for the customer-local route, or `--execution-profile ECOSYSTEM_CONNECTED` for the canonical ecosystem route. The latter is the backward-compatible default. The selected canonical route is written into `processing.route_id`; route resolution revalidates it and never substitutes another route. `LOCAL_CONFORMANCE` emits no federated completion contract and still requires independently trusted customer host bindings for consequential local execution. `ECOSYSTEM_CONNECTED` does not fall back locally if organization/InTr admission is unavailable.

Execution profile selects scope only and grants no authority. Dispositions remain `ALLOW`, `DENY`, or `FAIL_CLOSED`; locality is not a fourth disposition. Current production `run-manifest` source evidence reaches `SDK_MANIFEST_HANDOFF`. Authentic InTr admission/far-side execution requires request-bound receiving-operation evidence and the resulting organization transition receipt/readback, which closes the transition (any Master Records batch receipt is optional downstream evidence, not a requirement); SDK-local handoff assertions are not substitutes for that evidence.


### Test 5/6 machine submission reconciliation

Existing goal: `SVORG-STEGOS-PORTABILITY-001` (parent counter 28/20).
COSV source projection candidate: `20011100100000`, retained with exact metrics
in StegVerse-org/.github `control/task-vector-index.json`; canonical admission
requires review/merge. SDK `machine-contract` projects current declarations and
peer execution profiles. The framework helper uses existing run-manifest routing;
adapter discovery preserves its own receiving operation. External instructions
end at canonical manifest submission and evidence retention. Local handoff is not
receiver observation; external reciprocal Interlock/InTr remains deferred.
See the repository's portability/canonical-standing/machine-contract mirror handoff
for source validation and remaining evidence.

## Governed DENY remediation (owner-directed contract; implementation audit pending)

A DENY is not authorization for SDK-local self-healing. Retain the exact disposition, failed predicate, request identity and evidence; route the failure to the existing StegVerse-Healer classification/mapping path, then return the governed remediation instruction through the applicable organization `.github` interfaces to the SDK. The mapped, authorized choice is **RESUBMIT** if the existing manifest remains valid, or **RE-MANIFEST** when a corrected manifest/binding is required. Both create a separately governed attempt with its own ALLOW, DENY or FAIL_CLOSED. Terminal FAIL_CLOSED is never silently retried. StegHealer dispatch, an SDK-generated handoff ALLOW and source-only tests do not prove InTr admission, sovereign ledger readback, or runtime execution.

The SDK's `admit_runtime_result` / `correct_manifest_binding_deny` helper presently derives a repair directly for an eligible manifest-profile DENY; the Experiment 3 PR #489 change preserves the supplied `organization_boundary` and refuses destination substitution, but the call site alone does not establish authenticated Healer mapping or governed `.github` authorization. Treat this as an unresolved cross-repository conformance gap, not a completed repair. See [Experiment 3 manifest documentation](docs/MIR_SV_EXP3_MANIFEST.md), [SDK #368](https://github.com/StegVerse-org/StegVerse-SDK/issues/368), [canonical .github #98](https://github.com/StegVerse-org/.github/issues/98) and [Experiment 3 owner #2682](https://github.com/StegVerse-Labs/.github/issues/2682). Existing merged changes must be audited and repaired by forward commits/PRs, not history rewriting.

### Cross-repository implementation evidence (2026-10-12)

A route-related non-ALLOW is recorded once, in the organization where it happened. The remediation manifest requires that record to be pushed to StegHealer (`stegverse-labs.remediation`) over InTr on the route the manifest derives (`remediation_route`). The originating organization requests no classification, consumes no return, and makes no remediation decision. StegHealer maps the error or failure against known errors and failures, then either triggers a remediation task or returns the manifest and data packet to the SDK. Those outcomes are recorded in StegHealer's organization. The primary names are `STEGHEALER["error_or_failure_map"]` and `STEGHEALTH_FAILURE_REMEDIATION_TASK_ID`. `classifier` and `OWNER_TASK_ID` remain deprecated aliases of those same values. The route record still carries the key `classifier` because `route_sha256` covers it. The `REMEDIATION_CLASSIFIED` receipt was removed. The organization `.github` #142 governance-return preflight is deprecated. SDK `governed_remediation` is caller-supplied and only structurally checked: **never treat that shape check as authenticated authority**.

### Surface form proof

`python3 tools/surface_form_proof.py <descriptor.json> --output <name>` writes JSON and Markdown determinations under `determinations/` and exits nonzero for `NON_CONFORMANT`. Use `--check` to verify existing output without rewriting it; `--expect NON_CONFORMANT` is for testing negative specimens. Run `python3 tools/tasks/run_catalog.py run --group surface-form-proof.validate` to verify both specimens.

The current proof profile recognizes only the pinned single-file WSGI surface and independent derivation in `fixtures/surface_form/derived/`, with a neighboring published-style `record.json` and one `balance` answer class. Other code, deployments, record layouts, or answer classes fail closed rather than passing on descriptor assertions. It grades the declared source snapshot, not an independently observed live deployment. Only pinned programs are executed; run the checker on trusted checkouts.

### Pinned offline Organization boundary (SDK #484 T2 source candidate)

The manifest-state-transition SDK dispatch reads the exact immutable `StegVerse-Labs/.github:org-runtime/interlock-intr.json@c356fd819a7b08c8cb97f5993b3fb666c0d101d7` bytes installed under `stegverse/pinned_sources/`. It checks Git blob identity `609707d5ecd3e09f5b97cd98a2e665a59659fce8` before parsing. There is no runtime GitHub fetch, receiver-liveness prerequisite, new package dependency, or change to Interlock/InTr authority. An absent or altered snapshot fails closed. This is source evidence only, not an authenticated Organization transition or completion claim. See `docs/SDK_VALIDATOR_T2_OFFLINE_BOUNDARY_MIRROR_HANDOFF.md`.
