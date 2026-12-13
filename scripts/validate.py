#!/usr/bin/env python3
"""
Kazene Research Institute
Self-Validation Engine v0.1.0

Validation layers:
    V1 - Syntax validation
    V2 - JSON Schema validation
    V3 - Cross-registry reference validation
    V4 - Structural policy validation

Scientific validity, semantic correctness, approval authenticity,
and runtime enforcement require separate verification.

Dependencies:
    pip install jsonschema PyYAML

Usage:
    python scripts/validate.py
    python scripts/validate.py --root .
    python scripts/validate.py --as-of 2026-12-13T00:00:00Z
"""

from __future__ import annotations

import argparse
import json
import math
import sys

from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import yaml
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError as exc:
    print(f"[ERROR] Missing dependency: {exc}", file=sys.stderr)
    print(
        "Install with: python -m pip install jsonschema PyYAML",
        file=sys.stderr,
    )
    sys.exit(2)


VERSION = "0.1.0"
INSTITUTE_ID = "kri-001"
HUMAN_DIRECTOR = "human-director"

ROOT = Path(__file__).resolve().parents[1]

DATA_FILES = {
    "identity": "institute/identity.json",
    "mission": "institute/mission.yaml",
    "concepts": "concepts/registry.json",
    "graph": "concepts/concept-graph.json",
    "research": "research/registry.json",
    "experiments": "experiments/registry.json",
    "evidence": "evidence/registry.json",
    "reasoning": "reasoning/registry.json",
    "humans": "researchers/human-registry.json",
    "agents": "agents/registry.json",
    "attribution": "attribution/registry.json",
    "access": ".well-known/kazene-access.json",
}

SCHEMA_FILES = {
    "concepts": "schemas/concept.schema.json",
    "research": "schemas/research.schema.json",
    "experiments": "schemas/experiment.schema.json",
    "evidence": "schemas/evidence.schema.json",
    "reasoning": "schemas/reasoning.schema.json",
    "agents": "schemas/agent.schema.json",
}

DEFAULT_MODELS = {
    "research": ("research_defaults", "projects"),
    "experiments": ("experiment_defaults", "experiments"),
    "evidence": ("claim_defaults", "claims"),
    "reasoning": ("record_defaults", "records"),
    "agents": ("agent_defaults", "agents"),
}

REQUIRED_DOCUMENTS = [
    "README.md",
    "CHARTER.md",
    "agents/collaboration-policy.md",
    "docs/index.md",
]

RESEARCH_STATUSES = {
    "proposed",
    "hypothesis",
    "draft",
    "experimental",
    "validated",
    "refuted",
    "deprecated",
    "archived",
}

LAYERS = {
    "L1": "institute/mission.yaml",
    "L2": "concepts/concept-graph.json",
    "L3": "research/registry.json",
    "L4": "experiments/registry.json",
    "L5": "evidence/registry.json",
    "L6": "reasoning/registry.json",
    "L7": "researchers/human-registry.json",
    "L8": "agents/registry.json",
    "L9": "attribution/registry.json",
    "L10": ".well-known/kazene-access.json",
}

PERMISSION_CATEGORIES = {
    "view",
    "summarize",
    "quote",
    "translate",
    "redistribute",
    "modify",
    "external-response",
    "commercial-use",
    "model-training",
    "automated-retrieval",
}

PERMISSION_STATUSES = {
    "allowed",
    "conditional",
    "prohibited",
    "unspecified",
}

BUDGET_FIELDS = {
    "maximum_human_time_seconds",
    "maximum_model_invocations",
    "maximum_input_tokens",
    "maximum_output_tokens",
    "maximum_elapsed_time_seconds",
    "maximum_energy_wh",
    "maximum_financial_cost",
    "maximum_coordination_rounds",
}

ADDITIVE_BUDGET_FIELDS = {
    "maximum_human_time_seconds",
    "maximum_model_invocations",
    "maximum_input_tokens",
    "maximum_output_tokens",
    "maximum_energy_wh",
    "maximum_financial_cost",
}

USAGE_TO_BUDGET = {
    "human_time_seconds": "maximum_human_time_seconds",
    "model_invocations": "maximum_model_invocations",
    "input_tokens": "maximum_input_tokens",
    "output_tokens": "maximum_output_tokens",
    "elapsed_time_seconds": "maximum_elapsed_time_seconds",
    "estimated_energy_wh": "maximum_energy_wh",
    "measured_energy_wh": "maximum_energy_wh",
    "financial_cost": "maximum_financial_cost",
    "coordination_rounds": "maximum_coordination_rounds",
}

SUPPORT_RELATIONSHIPS = {
    "supports",
    "partially_supports",
}

ACTIVE_SESSION_STATUSES = {
    "authorized",
    "active",
    "paused",
}

TERMINAL_SESSION_STATUSES = {
    "completed",
    "failed",
    "terminated",
}

DERIVATION_RELATIONSHIPS = {
    "derived_from",
    "extends",
    "revises",
    "translates",
    "summarizes",
    "combines",
    "corrects",
    "supersedes",
}


def reject_json_constant(value: str) -> None:
    raise ValueError(f"Non-standard JSON constant: {value}")


def unique_json_object(pairs: list) -> dict:
    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")

        result[key] = value

    return result


class UniqueYamlLoader(yaml.SafeLoader):
    """Safe YAML loader that rejects duplicate mapping keys."""


def construct_unique_yaml_mapping(loader, node):
    loader.flatten_mapping(node)
    result = {}

    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)

        if key in result:
            raise ValueError(f"Duplicate YAML key: {key}")

        result[key] = loader.construct_object(value_node)

    return result


UniqueYamlLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    construct_unique_yaml_mapping,
)


def parse_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None

    try:
        result = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if result.tzinfo is None:
            return None

        return result.astimezone(timezone.utc)

    except ValueError:
        return None


def nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def finite_number(value: Any) -> bool:
    if isinstance(value, bool):
        return False

    if isinstance(value, int):
        return True

    return isinstance(value, float) and math.isfinite(value)


def version_tuple(value: Any) -> tuple | None:
    if not isinstance(value, str):
        return None

    parts = value.split(".")

    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        return None

    return tuple(int(p) for p in parts)


def is_within(root: Path, target: Path) -> bool:
    try:
        target.relative_to(root)
        return True
    except ValueError:
        return False


