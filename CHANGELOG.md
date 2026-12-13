# Changelog

All notable changes to Kazene Research Institute (KRI)
will be documented in this file.

This project follows Semantic Versioning for its
architecture and specification releases.

---

## [Unreleased]

### Planned

- Integration of existing distributed research assets.
- Registration of research reasoning records.
- Registration of evidence and assessment records.
- Knowledge attribution and provenance integration.
- GitHub Pages deployment and verification.
- Machine-readable research interface experiments.
- External AI reference observation.
- Research asset reuse experiments.
- Validation coverage expansion.
- Negative knowledge accumulation.

Future development is subject to research necessity,
resource availability, and human approval.

---

## [0.1.0] - 2026-12-13

### Initial Structural Foundation

The initial release of Kazene Research Institute (KRI).

This release establishes an independent, human-directed,
AI-assisted research architecture designed for sustainable
knowledge creation, validation, reuse, and circulation.

Founding principle:

> Structure First, Reality Follows.

---

### Added — Institutional Foundation

- Research institute README.
- Founding research charter.
- Machine-readable institutional identity.
- Research mission definition.
- Human final authority principle.
- Question-first research principle.
- Structure-first research principle.
- Sustainable research governance.
- Research boundary and accountability principles.

Files:

- `README.md`
- `CHARTER.md`
- `institute/identity.json`
- `institute/mission.yaml`

---

### Added — Ten-Layer Research Architecture

Established the initial ten logical research layers.

| Layer | Name |
|---|---|
| L1 | Mission |
| L2 | Concept Graph |
| L3 | Research Projects |
| L4 | Experiments |
| L5 | Evidence |
| L6 | Reasoning Records |
| L7 | Human Researchers |
| L8 | AI Research Agents |
| L9 | Attribution Network |
| L10 | Open Interface |

The layers represent interconnected research functions,
not a mandatory sequential execution pipeline.

---

### Added — Research Domains

Established six initial research domains:

1. Reasoning Structure.
2. Distributed Intelligence.
3. Reasoning Resource Governance.
4. Knowledge Circulation.
5. AI Governance and Safety.
6. AI Civilization.

---

### Added — Concept Registry and Concept Graph

- 25 initial research concepts.
- 100 directed conceptual relationships.
- Persistent concept identifiers.
- Research domain classification.
- Research status management.
- Explicit concept definitions.
- Evidence and research references.
- Concept relationship types.
- Conceptual boundary and limitation records.

Files:

- `concepts/registry.json`
- `concepts/concept-graph.json`

Concept relationships represent conceptual associations,
not automatically verified causal relationships.

---

### Added — Research Project Registry

- 12 initial research projects.
- 14 research hypotheses.
- Research group definitions.
- Research objectives and questions.
- Validation plans.
- Research maturity management.
- Operational status management.
- Human approval requirements.
- Finite resource budgets.
- Research termination conditions.

File:

- `research/registry.json`

Research registration does not imply execution,
scientific validation, or operational authorization.

---

### Added — Experiment Registry

- Six initial experimental plans.
- Experimental design definitions.
- Baseline and evaluation conditions.
- Measurement classifications.
- Validation criteria.
- Execution authorization requirements.
- Observation and result structures.
- Failure and termination records.
- Reproducibility provisions.

File:

- `experiments/registry.json`

The initial experimental plans are not presented as
completed experiments.

---

### Added — Evidence Registry

- 14 initial research claims.
- Claim and evidence separation.
- Evidence source definitions.
- Evidence provenance records.
- Claim assessment structures.
- Counterevidence management.
- Evidence invalidation and reassessment policies.
- Evidence Quality Framework (EQF).
- Eight evidence quality dimensions.
- Explicit uncertainty and scope management.

File:

- `evidence/registry.json`

No experimental evidence or completed claim assessment
is asserted by the initial registry structure alone.

---

### Added — Reasoning Asset Architecture

- Persistent reasoning identifiers.
- Research question provenance.
- Explicit assumption records.
- Documented reasoning summaries.
- Reasoning topology structures.
- Counterargument records.
- Alternative reasoning paths.
- Decision records.
- Reasoning lineage.
- Reasoning revision history.
- Reasoning reuse conditions.
- Resource usage records.
- Negative reasoning preservation.

