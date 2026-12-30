"""Validate the JSON Schema subset used by this module and cross-file references."""
import json
import re
import sys
from pathlib import Path
from datetime import date

ROOT = Path(__file__).resolve().parents[1]
FILES = {"AmbientNews": "ambient-news.json", "HistoricalNews": "historical-news.json",
         "SystemEvent": "system-events.json", "EventChain": "event-chains.json", "MVP": "mvp-events.json"}
STAT_SCOPES = {
    "ai_capability": {"global"}, "ai_adoption": {"global", "region"},
    "capital_heat": {"global", "region"}, "compute_availability": {"global", "region"},
    "energy_supply": {"global", "region"}, "public_trust": {"global", "region"},
    "social_alertness": {"global", "region"}, "global_governance_progress": {"global"},
    "regional_regulation": {"region"}, "system_irreversibility": {"global"},
    "quality_data_supply": {"global", "region"}, "labor_pressure": {"global", "region"}}
TECH_IDS = {"tech_deployment_evaluation", "tech_open_weights"}

def load_data(root=ROOT):
    return {kind: json.loads((root / "data" / name).read_text(encoding="utf-8"))
            for kind, name in FILES.items()}

def validate(value, schema, defs, path="$"):
    if "$ref" in schema:
        return validate(value, defs[schema["$ref"].split("/")[-1]], defs, path)
    if "oneOf" in schema:
        matches = 0
        for branch in schema["oneOf"]:
            try:
                validate(value, branch, defs, path)
                matches += 1
            except ValueError:
                pass
        if matches != 1:
            raise ValueError(f"{path}: expected exactly one matching variant, got {matches}")
    if "const" in schema and value != schema["const"]:
        raise ValueError(f"{path}: expected {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        raise ValueError(f"{path}: invalid enum value {value!r}")
    types = schema.get("type")
    if types:
        types = types if isinstance(types, list) else [types]
        actual = {str: "string", int: "integer", bool: "boolean", list: "array",
                  dict: "object", type(None): "null"}.get(type(value), "unknown")
        if actual not in types:
            raise ValueError(f"{path}: expected {types}, got {actual}")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0) or ("pattern" in schema and not re.search(schema["pattern"], value)):
            raise ValueError(f"{path}: invalid string {value!r}")
    if type(value) is int and not schema.get("minimum", value) <= value <= schema.get("maximum", value):
        raise ValueError(f"{path}: out of range {value}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", len(value)):
            raise ValueError(f"{path}: invalid array length")
        for i, item in enumerate(value):
            validate(item, schema.get("items", {}), defs, f"{path}[{i}]")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        missing = set(schema.get("required", [])) - set(value)
        extra = set(value) - set(props) if schema.get("additionalProperties") is False else set()
        if missing or extra:
            raise ValueError(f"{path}: missing={sorted(missing)} extra={sorted(extra)}")
        for k, v in value.items():
            if k in props:
                validate(v, props[k], defs, f"{path}.{k}")

def walk_conditions(c):
    yield c
    for child in c.get("items", []):
        yield from walk_conditions(child)