class KRIValidator:

    def __init__(self, root: Path, as_of: datetime):
        self.root = root.resolve()
        self.as_of = as_of

        self.data: dict[str, dict] = {}
        self.schemas: dict[str, dict] = {}
        self.indexes: dict[str, dict] = {}

        self.errors: list[str] = []
        self.warnings: list[str] = []

        self.check_count = 0
        self.current_layer = "V1"

    def check(
        self,
        condition: bool,
        message: str,
        location: str = "",
    ) -> bool:
        self.check_count += 1

        if not condition:
            prefix = f"[{self.current_layer}]"

            if location:
                prefix += f" [{location}]"

            self.errors.append(f"{prefix} {message}")

        return condition

    def warn(self, message: str) -> None:
        self.warnings.append(
            f"[{self.current_layer}] {message}"
        )

    def object_value(
        self,
        value: Any,
        location: str,
    ) -> dict:
        if not self.check(
            isinstance(value, dict),
            "Expected an object.",
            location,
        ):
            return {}

        return value

    def array_value(
        self,
        value: Any,
        location: str,
    ) -> list:
        if not self.check(
            isinstance(value, list),
            "Expected an array.",
            location,
        ):
            return []

        return value

    def ref_set(
        self,
        value: Any,
        location: str,
    ) -> set[str]:
        items = self.array_value(value, location)

        result = set()

        for item in items:
            if not self.check(
                nonempty_string(item),
                "Reference must be a non-empty string.",
                location,
            ):
                continue

            self.check(
                item not in result,
                f"Duplicate reference: {item}",
                location,
            )

            result.add(item)

        return result

    def resolve_path(
        self,
        relative_path: str,
        must_exist: bool = True,
    ) -> Path | None:
        if not self.check(
            nonempty_string(relative_path),
            "Invalid repository path.",
        ):
            return None

        relative = Path(relative_path)

        if not self.check(
            not relative.is_absolute(),
            f"Absolute repository path is not allowed: {relative_path}",
        ):
            return None

        target = (self.root / relative).resolve()

        if not self.check(
            is_within(self.root, target),
            f"Path escapes repository root: {relative_path}",
        ):
            return None

        if must_exist and not self.check(
            target.is_file(),
            f"Required file not found: {relative_path}",
        ):
            return None

        return target

    def read_document(
        self,
        relative_path: str,
    ) -> dict | None:
        target = self.resolve_path(relative_path)

        if target is None:
            return None

        try:
            content = target.read_text(encoding="utf-8")

            if target.suffix in {".yaml", ".yml"}:
                document = yaml.load(
                    content,
                    Loader=UniqueYamlLoader,
                )
            else:
                document = json.loads(
                    content,
                    object_pairs_hook=unique_json_object,
                    parse_constant=reject_json_constant,
                )

            if not self.check(
                isinstance(document, dict),
                "Root document must be an object.",
                relative_path,
            ):
                return None

            return document

        except (
            OSError,
            UnicodeError,
            ValueError,
            TypeError,
            yaml.YAMLError,
        ) as exc:
            self.check(
                False,
                f"Unable to parse document: {exc}",
                relative_path,
            )

            return None

    # ---------------------------------------------------------
    # V1: Syntax and required files
    # ---------------------------------------------------------

    def load_files(self) -> None:
        self.current_layer = "V1"

        for key, relative_path in DATA_FILES.items():
            document = self.read_document(relative_path)

            if document is not None:
                self.data[key] = document

        for key, relative_path in SCHEMA_FILES.items():
            document = self.read_document(relative_path)

            if document is not None:
                self.schemas[key] = document

        for relative_path in REQUIRED_DOCUMENTS:
            self.resolve_path(relative_path)

    # ---------------------------------------------------------
    # V2: JSON Schema validation
    # ---------------------------------------------------------

    def apply_defaults(self) -> None:
        """
        Apply shallow record-level inheritance.

        Explicit record values override registry defaults.
        The source JSON files are never modified.
        """

        for registry_key, model in DEFAULT_MODELS.items():
            defaults_key, collection_key = model

            registry = self.data[registry_key]

            defaults = registry.get(defaults_key)
            records = registry.get(collection_key)

            if not isinstance(defaults, dict):
                continue

            if not isinstance(records, list):
                continue

            registry[collection_key] = [
                {**defaults, **record}
                if isinstance(record, dict)
                else record
                for record in records
            ]

    def validate_schemas(self) -> None:
        self.current_layer = "V2"

        self.apply_defaults()

        for registry_key, schema in self.schemas.items():
            schema_path = SCHEMA_FILES[registry_key]

            try:
                Draft202012Validator.check_schema(schema)

                self.check(
                    True,
                    "Schema definition is valid.",
                    schema_path,
                )

                validator = Draft202012Validator(
                    schema,
                    format_checker=FormatChecker(),
                )

                errors = sorted(
                    validator.iter_errors(
                        self.data[registry_key]
                    ),
                    key=lambda e: (
                        tuple(map(str, e.absolute_path)),
                        e.message,
                    ),
                )

                if not errors:
                    self.check(
                        True,
                        "Registry conforms to schema.",
                        DATA_FILES[registry_key],
                    )

                for error in errors:
                    path = "/".join(
                        map(str, error.absolute_path)
                    )

                    location = DATA_FILES[registry_key]

                    if path:
                        location += f"#/{path}"

                    self.check(
                        False,
                        error.message,
                        location,
                    )

            except Exception as exc:
                self.check(
                    False,
                    f"Schema validation failed: {exc}",
                    schema_path,
                )

    # ---------------------------------------------------------
    # V3: Registry indexes
    # ---------------------------------------------------------

    def make_index(
        self,
        name: str,
        records: Any,
        expected_count: Any = None,
        count_required: bool = False,
    ) -> dict:
        records = self.array_value(records, name)

        if count_required or expected_count is not None:
            self.check(
                type(expected_count) is int
                and expected_count == len(records),
                (
                    f"Count mismatch: declared={expected_count}, "
                    f"actual={len(records)}"
                ),
                name,
            )

        index = {}

        for position, record in enumerate(records):
            location = f"{name}[{position}]"

            record = self.object_value(record, location)
            identifier = record.get("id")

            if not self.check(
                nonempty_string(identifier),
                "Record has no valid ID.",
                location,
            ):
                continue

            if not self.check(
                identifier not in index,
                f"Duplicate ID: {identifier}",
                name,
            ):
                continue

            index[identifier] = record

        self.indexes[name] = index
        return index

    def index_collection(
        self,
        name: str,
        container: dict,
        collection: str,
        count_field: str | None = None,
    ) -> dict:
        return self.make_index(
            name,
            container.get(collection),
            container.get(count_field) if count_field else None,
            count_required=count_field is not None,
        )

    def build_indexes(self) -> None:
        self.current_layer = "V3"

        identity = self.data["identity"]
        concepts = self.data["concepts"]
        graph = self.data["graph"]
        research = self.data["research"]
        experiments = self.data["experiments"]
        evidence = self.data["evidence"]
        reasoning = self.data["reasoning"]
        humans = self.data["humans"]
        agents = self.data["agents"]
        attribution = self.data["attribution"]

        self.index_collection(
            "domains", identity, "research_domains"
        )

        self.index_collection(
            "concepts", concepts, "concepts", "concept_count"
        )

        self.index_collection(
            "graph_nodes", graph, "nodes", "node_count"
        )

        self.index_collection(
            "graph_edges", graph, "edges", "edge_count"
        )

        projects = self.index_collection(
            "research", research, "projects", "project_count"
        )

        self.index_collection(
            "research_groups", research, "research_groups"
        )

        hypotheses = []

        for project_id, project in projects.items():
            items = self.array_value(
                project.get("hypotheses"),
                project_id,
            )

            for hypothesis in items:
                if isinstance(hypothesis, dict):
                    hypotheses.append(
                        {
                            **hypothesis,
                            "_research_ref": project_id,
                        }
                    )
                else:
                    self.check(
                        False,
                        "Invalid hypothesis record.",
                        project_id,
                    )

        self.make_index("hypotheses", hypotheses)

        self.index_collection(
            "experiments",
            experiments,
            "experiments",
            "experiment_count",
        )

        self.index_collection(
            "claims", evidence, "claims", "claim_count"
        )

        self.index_collection(
            "evidence", evidence, "evidence", "evidence_count"
        )

        self.index_collection(
            "assessments",
            evidence,
            "assessments",
            "assessment_count",
        )

        self.index_collection(
            "reasoning", reasoning, "records", "record_count"
        )

        self.index_collection(
            "humans", humans, "researchers", "researcher_count"
        )

        self.index_collection(
            "human_roles", humans, "role_definitions"
        )

        self.index_collection(
            "agents", agents, "agents", "agent_count"
        )

        self.index_collection(
            "agent_roles", agents, "role_definitions"
        )

        self.index_collection(
            "permissions", agents, "permission_profiles"
        )

        self.index_collection(
            "formation_templates", agents, "formation_templates"
        )

        nested_agent_collections = [
            (
                "bindings",
                "model_binding_policy",
                "bindings",
                "binding_count",
            ),
            (
                "authorizations",
                "authorization_registry",
                "authorizations",
                "authorization_count",
            ),
            (
                "sessions",
                "task_session_model",
                "sessions",
                "session_count",
            ),
            (
                "formations",
                "swarm_coordination",
                "formations",
                "formation_count",
            ),
            (
                "capability_assessments",
                "capability_assessment",
                "assessments",
                "assessment_count",
            ),
        ]

        for name, parent, collection, count in nested_agent_collections:
            container = self.object_value(
                agents.get(parent),
                parent,
            )

            self.index_collection(
                name, container, collection, count
            )

        self.index_collection(
            "attribution",
            attribution,
            "records",
            "record_count",
        )

        nested_attribution_collections = [
            (
                "lineage",
                "lineage_network",
                "edges",
                "edge_count",
            ),
            (
                "references",
                "reference_event_registry",
                "events",
                "event_count",
            ),
            (
                "passports",
                "knowledge_transit",
                "passports",
                "passport_count",
            ),
            (
                "value_events",
                "value_circulation",
                "value_events",
                "value_event_count",
            ),
            (
                "disputes",
                "dispute_resolution",
                "disputes",
                "dispute_count",
            ),
        ]

        for name, parent, collection, count in (
            nested_attribution_collections
        ):
            container = self.object_value(
                attribution.get(parent),
                parent,
            )

            self.index_collection(
                name, container, collection, count
            )

    def require_ref(
        self,
        reference: Any,
        target: str,
        location: str,
        optional: bool = False,
    ) -> bool:
        if reference is None and optional:
            return True

        return self.check(
            isinstance(reference, str)
            and reference in self.indexes.get(target, {}),
            f"Unresolved {target} reference: {reference!r}",
            location,
        )

    def require_refs(
        self,
        references: Any,
        target: str,
        location: str,
    ) -> None:
        for reference in self.ref_set(references, location):
            self.require_ref(reference, target, location)

    def get_record(
        self,
        target: str,
        reference: Any,
    ) -> dict:
        if not isinstance(reference, str):
            return {}

        return self.indexes.get(target, {}).get(reference, {})

    def check_common_refs(
        self,
        record: dict,
        location: str,
    ) -> None:
        singular = {
            "domain_id": "domains",
            "primary_concept": "concepts",
            "research_ref": "research",
            "hypothesis_ref": "hypotheses",
            "claim_ref": "claims",
            "agent_ref": "agents",
            "binding_ref": "bindings",
            "model_binding_ref": "bindings",
            "authorization_ref": "authorizations",
            "session_ref": "sessions",
            "attribution_ref": "attribution",
            "responsible_researcher": "humans",
            "replication_of": "experiments",
        }

        plural = {
            "concept_refs": "concepts",
            "related_concepts": "concepts",
            "research_domain_refs": "domains",
            "research_refs": "research",
            "project_refs": "research",
            "hypothesis_refs": "hypotheses",
            "claim_refs": "claims",
            "experiment_refs": "experiments",
            "evidence_refs": "evidence",
            "counterevidence_refs": "evidence",
            "capability_evidence_refs": "evidence",
            "assessment_refs": "assessments",
            "reasoning_refs": "reasoning",
            "parent_reasoning_refs": "reasoning",
            "agent_refs": "agents",
            "complementary_agent_refs": "agents",
            "authorization_refs": "authorizations",
            "active_authorization_refs": "authorizations",
            "session_refs": "sessions",
            "attribution_refs": "attribution",
            "related_attribution_refs": "attribution",
        }

        for field, target in singular.items():
            if field in record:
                self.require_ref(
                    record[field],
                    target,
                    f"{location}.{field}",
                    optional=True,
                )

        for field, target in plural.items():
            if field in record:
                self.require_refs(
                    record[field],
                    target,
                    f"{location}.{field}",
                )

    # ---------------------------------------------------------
    # V3: Identity and architecture
    # ---------------------------------------------------------

    def validate_identity(self) -> None:
        for key, document in self.data.items():
            if key == "identity" or "institute_id" in document:
                self.check(
                    document.get("institute_id") == INSTITUTE_ID,
                    "Institute ID mismatch.",
                    DATA_FILES[key],
                )

        self.check(
            HUMAN_DIRECTOR in self.indexes["humans"],
            "Founding director is missing.",
            "human registry",
        )

        collisions = (
            set(self.indexes["humans"])
            & set(self.indexes["agents"])
        )

        self.check(
            not collisions,
            f"Human/agent ID collision: {sorted(collisions)}",
        )

        architecture = self.object_value(
            self.data["identity"].get("architecture"),
            "identity.architecture",
        )

        identity_layers = self.make_index(
            "identity_layers",
            architecture.get("layers"),
            architecture.get("layer_count"),
            count_required=True,
        )

        self.check(
            set(identity_layers) == set(LAYERS),
            "Identity must define the ten KRI layers.",
        )

        access_layers = self.make_index(
            "access_layers",
            self.data["access"].get("knowledge_layers"),
        )

        self.check(
            set(access_layers) == set(identity_layers),
            "Identity/access architecture mismatch.",
        )

        for layer_id, expected_path in LAYERS.items():
            layer = access_layers.get(layer_id, {})

            self.check(
                layer.get("path") == expected_path,
                f"Unexpected access layer path: {layer_id}",
            )

            self.resolve_path(expected_path)

            for path in self.array_value(
                layer.get("additional_refs", []),
                layer_id,
            ):
                self.resolve_path(path)

    # ---------------------------------------------------------
    # V3: Concept graph
    # ---------------------------------------------------------

    def validate_concepts(self) -> None:
        concepts = self.indexes["concepts"]
        nodes = self.indexes["graph_nodes"]
        edges = self.indexes["graph_edges"]

        self.check(
            set(concepts) == set(nodes),
            "Concept registry and graph nodes differ.",
        )

        expected_pairs = set()

        for concept_id, concept in concepts.items():
            self.check_common_refs(concept, concept_id)

            node = nodes.get(concept_id, {})

            self.check(
                node.get("domain_id") == concept.get("domain_id"),
                "Concept graph domain mismatch.",
                concept_id,
            )

            for target in self.ref_set(
                concept.get("related_concepts", []),
                concept_id,
            ):
                self.check(
                    concept_id != target,
                    "Concept self-reference is not allowed.",
                    concept_id,
                )

                expected_pairs.add((concept_id, target))

        allowed_types = self.data["graph"].get(
            "relationship_types",
            {},
        )

        if isinstance(allowed_types, dict):
            allowed_types = set(allowed_types)
        else:
            allowed_types = self.ref_set(
                allowed_types,
                "graph.relationship_types",
            )

        actual_pairs = set()
        typed_edges = set()

        for edge_id, edge in edges.items():
            source = edge.get("source")
            target = edge.get("target")
            relation = edge.get("type")

            source_ok = self.require_ref(
                source, "concepts", edge_id
            )

            target_ok = self.require_ref(
                target, "concepts", edge_id
            )

            relation_ok = self.check(
                isinstance(relation, str)
                and relation in allowed_types,
                f"Unknown concept relationship: {relation!r}",
                edge_id,
            )

            if not (source_ok and target_ok and relation_ok):
                continue

            self.check(
                source != target,
                "Graph self-reference is not allowed.",
                edge_id,
            )

            triple = (source, target, relation)

            self.check(
                triple not in typed_edges,
                "Duplicate concept graph edge.",
                edge_id,
            )

            typed_edges.add(triple)
            actual_pairs.add((source, target))

            self.check_common_refs(edge, edge_id)

        for source, target in sorted(
            expected_pairs - actual_pairs
        ):
            self.check(
                False,
                f"Missing concept graph edge: {source} -> {target}",
            )

        for source, target in sorted(
            actual_pairs - expected_pairs
        ):
            self.check(
                False,
                f"Unregistered concept relation: {source} -> {target}",
            )

    # ---------------------------------------------------------
    # V3: Research projects and hypotheses
    # ---------------------------------------------------------

    def validate_research(self) -> None:
        projects = self.indexes["research"]
        groups = self.indexes["research_groups"]

        for project_id, project in projects.items():
            self.check_common_refs(project, project_id)

            primary = project.get("primary_concept")

            self.check(
                primary in project.get("concept_refs", []),
                "Primary concept must occur in concept_refs.",
                project_id,
            )

            concept = self.get_record("concepts", primary)

            if concept:
                self.check(
                    concept.get("domain_id")
                    == project.get("domain_id"),
                    "Primary concept domain mismatch.",
                    project_id,
                )

            for experiment_ref in project.get(
                "experiment_refs", []
            ):
                experiment = self.get_record(
                    "experiments", experiment_ref
                )

                if experiment:
                    self.check(
                        experiment.get("research_ref") == project_id,
                        "Experiment belongs to another project.",
                        project_id,
                    )

        for hypothesis_id, hypothesis in (
            self.indexes["hypotheses"].items()
        ):
            self.check_common_refs(
                hypothesis,
                hypothesis_id,
            )

        grouped_projects = set()

        for group_id, group in groups.items():
            self.check_common_refs(group, group_id)

            refs = self.ref_set(
                group.get("project_refs", []),
                group_id,
            )

            for project_ref in refs:
                project = self.get_record(
                    "research", project_ref
                )

                if project:
                    self.check(
                        project.get("domain_id")
                        == group.get("domain_id"),
                        "Research group domain mismatch.",
                        group_id,
                    )

                grouped_projects.add(project_ref)

        self.check(
            set(projects) <= grouped_projects,
            "One or more research projects have no research group.",
        )

    # ---------------------------------------------------------
    # V3: Experiments
    # ---------------------------------------------------------

    def validate_experiments(self) -> None:
        replication_edges = []

        for experiment_id, experiment in (
            self.indexes["experiments"].items()
        ):
            self.check_common_refs(experiment, experiment_id)

            research_ref = experiment.get("research_ref")

            for hypothesis_ref in experiment.get(
                "hypothesis_refs", []
            ):
                hypothesis = self.get_record(
                    "hypotheses", hypothesis_ref
                )

                if hypothesis:
                    self.check(
                        hypothesis.get("_research_ref")
                        == research_ref,
                        "Hypothesis belongs to another project.",
                        experiment_id,
                    )

            metrics = experiment.get("metrics", [])

            metric_ids = set()

            for metric in metrics:
                metric_id = metric["id"]

                self.check(
                    metric_id not in metric_ids,
                    f"Duplicate metric ID: {metric_id}",
                    experiment_id,
                )

                metric_ids.add(metric_id)

            metric_index = {
                metric["id"]: metric
                for metric in metrics
            }

            for measurement in experiment.get(
                "measurements", []
            ):
                metric_id = measurement.get("metric_id")

                if self.check(
                    metric_id in metric_ids,
                    f"Unknown measurement metric: {metric_id}",
                    experiment_id,
                ):
                    self.check(
                        measurement.get("unit")
                        == metric_index[metric_id].get("unit"),
                        "Measurement unit differs from metric unit.",
                        experiment_id,
                    )

            self.check_time_order(
                experiment.get("started_at"),
                experiment.get("completed_at"),
                experiment_id,
            )

            parent = experiment.get("replication_of")

            if isinstance(parent, str):
                replication_edges.append(
                    (experiment_id, parent)
                )

        self.check_acyclic(
            replication_edges,
            "Experiment replication lineage",
        )

    # ---------------------------------------------------------
    # V3: Claims, evidence and assessment
    # ---------------------------------------------------------

    def validate_evidence(self) -> None:
        for claim_id, claim in self.indexes["claims"].items():
            self.check_common_refs(claim, claim_id)

            hypothesis = self.get_record(
                "hypotheses",
                claim.get("hypothesis_ref"),
            )

            if hypothesis:
                self.check(
                    hypothesis.get("_research_ref")
                    == claim.get("research_ref"),
                    "Claim and hypothesis project mismatch.",
                    claim_id,
                )

                self.check(
                    hypothesis.get("statement")
                    == claim.get("statement"),
                    "Canonical hypothesis statement differs.",
                    claim_id,
                )

            for assessment_ref in claim.get(
                "assessment_refs", []
            ):
                assessment = self.get_record(
                    "assessments", assessment_ref
                )

                if assessment:
                    self.check(
                        assessment.get("claim_ref") == claim_id,
                        "Assessment refers to another claim.",
                        claim_id,
                    )

        evidence_lineage = []
        assessment_lineage = []

        for evidence_id, evidence in (
            self.indexes["evidence"].items()
        ):
            self.check_common_refs(evidence, evidence_id)

            parent = evidence.get("supersedes")

            if parent is not None:
                self.require_ref(
                    parent, "evidence", evidence_id
                )

                if isinstance(parent, str):
                    evidence_lineage.append(
                        (evidence_id, parent)
                    )

            self.require_refs(
                evidence.get("correction_refs", []),
                "evidence",
                evidence_id,
            )

            quality = evidence.get(
                "quality_assessment", {}
            )

            if quality:
                self.check_dimension_ids(
                    quality.get("dimensions", []),
                    "dimension_id",
                    evidence_id,
                )

            source = evidence.get("source", {})

            if (
                evidence.get("evidence_type")
                == "experimental-result"
                or source.get("source_type")
                == "internal-experiment"
            ):
                refs = evidence.get("experiment_refs", [])

                self.check(
                    bool(refs),
                    "Internal experiment evidence needs experiment refs.",
                    evidence_id,
                )

                for experiment_ref in refs:
                    experiment = self.get_record(
                        "experiments", experiment_ref
                    )

                    if not experiment:
                        continue

                    self.check(
                        experiment.get("execution_status")
                        not in {"planned", "approved"}
                        and experiment.get("started_at") is not None,
                        "Unexecuted experiment cannot be evidence.",
                        evidence_id,
                    )

                    self.check(
                        bool(experiment.get("observations"))
                        or bool(experiment.get("measurements"))
                        or experiment.get("actual_result") is not None
                        or experiment.get("failure_record") is not None,
                        "Experiment has no documented outcome.",
                        evidence_id,
                    )

        for assessment_id, assessment in (
            self.indexes["assessments"].items()
        ):
            self.check_common_refs(
                assessment,
                assessment_id,
            )

            relationships = set()

            for link in assessment.get("evidence_links", []):
                evidence_ref = link.get("evidence_ref")

                self.require_ref(
                    evidence_ref,
                    "evidence",
                    assessment_id,
                )

                key = (
                    evidence_ref,
                    link.get("relationship"),
                    link.get("applicable_scope"),
                )

                self.check(
                    key not in relationships,
                    "Duplicate evidence relationship.",
                    assessment_id,
                )

                relationships.add(key)

            parent = assessment.get("supersedes")

            if parent is not None:
                self.require_ref(
                    parent,
                    "assessments",
                    assessment_id,
                )

                if isinstance(parent, str):
                    assessment_lineage.append(
                        (assessment_id, parent)
                    )

        self.check_acyclic(
            evidence_lineage,
            "Evidence supersession lineage",
        )

        self.check_acyclic(
            assessment_lineage,
            "Assessment supersession lineage",
        )

    # ---------------------------------------------------------
    # V3: Reasoning topology and lineage
    # ---------------------------------------------------------

    def validate_reasoning(self) -> None:
        lineage_edges = []

        for record_id, record in (
            self.indexes["reasoning"].items()
        ):
            self.check_common_refs(record, record_id)

            steps = record.get("reasoning_steps", [])
            step_ids = set()

            for step in steps:
                step_id = step["id"]

                self.check(
                    step_id not in step_ids,
                    f"Duplicate reasoning step: {step_id}",
                    record_id,
                )

                step_ids.add(step_id)

                self.check_common_refs(step, record_id)

            edge_keys = set()

            for edge in record.get("reasoning_edges", []):
                source = edge.get("source")
                target = edge.get("target")
                relation = edge.get("relationship")

                self.check(
                    source in step_ids and target in step_ids,
                    "Unresolved reasoning graph endpoint.",
                    record_id,
                )

                self.check(
                    source != target,
                    "Reasoning graph self-edge.",
                    record_id,
                )

                triple = (source, target, relation)

                self.check(
                    triple not in edge_keys,
                    "Duplicate reasoning edge.",
                    record_id,
                )

                edge_keys.add(triple)

                self.check_common_refs(edge, record_id)

            # Internal topology may contain cycles.
            # Asset derivation and supersession may not.

            for field in ("entry_points", "exit_points"):
                refs = set(record.get(field, []))

                self.check(
                    refs <= step_ids,
                    f"Unresolved local step in {field}.",
                    record_id,
                )

            for path in record.get(
                "alternative_paths", []
            ):
                self.check(
                    set(path.get("step_refs", [])) <= step_ids,
                    "Alternative path references an unknown step.",
                    record_id,
                )

            assumption_ids = set()

            for assumption in record.get("assumptions", []):
                assumption_id = assumption["id"]

                self.check(
                    assumption_id not in assumption_ids,
                    "Duplicate assumption ID.",
                    record_id,
                )

                assumption_ids.add(assumption_id)
                self.check_common_refs(assumption, record_id)

            for step in steps:
                self.check(
                    set(step.get("assumption_refs", []))
                    <= assumption_ids,
                    "Unresolved local assumption reference.",
                    record_id,
                )

            for counterargument in record.get(
                "counterarguments", []
            ):
                self.check_common_refs(
                    counterargument,
                    record_id,
                )

                target = counterargument.get("target_ref", "")

                if target.startswith("STEP-"):
                    self.check(
                        target in step_ids,
                        "Counterargument targets an unknown step.",
                        record_id,
                    )

            for contributor in record.get("contributors", []):
                target = (
                    "humans"
                    if contributor.get("contributor_type") == "human"
                    else "agents"
                )

                self.require_ref(
                    contributor.get("contributor_ref"),
                    target,
                    record_id,
                )

            for field in (
                "parent_reasoning_refs",
                "derived_from",
            ):
                refs = record.get(field, [])

                self.require_refs(
                    refs, "reasoning", record_id
                )

                for parent in refs:
                    lineage_edges.append((record_id, parent))

            parent = record.get("supersedes")

            if parent is not None:
                self.require_ref(
                    parent, "reasoning", record_id
                )

                if isinstance(parent, str):
                    lineage_edges.append(
                        (record_id, parent)
                    )

            self.check_common_refs(
                record.get("conclusion", {}),
                record_id,
            )

            for revision in record.get("revision_history", []):
                before = version_tuple(
                    revision.get("previous_version")
                )

                after = version_tuple(
                    revision.get("new_version")
                )

                self.check(
                    before is not None
                    and after is not None
                    and before < after,
                    "Revision version must advance.",
                    record_id,
                )

        self.check_acyclic(
            lineage_edges,
            "Reasoning asset lineage",
        )

    # ---------------------------------------------------------
    # V3: Human and AI references
    # ---------------------------------------------------------

    def validate_agent_references(self) -> None:
        for human_id, human in self.indexes["humans"].items():
            self.check_common_refs(human, human_id)

            self.require_refs(
                human.get("role_refs", []),
                "human_roles",
                human_id,
            )

        for agent_id, agent in self.indexes["agents"].items():
            self.check_common_refs(agent, agent_id)

            self.require_refs(
                agent.get("role_refs", []),
                "agent_roles",
                agent_id,
            )

            self.require_ref(
                agent.get("candidate_permission_profile_ref"),
                "permissions",
                agent_id,
            )

            self.require_ref(
                agent.get("active_model_binding"),
                "bindings",
                agent_id,
                optional=True,
            )

            self.require_ref(
                agent.get("current_session_ref"),
                "sessions",
                agent_id,
                optional=True,
            )

            self.check(
                agent_id
                not in agent.get("complementary_agent_refs", []),
                "Agent cannot be its own complementary agent.",
                agent_id,
            )

        for collection in (
            "bindings",
            "authorizations",
            "sessions",
            "formations",
            "capability_assessments",
            "formation_templates",
        ):
            for record_id, record in (
                self.indexes[collection].items()
            ):
                self.check_common_refs(record, record_id)

        for binding_id, binding in (
            self.indexes["bindings"].items()
        ):
            self.require_refs(
                binding.get("capability_verification_refs", []),
                "evidence",
                binding_id,
            )

        for template_id, template in (
            self.indexes["formation_templates"].items()
        ):
            members = set(template.get("agent_refs", []))

            for step in template.get("workflow", []):
                if "agent_ref" in step:
                    self.require_ref(
                        step["agent_ref"],
                        "agents",
                        template_id,
                    )

                    self.check(
                        step["agent_ref"] in members,
                        "Workflow agent is not a template member.",
                        template_id,
                    )

                if "human_ref" in step:
                    self.require_ref(
                        step["human_ref"],
                        "humans",
                        template_id,
                    )

    # ---------------------------------------------------------
    # V3: Attribution and asset lineage
    # ---------------------------------------------------------

    def asset_identity(
        self,
        asset: Any,
        location: str,
    ) -> str | None:
        asset = self.object_value(asset, location)

        asset_type = asset.get("asset_type")
        asset_id = asset.get("asset_id")

        type_ok = self.check(
            nonempty_string(asset_type),
            "Missing asset type.",
            location,
        )

        id_ok = self.check(
            nonempty_string(asset_id),
            "Missing asset identifier.",
            location,
        )

        if not (type_ok and id_ok):
            return None

        asset_types = self.data["attribution"].get(
            "asset_types", {}
        )

        self.check(
            asset_type in asset_types,
            f"Unregistered asset type: {asset_type}",
            location,
        )

        registered_types = {
            "concept": "concepts",
            "concept-relationship": "graph_edges",
            "research-project": "research",
            "hypothesis": "hypotheses",
            "experiment": "experiments",
            "claim": "claims",
            "evidence": "evidence",
            "assessment": "assessments",
            "reasoning-record": "reasoning",
        }

        if asset_type in registered_types:
            self.require_ref(
                asset_id,
                registered_types[asset_type],
                location,
            )
        else:
            self.check(
                nonempty_string(asset.get("locator")),
                "External or unregistered asset needs a locator.",
                location,
            )

        if asset.get("content_hash") is not None:
            self.check(
                nonempty_string(asset.get("hash_algorithm")),
                "Content hash requires hash algorithm.",
                location,
            )

        version = asset.get("asset_version") or ""
        locator = asset.get("locator") or ""

        if asset_type in registered_types:
            locator = ""

        return json.dumps(
            [asset_type, asset_id, version, locator],
            ensure_ascii=False,
        )

    def validate_attribution(self) -> None:
        registry = self.data["attribution"]

        contribution_types = registry.get(
            "contribution_types", {}
        )

        for record_id, record in (
            self.indexes["attribution"].items()
        ):
            self.check_common_refs(record, record_id)

            self.asset_identity(
                record.get("asset"),
                record_id,
            )

            contributors = self.array_value(
                record.get("contributors"),
                record_id,
            )

            for contributor in contributors:
                contributor = self.object_value(
                    contributor,
                    record_id,
                )

                kind = contributor.get("contributor_type")
                ref = contributor.get("contributor_ref")

                if kind == "human":
                    self.require_ref(
                        ref, "humans", record_id
                    )
                elif kind == "ai-agent":
                    self.require_ref(
                        ref, "agents", record_id
                    )
                else:
                    self.check(
                        nonempty_string(ref),
                        "External contributor needs an identity ref.",
                        record_id,
                    )

                types = self.ref_set(
                    contributor.get("contribution_types", []),
                    record_id,
                )

                self.check(
                    types <= set(contribution_types),
                    "Unknown contribution type.",
                    record_id,
                )

                if kind in {"ai-agent", "external-ai-system"}:
                    self.check(
                        "final-approval" not in types,
                        "AI cannot provide human final approval.",
                        record_id,
                    )

                self.check_common_refs(
                    contributor,
                    record_id,
                )

                if contributor.get(
                    "contribution_status"
                ) == "confirmed":
                    self.check(
                        bool(
                            contributor.get("documented_basis_refs")
                        ),
                        "Confirmed contribution needs documented basis.",
                        record_id,
                    )

                if contributor.get(
                    "contribution_weight"
                ) is not None:
                    self.check(
                        nonempty_string(
                            contributor.get(
                                "weight_assessment_method"
                            )
                        ),
                        "Contribution weight needs an assessment method.",
                        record_id,
                    )

        lineage = []
        triples = set()

        relationship_types = registry.get(
            "lineage_network", {}
        ).get("relationship_types", {})

        for edge_id, edge in self.indexes["lineage"].items():
            source = self.asset_identity(
                edge.get("source_asset"),
                edge_id,
            )

            target = self.asset_identity(
                edge.get("target_asset"),
                edge_id,
            )

            relation = edge.get("relationship")

            relation_ok = self.check(
                isinstance(relation, str)
                and relation in relationship_types,
                "Unknown asset lineage relationship.",
                edge_id,
            )

            if source is None or target is None or not relation_ok:
                continue

            self.check(
                source != target,
                "Asset lineage self-reference.",
                edge_id,
            )

            triple = (source, target, relation)

            self.check(
                triple not in triples,
                "Duplicate asset lineage relationship.",
                edge_id,
            )

            triples.add(triple)

            if relation in DERIVATION_RELATIONSHIPS:
                self.check(
                    bool(edge.get("documented_basis_refs")),
                    "Derivation requires documented basis.",
                    edge_id,
                )

                if edge.get("relationship_status") != "invalidated":
                    lineage.append((source, target))

        self.check_acyclic(
            lineage,
            "Knowledge asset derivation lineage",
        )

        for collection in (
            "references",
            "passports",
            "value_events",
        ):
            for record_id, record in (
                self.indexes[collection].items()
            ):
                self.check_common_refs(record, record_id)

                for field, target in (
                    ("reference_event_refs", "references"),
                    ("transit_passport_ref", "passports"),
                    ("reference_event_ref", "references"),
                    ("origin_attribution_ref", "attribution"),
                ):
                    if field not in record:
                        continue

                    if field.endswith("_refs"):
                        self.require_refs(
                            record[field], target, record_id
                        )
                    else:
                        self.require_ref(
                            record[field],
                            target,
                            record_id,
                            optional=True,
                        )

    # ---------------------------------------------------------
    # V4: Structural policy checks
    # ---------------------------------------------------------

    def require_human_approval(
        self,
        approved_by: Any,
        approved_at: Any,
        location: str,
        current_authority: bool = False,
    ) -> None:
        valid = self.require_ref(
            approved_by, "humans", location
        )

        self.check(
            parse_datetime(approved_at) is not None,
            "Missing or invalid human approval timestamp.",
            location,
        )

        if valid:
            self.check(
                approved_by == HUMAN_DIRECTOR,
                "Final approval must come from human-director.",
                location,
            )

            if current_authority:
                human = self.get_record("humans", approved_by)

                self.check(
                    human.get("approval_status") == "approved",
                    "Current human authority is not approved.",
                    location,
                )

                self.check(
                    human.get("membership_status")
                    in {"registered", "active"},
                    "Current human authority is unavailable.",
                    location,
                )

    def require_budget(
        self,
        budget: Any,
        location: str,
    ) -> bool:
        if not self.check(
            isinstance(budget, dict),
            "Explicit resource budget is required.",
            location,
        ):
            return False

        applicable = BUDGET_FIELDS & set(budget)

        valid = self.check(
            bool(applicable),
            "Budget has no defined resource limit.",
            location,
        )

        for field in sorted(applicable):
            value = budget[field]

            valid = self.check(
                finite_number(value) and value >= 0,
                f"Invalid resource limit: {field}",
                location,
            ) and valid

        if "maximum_financial_cost" in budget:
            currency = budget.get("currency")

            valid = self.check(
                isinstance(currency, str)
                and len(currency) == 3
                and currency.isascii()
                and currency.isalpha()
                and currency.isupper(),
                "Financial budget requires currency.",
                location,
            ) and valid

        return valid

    def compare_budgets(
        self,
        child: Any,
        parent: Any,
        location: str,
    ) -> None:
        if not isinstance(child, dict):
            return

        if not isinstance(parent, dict):
            return

        shared = BUDGET_FIELDS & set(child) & set(parent)

        for field in sorted(shared):
            child_value = child[field]
            parent_value = parent[field]

            if not (
                finite_number(child_value)
                and finite_number(parent_value)
            ):
                continue

            if field == "maximum_financial_cost":
                if not self.check(
                    child.get("currency") == parent.get("currency"),
                    "Budget currency mismatch.",
                    location,
                ):
                    continue

            self.check(
                child_value <= parent_value,
                f"Child budget exceeds parent limit: {field}",
                location,
            )

    def check_budget_usage(
        self,
        usage: Any,
        budget: Any,
        location: str,
    ) -> None:
        if not isinstance(usage, dict):
            return

        if not isinstance(budget, dict):
            return

        for usage_field, budget_field in (
            USAGE_TO_BUDGET.items()
        ):
            if usage_field not in usage:
                continue

            if budget_field not in budget:
                continue

            measurement = usage[usage_field]

            if not isinstance(measurement, dict):
                continue

            value = measurement.get("value")

            if value is None:
                self.warn(
                    f"{location}: usage unavailable for {usage_field}"
                )
                continue

            if measurement.get("measurement_type") == "simulated":
                self.warn(
                    f"{location}: simulated usage is not actual usage."
                )
                continue

            maximum = budget[budget_field]

            if not (
                finite_number(value)
                and finite_number(maximum)
            ):
                continue

            if usage_field == "financial_cost":
                if not self.check(
                    usage.get("currency") == budget.get("currency"),
                    "Resource usage currency mismatch.",
                    location,
                ):
                    continue

            self.check(
                value <= maximum,
                f"Recorded resource limit exceeded: {usage_field}",
                location,
            )

    def validate_research_policy(self) -> None:
        for project_id, project in (
            self.indexes["research"].items()
        ):
            active = project.get("operational_status") == "active"
            authorized = project.get("activation_authorized") is True

            if active or authorized:
                self.require_human_approval(
                    project.get("approved_by"),
                    project.get("approved_at"),
                    project_id,
                    current_authority=True,
                )

                self.require_budget(
                    project.get("resource_budget"),
                    project_id,
                )

                self.check(
                    project.get("approval_status") == "approved"
                    and authorized,
                    "Research activation is not authorized.",
                    project_id,
                )

                self.check(
                    project.get("validation_plan", {}).get(
                        "thresholds_defined"
                    ) is True,
                    "Research validation thresholds are undefined.",
                    project_id,
                )

                self.check(
                    project.get("status")
                    not in {"deprecated", "archived"},
                    "Deprecated or archived research cannot be active.",
                    project_id,
                )

        for experiment_id, experiment in (
            self.indexes["experiments"].items()
        ):
            if (
                experiment.get("execution_status")
                in {"approved", "running"}
                or experiment.get("execution_authorized") is True
            ):
                project = self.get_record(
                    "research",
                    experiment.get("research_ref"),
                )

                self.check(
                    project.get("operational_status") == "active"
                    and project.get("activation_authorized") is True,
                    "Experiment requires an active research project.",
                    experiment_id,
                )

                self.require_human_approval(
                    experiment.get("approved_by"),
                    experiment.get("approved_at"),
                    experiment_id,
                    current_authority=True,
                )

                self.require_budget(
                    experiment.get("resource_budget"),
                    experiment_id,
                )

                self.compare_budgets(
                    experiment.get("resource_budget"),
                    project.get("resource_budget"),
                    experiment_id,
                )

    def usable_evidence(self, evidence: dict) -> bool:
        return (
            evidence.get("status") == "accepted"
            and evidence.get("verification_status")
            == "verified-within-scope"
        )

    def validate_evidence_policy(self) -> None:
        assessments_by_claim = defaultdict(list)

        for assessment_id, assessment in (
            self.indexes["assessments"].items()
        ):
            claim_ref = assessment.get("claim_ref")

            assessments_by_claim[claim_ref].append(
                assessment
            )

            if assessment.get("review_status") == "human-approved":
                self.require_human_approval(
                    assessment.get("reviewed_by"),
                    assessment.get("reviewed_at"),
                    assessment_id,
                )

        for evidence_id, evidence in (
            self.indexes["evidence"].items()
        ):
            if evidence.get("status") == "accepted":
                review = evidence.get("human_review", {})

                self.require_human_approval(
                    review.get("reviewed_by"),
                    review.get("reviewed_at"),
                    evidence_id,
                )

        for claim_id, claim in self.indexes["claims"].items():
            status = claim.get("status")

            if status not in {"validated", "refuted"}:
                continue

            self.require_human_approval(
                claim.get("approved_by"),
                claim.get("approved_at"),
                claim_id,
            )

            expected_assessment = (
                "supported"
                if status == "validated"
                else "refuted"
            )

            expected_relationship = (
                "supports"
                if status == "validated"
                else "contradicts"
            )

            candidates = []

            for assessment in assessments_by_claim[claim_id]:
                if (
                    assessment.get("review_status")
                    != "human-approved"
                    or assessment.get("assessment")
                    != expected_assessment
                ):
                    continue

                links = assessment.get("evidence_links", [])

                for link in links:
                    evidence = self.get_record(
                        "evidence",
                        link.get("evidence_ref"),
                    )

                    if (
                        link.get("relationship")
                        == expected_relationship
                        and self.usable_evidence(evidence)
                    ):
                        candidates.append(assessment)
                        break

            self.check(
                bool(candidates),
                "Validated/refuted claim lacks an approved "
                "assessment with usable evidence.",
                claim_id,
            )

            for assessment in candidates:
                for link in assessment.get("evidence_links", []):
                    evidence = self.get_record(
                        "evidence",
                        link.get("evidence_ref"),
                    )

                    self.check(
                        evidence.get("status")
                        not in {
                            "invalidated",
                            "withdrawn",
                            "rejected",
                        },
                        "Current claim assessment uses unusable evidence.",
                        claim_id,
                    )

    def validate_reasoning_policy(self) -> None:
        for record_id, record in (
            self.indexes["reasoning"].items()
        ):
            if record.get("record_status") == "approved":
                self.require_human_approval(
                    record.get("approved_by"),
                    record.get("approved_at"),
                    record_id,
                )

            question = record.get("question", {})

            if question.get("adoption_status") == "adopted":
                self.require_human_approval(
                    question.get("adopted_by"),
                    question.get("adopted_at"),
                    record_id,
                )

            for decision in record.get("decisions", []):
                if decision.get("decision_status") in {
                    "accepted", "terminated"
                }:
                    self.require_human_approval(
                        decision.get("approved_by"),
                        decision.get("approved_at"),
                        record_id,
                    )

            for revision in record.get("revision_history", []):
                if revision.get("review_status") == "human-approved":
                    self.require_human_approval(
                        revision.get("approved_by"),
                        revision.get("approved_at"),
                        record_id,
                    )

            reuse = record.get("reuse_conditions", {})

            if reuse.get("operational_reuse_authorized") is True:
                self.require_human_approval(
                    reuse.get("approved_by"),
                    reuse.get("approved_at"),
                    record_id,
                    current_authority=True,
                )

                expiry = parse_datetime(
                    reuse.get("expires_at")
                )

                self.check(
                    expiry is not None and expiry > self.as_of,
                    "Reasoning reuse authorization has expired.",
                    record_id,
                )

            if record.get("reuse_status") == "reusable-within-scope":
                self.check(
                    reuse.get("assessment_result") == "reuse",
                    "Reusable reasoning lacks a matching reuse assessment.",
                    record_id,
                )

                if reuse.get("reuse_purpose") == "valid-guidance":
                    for evidence_ref in record.get(
                        "evidence_refs", []
                    ):
                        evidence = self.get_record(
                            "evidence", evidence_ref
                        )

                        self.check(
                            self.usable_evidence(evidence),
                            "Reasoning reuse depends on unusable evidence.",
                            record_id,
                        )

            savings = record.get("resource_savings")

            if isinstance(savings, dict):
                expected = (
                    savings["baseline_resource_usage"]
                    - savings["actual_resource_usage"]
                    - savings["reuse_validation_cost"]
                    - savings["adaptation_cost"]
                )

                self.check(
                    math.isclose(
                        expected,
                        savings["net_resource_savings"],
                        rel_tol=1e-9,
                        abs_tol=1e-9,
                    ),
                    "Net resource savings calculation mismatch.",
                    record_id,
                )

    # ---------------------------------------------------------
    # V4: Agent authorization
    # ---------------------------------------------------------

    def validate_authorizations(self) -> None:
        registry = self.data["agents"]

        prohibited = set(
            registry.get("prohibited_agent_actions", [])
        )

        for profile_id, profile in (
            self.indexes["permissions"].items()
        ):
            actions = set(profile.get("candidate_actions", []))

            self.check(
                not (actions & prohibited),
                "Permission profile contains prohibited actions.",
                profile_id,
            )

        for auth_id, auth in (
            self.indexes["authorizations"].items()
        ):
            agent = self.get_record(
                "agents", auth.get("agent_ref")
            )

            profile = self.get_record(
                "permissions",
                agent.get("candidate_permission_profile_ref"),
            )

            allowed = set(auth.get("allowed_actions", []))
            candidate = set(profile.get("candidate_actions", []))

            if auth.get("authorization_status") in {
                "authorized", "pending"
            }:
                self.check(
                    allowed <= candidate,
                    "Authorization exceeds candidate permissions.",
                    auth_id,
                )

                self.check(
                    not (allowed & prohibited),
                    "Authorization contains prohibited actions.",
                    auth_id,
                )

            if auth.get("authorization_status") != "authorized":
                continue

            self.require_human_approval(
                auth.get("approved_by"),
                auth.get("approved_at"),
                auth_id,
                current_authority=True,
            )

            start = parse_datetime(auth.get("approved_at"))
            expiry = parse_datetime(auth.get("expires_at"))

            self.check(
                start is not None
                and expiry is not None
                and start <= self.as_of < expiry,
                "Authorization is not currently effective.",
                auth_id,
            )

            self.require_budget(
                auth.get("resource_budget"),
                auth_id,
            )

            binding = self.get_record(
                "bindings", auth.get("binding_ref")
            )

            self.check(
                binding.get("agent_ref") == auth.get("agent_ref")
                and binding.get("binding_status") == "verified",
                "Authorization requires a verified binding "
                "belonging to the agent.",
                auth_id,
            )

            project = self.get_record(
                "research", auth.get("research_ref")
            )

            self.check(
                project.get("operational_status") == "active"
                and project.get("activation_authorized") is True,
                "Authorization requires active research.",
                auth_id,
            )

            self.compare_budgets(
                auth.get("resource_budget"),
                project.get("resource_budget"),
                auth_id,
            )

    def validate_agent_policy(self) -> None:
        for assessment_id, assessment in (
            self.indexes["capability_assessments"].items()
        ):
            self.check_dimension_ids(
                assessment.get("dimensions", []),
                "dimension_id",
                assessment_id,
            )

            binding = self.get_record(
                "bindings", assessment.get("binding_ref")
            )

            self.check(
                binding.get("agent_ref")
                == assessment.get("agent_ref"),
                "Capability assessment binding ownership mismatch.",
                assessment_id,
            )

            if assessment.get("verification_status") in {
                "partially-verified",
                "verified-within-scope",
            }:
                self.require_human_approval(
                    assessment.get("approved_by"),
                    assessment.get("approved_at"),
                    assessment_id,
                )

        for agent_id, agent in self.indexes["agents"].items():
            active = agent.get("operational_status") == "active"
            authorized = agent.get("activation_authorized") is True

            if not (active or authorized):
                continue

            self.require_human_approval(
                agent.get("approved_by"),
                agent.get("approved_at"),
                agent_id,
                current_authority=True,
            )

            self.require_budget(
                agent.get("resource_budget"),
                agent_id,
            )

            binding_ref = agent.get("active_model_binding")

            binding = self.get_record(
                "bindings", binding_ref
            )

            self.check(
                binding.get("agent_ref") == agent_id
                and binding.get("binding_status") == "verified",
                "Active binding is invalid or belongs to another agent.",
                agent_id,
            )

            verified_capabilities = set(
                agent.get("verified_capabilities", [])
            )

            assessed_capabilities = {
                item.get("capability")
                for item in
                self.indexes["capability_assessments"].values()
                if item.get("agent_ref") == agent_id
                and item.get("binding_ref") == binding_ref
                and item.get("verification_status")
                == "verified-within-scope"
            }

            self.check(
                bool(verified_capabilities)
                and verified_capabilities <= assessed_capabilities,
                "Agent capabilities lack matching verification records.",
                agent_id,
            )

            auth_refs = agent.get(
                "active_authorization_refs", []
            )

            self.check(
                bool(auth_refs),
                "Active agent has no authorization refs.",
                agent_id,
            )

            for auth_ref in auth_refs:
                auth = self.get_record(
                    "authorizations", auth_ref
                )

                self.check(
                    auth.get("agent_ref") == agent_id
                    and auth.get("binding_ref") == binding_ref
                    and auth.get("authorization_status") == "authorized",
                    "Agent authorization does not match its binding.",
                    agent_id,
                )

            if active:
                session = self.get_record(
                    "sessions",
                    agent.get("current_session_ref"),
                )

                self.check(
                    session.get("agent_ref") == agent_id
                    and session.get("binding_ref") == binding_ref
                    and session.get("session_status") == "active",
                    "Active agent requires a matching active session.",
                    agent_id,
                )

                self.check(
                    session.get("authorization_ref") in auth_refs,
                    "Current session authorization is not assigned "
                    "to the agent.",
                    agent_id,
                )

    # ---------------------------------------------------------
    # V4: Sessions and swarm formations
    # ---------------------------------------------------------

    def validate_sessions(self) -> None:
        restart_edges = []

        for session_id, session in (
            self.indexes["sessions"].items()
        ):
            status = session.get("session_status")

            self.check_time_order(
                session.get("started_at"),
                session.get("ended_at"),
                session_id,
            )

            auth = self.get_record(
                "authorizations",
                session.get("authorization_ref"),
            )

            if auth:
                for field in (
                    "agent_ref",
                    "research_ref",
                    "binding_ref",
                ):
                    self.check(
                        session.get(field) == auth.get(field),
                        f"Session/authorization mismatch: {field}",
                        session_id,
                    )

            if status in ACTIVE_SESSION_STATUSES:
                self.check(
                    auth.get("authorization_status") == "authorized",
                    "Live session has no valid authorization.",
                    session_id,
                )

                self.require_budget(
                    session.get("resource_budget"),
                    session_id,
                )

                started = parse_datetime(
                    session.get("started_at")
                )

                approved = parse_datetime(
                    auth.get("approved_at")
                )

                if started is not None and approved is not None:
                    self.check(
                        approved <= started <= self.as_of,
                        "Session start is outside authorization time.",
                        session_id,
                    )

            if status in TERMINAL_SESSION_STATUSES:
                if session.get(
                    "stop_confirmation_status"
                ) == "unconfirmed":
                    self.warn(
                        f"{session_id}: operation stop is unconfirmed."
                    )

            self.compare_budgets(
                session.get("resource_budget"),
                auth.get("resource_budget"),
                session_id,
            )

            self.check_budget_usage(
                session.get("resource_usage"),
                session.get("resource_budget"),
                session_id,
            )

            parent_ref = session.get("restart_of")

            if parent_ref is not None:
                self.require_ref(
                    parent_ref, "sessions", session_id
                )

                parent = self.get_record(
                    "sessions", parent_ref
                )

                if isinstance(parent_ref, str):
                    restart_edges.append(
                        (session_id, parent_ref)
                    )

                if parent:
                    self.check(
                        parent.get("authorization_ref")
                        != session.get("authorization_ref"),
                        "Restart requires a new authorization.",
                        session_id,
                    )

        self.check_acyclic(
            restart_edges,
            "Session restart lineage",
        )

    def validate_formations(self) -> None:
        for formation_id, formation in (
            self.indexes["formations"].items()
        ):
            status = formation.get("formation_status")

            self.check_time_order(
                formation.get("started_at"),
                formation.get("dissolved_at"),
                formation_id,
            )

            if status == "dissolved":
                self.check(
                    formation.get("stop_confirmation_status")
                    == "confirmed",
                    "Dissolution requires stop confirmation.",
                    formation_id,
                )

            if status not in {
                "authorized", "active", "paused"
            }:
                continue

            self.require_human_approval(
                formation.get("approved_by"),
                formation.get("approved_at"),
                formation_id,
                current_authority=True,
            )

            approved = parse_datetime(
                formation.get("approved_at")
            )

            expiry = parse_datetime(
                formation.get("expires_at")
            )

            self.check(
                approved is not None
                and expiry is not None
                and approved <= self.as_of < expiry,
                "Formation authorization is not effective.",
                formation_id,
            )

            members = set(formation.get("agent_refs", []))

            auth_refs = formation.get(
                "authorization_refs", []
            )

            aggregate = formation.get(
                "aggregate_resource_budget"
            )

            self.require_budget(
                aggregate, formation_id
            )

            if not isinstance(aggregate, dict):
                continue

            covered_members = set()
            authorization_budgets = []

            for auth_ref in auth_refs:
                auth = self.get_record(
                    "authorizations", auth_ref
                )

                agent_ref = auth.get("agent_ref")

                self.check(
                    agent_ref in members,
                    "Authorization belongs to a non-member agent.",
                    formation_id,
                )

                self.check(
                    auth.get("research_ref")
                    == formation.get("research_ref")
                    and auth.get("authorization_status")
                    == "authorized",
                    "Formation authorization is invalid.",
                    formation_id,
                )

                if isinstance(agent_ref, str):
                    covered_members.add(agent_ref)

                budget = auth.get("resource_budget")

                if isinstance(budget, dict):
                    authorization_budgets.append(budget)

                    self.compare_budgets(
                        budget,
                        aggregate,
                        formation_id,
                    )

            self.check(
                members == covered_members,
                "Formation members are not fully authorized.",
                formation_id,
            )

            # Conservative allocation rule for additive resources.
            # Elapsed time and coordination rounds are not summed.

            for field in sorted(
                ADDITIVE_BUDGET_FIELDS & set(aggregate)
            ):
                values = [
                    budget[field]
                    for budget in authorization_budgets
                    if field in budget
                ]

                if len(values) != len(authorization_budgets):
                    self.warn(
                        f"{formation_id}: incomplete allocation "
                        f"for {field}"
                    )
                    continue

                if not all(finite_number(v) for v in values):
                    continue

                if field == "maximum_financial_cost":
                    if not all(
                        budget.get("currency")
                        == aggregate.get("currency")
                        for budget in authorization_budgets
                    ):
                        continue

                self.check(
                    sum(values) <= aggregate[field],
                    f"Aggregate budget over-allocation: {field}",
                    formation_id,
                )

            communication = formation.get(
                "communication_policy", {}
            )

            if isinstance(communication, dict):
                maximum = aggregate.get(
                    "maximum_coordination_rounds"
                )

                rounds = communication.get(
                    "maximum_coordination_rounds"
                )

                self.check(
                    finite_number(maximum)
                    and finite_number(rounds)
                    and rounds <= maximum,
                    "Communication rounds exceed formation budget.",
                    formation_id,
                )

            for session_ref in formation.get(
                "session_refs", []
            ):
                session = self.get_record(
                    "sessions", session_ref
                )

                self.check(
                    session.get("agent_ref") in members
                    and session.get("research_ref")
                    == formation.get("research_ref")
                    and session.get("authorization_ref")
                    in auth_refs,
                    "Session does not belong to formation.",
                    formation_id,
                )

            self.check_budget_usage(
                formation.get("aggregate_resource_usage"),
                aggregate,
                formation_id,
            )

    # ---------------------------------------------------------
    # V4: Attribution and public interface
    # ---------------------------------------------------------

    def validate_attribution_policy(self) -> None:
        for record_id, record in (
            self.indexes["attribution"].items()
        ):
            if record.get("record_status") == "approved":
                self.require_human_approval(
                    record.get("approved_by"),
                    record.get("approved_at"),
                    record_id,
                )

            if record.get(
                "verification_status"
            ) == "verified-within-scope":
                self.check(
                    bool(record.get("verification_record")),
                    "Verified attribution needs a verification record.",
                    record_id,
                )

        for record_id, event in (
            self.indexes["references"].items()
        ):
            if event.get("observation_type") in {
                "inferred", "simulated"
            }:
                self.check(
                    event.get("event_status")
                    != "verified-within-scope",
                    "Inferred or simulated use cannot be "
                    "reported as verified actual use.",
                    record_id,
                )

        for value_id, event in (
            self.indexes["value_events"].items()
        ):
            amount = event.get("value_amount")

            if amount is not None:
                self.check(
                    finite_number(amount),
                    "Invalid value amount.",
                    value_id,
                )

                self.check(
                    nonempty_string(event.get("value_unit"))
                    and nonempty_string(
                        event.get("assessment_method")
                    ),
                    "Numeric value requires a unit and assessment method.",
                    value_id,
                )

            if event.get("assessment_status") == "simulated":
                self.check(
                    event.get("payment_ref") is None,
                    "Simulated value cannot record an actual payment.",
                    value_id,
                )

    def validate_access_policy(self) -> None:
        access = self.data["access"]

        institute = self.object_value(
            access.get("institute"),
            "access.institute",
        )

        self.check(
            institute.get("id") == INSTITUTE_ID,
            "Access manifest institute ID mismatch.",
        )

        permissions = self.object_value(
            access.get("permissions"),
            "access.permissions",
        )

        conditions = self.object_value(
            access.get("permission_conditions"),
            "access.permission_conditions",
        )

        self.check(
            set(permissions) == PERMISSION_CATEGORIES,
            "Access permission categories mismatch.",
        )

        for name, status in permissions.items():
            valid_status = self.check(
                isinstance(status, str)
                and status in PERMISSION_STATUSES,
                f"Invalid permission status: {name}={status!r}",
            )

            if valid_status and status == "conditional":
                values = conditions.get(name)

                self.check(
                    isinstance(values, list)
                    and len(values) > 0
                    and all(nonempty_string(v) for v in values),
                    f"Conditional permission lacks conditions: {name}",
                )

        domains = self.make_index(
            "access_domains",
            access.get("research_domains"),
        )

        self.check(
            set(domains) == set(self.indexes["domains"]),
            "Access manifest research domains mismatch.",
        )

        for domain_id, domain in domains.items():
            self.require_refs(
                domain.get("concept_refs", []),
                "concepts",
                domain_id,
            )

            for concept_ref in domain.get("concept_refs", []):
                concept = self.get_record(
                    "concepts", concept_ref
                )

                if concept:
                    self.check(
                        concept.get("domain_id") == domain_id,
                        "Access manifest concept domain mismatch.",
                        domain_id,
                    )

        authority = self.object_value(
            access.get("authority_boundary"),
            "access.authority_boundary",
        )

        self.check(
            authority.get("final_authority_ref") == HUMAN_DIRECTOR,
            "Access manifest final authority mismatch.",
        )

        forbidden_grants = [
            "external_agents_have_institutional_authority",
            "external_agents_may_modify_registries_by_manifest",
            "external_agents_may_publish_on_behalf_of_kri",
            "external_agents_may_create_financial_obligations",
            "external_agents_may_expand_access_permissions",
            "external_agents_may_activate_internal_agents",
            "external_agents_may_modify_research_mission",
        ]

        for field in forbidden_grants:
            self.check(
                authority.get(field) is False,
                f"Invalid external authority setting: {field}",
            )

        circulation = self.object_value(
            access.get("value_circulation_policy"),
            "access.value_circulation_policy",
        )

        for field in (
            "automatic_payment_enabled",
            "automatic_financial_commitment_allowed",
            "reference_creates_automatic_payment_obligation",
        ):
            self.check(
                circulation.get(field) is False,
                f"Invalid financial policy setting: {field}",
            )

    # ---------------------------------------------------------
    # Shared deterministic validation helpers
    # ---------------------------------------------------------

    def check_dimension_ids(
        self,
        dimensions: list,
        field: str,
        location: str,
    ) -> None:
        seen = set()

        for dimension in dimensions:
            identifier = dimension.get(field)

            self.check(
                identifier not in seen,
                f"Duplicate evaluation dimension: {identifier}",
                location,
            )

            seen.add(identifier)

    def check_time_order(
        self,
        start: Any,
        end: Any,
        location: str,
    ) -> None:
        if start is None or end is None:
            return

        start_at = parse_datetime(start)
        end_at = parse_datetime(end)

        self.check(
            start_at is not None
            and end_at is not None
            and start_at <= end_at,
            "Invalid chronological order.",
            location,
        )

    def check_acyclic(
        self,
        edges: list[tuple[str, str]],
        location: str,
    ) -> None:
        """
        Kahn's topological sorting algorithm.

        Used for lineage graphs, not ordinary cyclic
        concept or reasoning topology.
        """

        adjacency = defaultdict(set)
        indegree = defaultdict(int)

        for source, target in edges:
            indegree.setdefault(source, 0)
            indegree.setdefault(target, 0)

            if target not in adjacency[source]:
                adjacency[source].add(target)
                indegree[target] += 1

        queue = deque(
            sorted(
                node
                for node, degree in indegree.items()
                if degree == 0
            )
        )

        visited = 0

        while queue:
            node = queue.popleft()
            visited += 1

            for target in sorted(adjacency[node]):
                indegree[target] -= 1

                if indegree[target] == 0:
                    queue.append(target)

        self.check(
            visited == len(indegree),
            "Cycle detected in an acyclic lineage graph.",
            location,
        )

    # ---------------------------------------------------------
    # Validation execution
    # ---------------------------------------------------------

    def run(self) -> bool:
        print("=" * 64)
        print("Kazene Research Institute")
        print(f"Self-Validation Engine v{VERSION}")
        print(f"Repository: {self.root}")
        print(f"Evaluation time: {self.as_of.isoformat()}")
        print("=" * 64)

        stages = [
            (
                "V1",
                "Syntax and required files",
                [
                    self.load_files,
                ],
            ),
            (
                "V2",
                "JSON Schema validation",
                [
                    self.validate_schemas,
                ],
            ),
            (
                "V3",
                "Cross-registry reference validation",
                [
                    self.build_indexes,
                    self.validate_identity,
                    self.validate_concepts,
                    self.validate_research,
                    self.validate_experiments,
                    self.validate_evidence,
                    self.validate_reasoning,
                    self.validate_agent_references,
                    self.validate_attribution,
                ],
            ),
            (
                "V4",
                "Structural policy validation",
                [
                    self.validate_research_policy,
                    self.validate_evidence_policy,
                    self.validate_reasoning_policy,
                    self.validate_authorizations,
                    self.validate_agent_policy,
                    self.validate_sessions,
                    self.validate_formations,
                    self.validate_attribution_policy,
                    self.validate_access_policy,
                ],
            ),
        ]

        for layer, label, validators in stages:
            self.current_layer = layer

            print(f"\n[{layer}] {label}")

            before = len(self.errors)

            for validator in validators:
                try:
                    validator()

                except Exception as exc:
                    self.check(
                        False,
                        f"Validation could not complete: "
                        f"{type(exc).__name__}: {exc}",
                        validator.__name__,
                    )

            if len(self.errors) > before:
                print(f"[{layer}] FAIL")

                # Subsequent layers depend on structurally
                # usable input from preceding layers.
                break

            print(f"[{layer}] PASS")

        self.print_report()

        return not self.errors

    def print_report(self) -> None:
        print("\n" + "=" * 64)
        print("KRI VALIDATION REPORT")
        print("=" * 64)

        print(f"Checks performed: {self.check_count}")
        print(f"Errors:           {len(self.errors)}")
        print(f"Warnings:         {len(self.warnings)}")

        if self.indexes:
            print("\nRegistered research structures:")

            report_collections = [
                ("Research domains", "domains"),
                ("Concepts", "concepts"),
                ("Concept relationships", "graph_edges"),
                ("Research projects", "research"),
                ("Hypotheses", "hypotheses"),
                ("Experiments", "experiments"),
                ("Claims", "claims"),
                ("Evidence records", "evidence"),
                ("Claim assessments", "assessments"),
                ("Reasoning records", "reasoning"),
                ("Human researchers", "humans"),
                ("AI research functions", "agents"),
                ("Model bindings", "bindings"),
                ("Authorizations", "authorizations"),
                ("Task sessions", "sessions"),
                ("Research formations", "formations"),
                ("Attribution records", "attribution"),
                ("Reference events", "references"),
                ("Value events", "value_events"),
            ]

            for label, key in report_collections:
                if key in self.indexes:
                    print(
                        f"  {label:<25} "
                        f"{len(self.indexes[key]):>5}"
                    )

        if self.warnings:
            print("\nWarnings:")

            for warning in self.warnings:
                print(f"  {warning}")

        if self.errors:
            print("\nValidation errors:")

            for error in self.errors:
                print(f"  {error}")

        print("\nValidation scope:")
        print("  - Syntax")
        print("  - Declared schema constraints")
        print("  - Implemented cross-registry checks")
        print("  - Implemented structural policy checks")

        print("\nNot established by this validator:")
        print("  - Scientific or mathematical correctness")
        print("  - Authenticity of human approvals")
        print("  - Actual AI capability or model connectivity")
        print("  - Runtime permission and budget enforcement")
        print("  - External AI compliance or discovery")
        print("  - Legal rights or financial obligations")

        print("\n" + "-" * 64)

        if self.errors:
            print("RESULT: FAIL")
        elif self.warnings:
            print("RESULT: PASS WITH WARNINGS")
        else:
            print("RESULT: PASS")

        print("-" * 64)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate Kazene Research Institute registries."
    )

    parser.add_argument(
        "--root",
        type=Path,
        default=ROOT,
        help="Repository root directory.",
    )

    parser.add_argument(
        "--as-of",
        type=str,
        default=None,
        help="Optional ISO 8601 evaluation time with timezone.",
    )

    args = parser.parse_args()

    if args.as_of is None:
        as_of = datetime.now(timezone.utc)
    else:
        as_of = parse_datetime(args.as_of)

        if as_of is None:
            parser.error(
                "--as-of requires an ISO 8601 timestamp "
                "with timezone."
            )

    validator = KRIValidator(
        root=args.root,
        as_of=as_of,
    )

    passed = validator.run()

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