File:

- `reasoning/registry.json`

The architecture preserves documented and reviewable
reasoning assets, rather than private model computation
or hidden internal reasoning.

---

### Added — Human Research Governance

- Initial founding researcher entry.
- Human research role definitions.
- Research responsibility boundaries.
- Human approval requirements.
- Human termination authority.
- Human absence and continuity principles.

File:

- `researchers/human-registry.json`

Final institutional authority remains with the human
research director.

---

### Added — AI Research Agent Architecture

Defined five initial functional research agents.

| Agent ID | Research Function |
|---|---|
| gpt-architect | Structural design |
| claude-review | Critical review |
| gemini-search | External information research |
| local-archive | Knowledge retrieval |
| validation-agent | Structural validation |

Additional structures include:

- Role and model separation.
- Model and tool binding records.
- Capability Assessment Framework (ACF).
- Candidate permission profiles.
- Default-deny authorization.
- Task-specific human authorization.
- Finite resource budgets.
- Bounded task sessions.
- Temporary research formations.
- Three illustrative formation templates.
- Communication boundaries.
- Termination and stop-confirmation records.
- Model replacement and reassessment policies.

Files:

- `agents/registry.json`
- `agents/collaboration-policy.md`

The defined research agents represent functional roles,
not independently operating AI systems or employees.

---

### Added — Knowledge Attribution Network

- Knowledge origin records.
- Human contribution records.
- AI assistance records.
- Structural lineage management.
- Contribution Assessment Framework (CAF).
- Knowledge reference event structures.
- Knowledge Transit Passport integration design.
- Resource attribution structures.
- Value circulation structures.
- Usage condition management.
- Attribution dispute resolution.
- Revision and correction policies.

File:

- `attribution/registry.json`

The attribution architecture does not automatically
establish legal authorship, ownership, licensing rights,
or financial obligations.

---

### Added — Open Research Interface

- Machine-readable access manifest.
- Research resource discovery information.
- Public research architecture descriptions.
- Knowledge usage condition declarations.
- Semantic integrity principles.
- External agent authority boundaries.
- Knowledge attribution guidance.
- Human and machine interface separation.

File:

- `.well-known/kazene-access.json`

The access manifest is an experimental specification.

Automatic discovery, interpretation, compliance,
and external enforcement are not guaranteed.

---

### Added — JSON Schema Validation

Introduced six core JSON Schemas based on
JSON Schema Draft 2020-12.

Files:

- `schemas/concept.schema.json`
- `schemas/research.schema.json`
- `schemas/experiment.schema.json`
- `schemas/evidence.schema.json`
- `schemas/reasoning.schema.json`
- `schemas/agent.schema.json`

Validation targets include:

- Required fields.
- Data types.
- Identifier formats.
- Research status classifications.
- Conditional record requirements.
- Evidence and assessment structures.
- Reasoning reuse conditions.
- Agent authorization structures.
- Resource budget definitions.
- Termination record requirements.

---

### Added — Self-Validation Engine

Introduced the initial deterministic Python validator.

File:

- `scripts/validate.py`

Validation layers:

| Layer | Scope |
|---|---|
| V1 | Syntax Validation |
| V2 | JSON Schema Validation |
| V3 | Cross-Registry Reference Validation |
| V4 | Structural Policy Validation |

Implemented validation mechanisms include:

- JSON and YAML parsing.
- Duplicate key detection.
- Record-level default inheritance.
- Registry count validation.
- Identifier uniqueness checks.
- Cross-registry reference validation.
- Concept graph consistency checks.
- Research and experiment relationship checks.
- Claim and evidence reference checks.
- Reasoning topology validation.
- Derivation lineage cycle detection.
- Human approval record checks.
- Agent authorization checks.
- Resource budget consistency checks.
- Access manifest policy checks.

Scientific validity, semantic interpretation,
and approval authenticity remain outside the scope
of automatic structural validation.

---

### Added — Continuous Integration

Introduced GitHub Actions-based structural validation.