def validate_project(root=ROOT):
    defs = json.loads((root / "schemas/event.schema.json").read_text(encoding="utf-8"))["$defs"]
    data = load_data(root)
    for kind, records in data.items():
        for i, record in enumerate(records if isinstance(records, list) else [records]):
            validate(record, defs[kind], defs, f"{kind}[{i}]")
    ids = {}
    for kind in ("AmbientNews", "HistoricalNews", "SystemEvent", "EventChain"):
        values = [x["id"] for x in data[kind]]
        if len(values) != len(set(values)):
            raise ValueError(f"{kind}: duplicate IDs")
        ids[kind] = set(values)
    events = {e["id"]: e for e in data["SystemEvent"]}
    chains = {c["id"]: c for c in data["EventChain"]}
    sources = json.loads((root / "research/source-register.json").read_text(encoding="utf-8"))
    source_map = {s["id"]: s for s in sources}
    if len(source_map) != len(sources):
        raise ValueError("duplicate source IDs")
    for s in sources:
        validate(s, defs["Source"], defs, "source")
        date.fromisoformat(s["accessed_on"])
    def check_cond(c):
        for part in walk_conditions(c):
            k = part["kind"]
            if k == "stat" and part["scope"] not in STAT_SCOPES[part["key"]]:
                raise ValueError(f"invalid stat scope: {part}")
            if k == "occurred" and part["id"] not in events:
                raise ValueError(f"unknown event in condition: {part['id']}")
            if k == "tech" and part["id"] not in TECH_IDS:
                raise ValueError(f"unknown provisional tech: {part['id']}")
    for a in data["AmbientNews"]:
        check_cond(a["condition"])
    for e in events.values():
        check_cond(e["condition"])
        if len(set(o["id"] for o in e["options"])) != len(e["options"]):
            raise ValueError(f"duplicate option ID: {e['id']}")
        for o in e["options"]:
            check_cond(o["condition"])
            for fx in o["effects"]:
                if fx["kind"] in ("add", "modifier"):
                    if fx["scope"] not in STAT_SCOPES[fx["key"]]:
                        raise ValueError(f"invalid effect scope: {fx}")
                    if fx["scope"] == "region" and e["scope"] != "region":
                        raise ValueError(f"missing region binding: {e['id']}")
                if fx["kind"] == "schedule":
                    target = events.get(fx["event"]["event_id"])
                    if not target:
                        raise ValueError("unknown scheduled event")
                    if target["scope"] == "region" and e["scope"] != "region":
                        raise ValueError("scheduled region event needs a bound region")
    for h in data["HistoricalNews"]:
        if h["year_end"] < h["year_start"]:
            raise ValueError(f"invalid year range: {h['id']}")
        for s in h["sources"]:
            if source_map.get(s["id"]) != s:
                raise ValueError(f"unregistered source: {s['id']}")
        if set(h["related_event_ids"]) - set(events):
            raise ValueError(f"unknown historical relation: {h['id']}")
    for c in chains.values():
        members = set(c["event_ids"])
        if len(members) != len(c["event_ids"]) or members - set(events) or c["start_event_id"] not in members:
            raise ValueError(f"invalid chain members: {c['id']}")
        terminals = set(c["terminal_ids"])
        if not terminals <= members:
            raise ValueError("unknown terminal")
        edges = {m: [] for m in members}
        for t in c["transitions"]:
            if t["from"] not in members or t["to"] not in members or t["from"] in terminals:
                raise ValueError(f"invalid transition: {t}")
            check_cond(t["condition"])
            edges[t["from"]].append(t["to"])
        seen, visiting = set(), set()
        def visit(n):
            if n in visiting:
                raise ValueError(f"cycle in {c['id']}")
            if n in seen:
                return
            visiting.add(n)
            if n not in terminals and not edges[n]:
                raise ValueError(f"dead end in {c['id']}")
            for dest in edges[n]:
                visit(dest)
            visiting.remove(n)
            seen.add(n)
        visit(c["start_event_id"])
        if seen != members:
            raise ValueError(f"unreachable chain node: {c['id']}")
        for n in members - terminals:
            choices = [t for t in c["transitions"] if t["from"] == n]
            if choices[-1]["condition"]["kind"] != "always":
                raise ValueError(f"missing fallback: {c['id']} {n}")
    mvp = data["MVP"]
    for key, kind in (("ambient_ids", "AmbientNews"), ("event_ids", "SystemEvent"),
                      ("chain_ids", "EventChain"), ("historical_ids", "HistoricalNews")):
        if len(set(mvp[key])) != len(mvp[key]) or set(mvp[key]) - ids[kind]:
            raise ValueError(f"invalid MVP {key}")
    for cid in mvp["chain_ids"]:
        if set(chains[cid]["event_ids"]) - set(mvp["event_ids"]):
            raise ValueError(f"MVP chain not closed: {cid}")
    return {k: len(v) if isinstance(v, list) else 1 for k, v in data.items()}

if __name__ == "__main__":
    try:
        print(json.dumps(validate_project(), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError) as exc:
        print(f"Validation failed: {exc}", file=sys.stderr)
        sys.exit(1)
