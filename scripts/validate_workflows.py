import json
import re
import sys
from pathlib import Path

SECRET_PATTERNS = (
    ("OpenAI/Anthropic Key", re.compile(r"sk-[A-Za-z0-9_-]{20,}")),
    ("Groq Key", re.compile(r"gsk_[A-Za-z0-9]{20,}")),
    ("HubSpot PAT", re.compile(r"pat-[a-z0-9]{2}-[a-z0-9-]{20,}")),
    ("Slack Token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("GitHub Token", re.compile(r"ghp_[A-Za-z0-9]{20,}")),
    ("Google API Key", re.compile(r"AIza[0-9A-Za-z_-]{20,}")),
)


def scan_secrets(path: Path, text: str) -> list[str]:
    findings: list[str] = []
    for label, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            findings.append(f"{path}: potential {label} detected")
    return findings


def validate_workflow_file(path: Path) -> list[str]:
    errors: list[str] = []
    raw = path.read_text(encoding="utf-8")
    errors.extend(scan_secrets(path, raw))

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        return errors + [f"{path}: invalid JSON ({exc})"]

    nodes = data.get("nodes")
    connections = data.get("connections")
    if not isinstance(nodes, list) or len(nodes) == 0:
        errors.append(f"{path}: 'nodes' must be a non-empty list")
        return errors
    if not isinstance(connections, dict):
        errors.append(f"{path}: 'connections' must be an object")
        return errors

    node_names: set[str] = set()
    for idx, node in enumerate(nodes):
        if not isinstance(node, dict):
            errors.append(f"{path}: node[{idx}] is not an object")
            continue
        name = node.get("name")
        ntype = node.get("type")
        if not isinstance(name, str) or not name.strip():
            errors.append(f"{path}: node[{idx}] missing valid 'name'")
            continue
        if name in node_names:
            errors.append(f"{path}: duplicate node name '{name}'")
        node_names.add(name)
        if not isinstance(ntype, str) or not ntype.strip():
            errors.append(f"{path}: node '{name}' missing valid 'type'")

    for src_name, branches in connections.items():
        if src_name not in node_names:
            errors.append(f"{path}: connection source '{src_name}' missing from nodes")
        if not isinstance(branches, dict):
            errors.append(f"{path}: connections for '{src_name}' must be an object")
            continue
        for branch_list in branches.values():
            if not isinstance(branch_list, list):
                continue
            for port in branch_list:
                if not isinstance(port, list):
                    continue
                for edge in port:
                    if isinstance(edge, dict) and edge.get("node") not in node_names:
                        errors.append(f"{path}: connection target '{edge.get('node')}' missing from nodes")

    return errors


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    errors: list[str] = []

    env_example = root / ".env.example"
    if not env_example.exists() or env_example.stat().st_size == 0:
        errors.append(".env.example is missing or empty")

    readme = root / "README.md"
    if not readme.exists():
        errors.append("README.md is missing")
    else:
        errors.extend(scan_secrets(readme, readme.read_text(encoding="utf-8")))

    wf_files = sorted((root / "workflows").glob("*.json"))
    if not wf_files:
        errors.append("workflows/ contains no .json files")

    total_nodes = 0
    for wf in wf_files:
        wf_errors = validate_workflow_file(wf)
        errors.extend(wf_errors)
        if not wf_errors:
            total_nodes += len(json.loads(wf.read_text(encoding="utf-8")).get("nodes", []))

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print(f"Validated {len(wf_files)} workflow(s) ({total_nodes} nodes total) with 0 schema errors and 0 leaked secrets.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