File:

- `.github/workflows/validate.yml`

Features:

- Validation on push.
- Validation on pull request.
- Manual validation execution.
- Read-only repository permissions.
- Fixed dependency versions.
- Python syntax checking.
- Automatic structural validation.
- Validation report artifacts.
- Workflow execution summaries.
- Bounded execution time.
- Limited report retention.

Initial CI validation was reported successful
by the repository maintainer.

The successful workflow establishes conformity
with the implemented validation checks at the
tested repository revision.

It does not establish scientific validation
of the institute's research hypotheses.

---

### Added — Human Research Interface

Introduced the initial public research institute page.

File:

- `docs/index.md`

Content includes:

- Institutional identity.
- Research mission and philosophy.
- Six research domains.
- Research project descriptions.
- Ten-layer research architecture.
- Human-AI research collaboration.
- Reasoning asset management.
- Negative knowledge.
- Research integrity.
- Knowledge attribution.
- Reference economy.
- Open research interfaces.
- Development roadmap.
- Research limitations.
- International research statement.

GitHub Pages deployment remains a separate
configuration and verification task.

---

### Architecture Snapshot

Initial v0.1.0 design inventory:

| Component | Count |
|---|---:|
| Research Domains | 6 |
| Concept Nodes | 25 |
| Concept Relationships | 100 |
| Research Projects | 12 |
| Research Hypotheses | 14 |
| Experimental Plans | 6 |
| Research Claims | 14 |
| Human Researcher Entries | 1 |
| AI Research Functions | 5 |
| Formation Templates | 3 |
| Architecture Layers | 10 |
| JSON Schemas | 6 |
| Automated Validation Layers | 4 |

These counts describe the initial architecture,
not independently validated research achievements.

---

### Security and Governance

- Human final authority preserved.
- AI capability separated from execution authority.
- Default-deny authorization adopted.
- Automatic authority expansion prohibited.
- Continuous AI operation not required.
- Task-specific resource limitations defined.
- External agent authority restricted.
- Private internal reasoning collection excluded
  from the research architecture.
- Research registration separated from activation.
- Structural validation separated from scientific validation.
- Knowledge reference separated from payment obligations.
- Automatic financial commitments excluded
  from the initial implementation.

These are structural governance provisions.
Runtime enforcement requires separate implementation
and verification.

---

### Design Principles

This release establishes the following principles:

- Human Authority.
- Question First.
- Structure First.
- Traceability.
- Verifiability.
- Reproducibility.
- Interoperability.
- Resource Efficiency.
- Knowledge Circulation.
- Sustainability.

---

### Known Limitations

- Early-stage independent research initiative.
- No permanent AI research agent network.
- No verified autonomous orchestration engine.
- No runtime permission enforcement engine.
- No cryptographic approval authentication.
- No implemented automatic royalty settlement.
- No guarantee of external AI discovery.
- No guarantee of external policy compliance.
- No complete integration of existing research assets.
- Limited automated validation coverage.
- Scientific hypotheses require separate evaluation.
- Public website deployment requires verification.

---

### Release Significance

Version 0.1.0 establishes the structural foundation
of Kazene Research Institute.

Its primary purpose is not to maximize research output,
but to establish a persistent, reviewable, extensible,
and machine-readable research environment.

The institute can preserve its research structure
without requiring continuous human or AI operation.

---

## Versioning Policy

### MAJOR

Fundamental changes to institutional architecture,
core governance, or compatibility boundaries.

### MINOR

Backward-compatible research architecture extensions,
new registries, research functions, or protocols.

### PATCH

Corrections, documentation improvements,
validation refinements, and compatible fixes.

Research maturity is managed independently
from architecture version numbers.

---

## Release Philosophy

Structure First.

Self-Validation Second.

Human-Directed Evolution Third.

Persistent Structure, Temporary Agents.

Sustainable Intelligence over Maximum Intelligence.

---

Kazene Research Institute (KRI)

Established: December 2026

Founding Director: 風の仙人 / Kazene

Human-directed, AI-assisted.

Human Questions. AI Reasoning. Shared Intelligence.
