import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "docs" / "plan.md"
LANES = ("BE-1", "BE-2", "BE-3", "FE-1", "FE-2")
GATES = ("G0", "G1", "G2", "G3", "G4")


def num(value: str) -> float:
    value = value.replace("*", "").strip()
    if not value or value in {"—", "-", "0"}:
        return 0.0
    return float(value)


def cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def section(text: str, heading: str) -> str:
    match = re.search(rf"^## .*{re.escape(heading)}.*$", text, re.M)
    if not match:
        return ""
    start = match.end()
    next_heading = re.search(r"^## ", text[start:], re.M)
    return text[start:start + next_heading.start()] if next_heading else text[start:]


def task_ids(value: str) -> list[str]:
    return re.findall(r"TASK-\d{3}", value)


def parse_backlog(text: str) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for line in section(text, "Backlog y estimación").splitlines():
        if not line.startswith("| TASK-"):
            continue
        c = cells(line)
        if len(c) < 10:
            continue
        rows[c[0]] = {
            "priority": c[1],
            "tier": c[2],
            "lane": c[3],
            "owner": c[4],
            "wave": int(num(c[5])),
            "optimistic": num(c[6]),
            "probable": num(c[7]),
            "deps": task_ids(c[8]),
            "closes_after": task_ids(c[9]),
        }
    return rows


def parse_lane_queues(text: str) -> dict[str, list[str]]:
    queues: dict[str, list[str]] = {lane: [] for lane in LANES}
    lane = None
    for line in section(text, "Colas de trabajo por carril").splitlines():
        heading = re.match(r"^### (BE-[123]|FE-[12])\b", line)
        if heading:
            lane = heading.group(1)
            continue
        if not lane or not line.startswith("|"):
            continue
        c = cells(line)
        if len(c) >= 2 and re.fullmatch(r"\d+[ab]?", c[0]) and c[1].startswith("TASK-"):
            queues[lane].append(c[1])
    return queues


def parse_lane_totals(text: str) -> dict[str, tuple[float, float, float]]:
    totals: dict[str, tuple[float, float, float]] = {}
    for line in section(text, "Capacidad, viabilidad").splitlines():
        if not line.startswith("|"):
            continue
        c = cells(line)
        if len(c) >= 4 and c[0] in LANES:
            totals[c[0]] = (num(c[1]), num(c[2]), num(c[3]))
    return totals


def parse_gates(text: str) -> dict[str, list[str]]:
    gates: dict[str, list[str]] = {}
    for line in section(text, "Calendario por olas y gates").splitlines():
        if not line.startswith("| G"):
            continue
        c = cells(line)
        if len(c) >= 3 and re.fullmatch(r"G[0-4]", c[0]):
            gates[c[0]] = task_ids(c[2])
    return gates


def main() -> int:
    text = PLAN.read_text(encoding="utf-8")
    backlog = parse_backlog(text)
    queues = parse_lane_queues(text)
    totals = parse_lane_totals(text)
    gates = parse_gates(text)
    errors: list[str] = []

    if not backlog:
        errors.append("No se pudo leer el backlog de TASK-xxx")
    if set(queues) != set(LANES):
        errors.append("Faltan colas de carriles BE-1/BE-2/BE-3/FE-1/FE-2")

    seen: list[str] = []
    for lane in LANES:
        queue = queues.get(lane, [])
        seen.extend(queue)
        expected = {tid for tid, task in backlog.items() if task["lane"] == lane}
        if len(queue) != len(set(queue)):
            errors.append(f"{lane}: hay tareas duplicadas en la cola")
        if set(queue) != expected:
            errors.append(f"{lane}: la cola no coincide con el backlog ({sorted(set(queue) ^ expected)})")

    if len(seen) != len(set(seen)):
        errors.append("Una TASK aparece en más de una cola")
    if set(seen) != set(backlog):
        errors.append("El backlog y las colas no contienen las mismas tareas")

    position = {tid: index for lane in LANES for index, tid in enumerate(queues.get(lane, []))}
    for tid, task in backlog.items():
        if task["priority"] == "P2":
            errors.append(f"{tid}: P2 no puede estar en el backlog")
        for dep in task["deps"]:
            if dep not in backlog:
                errors.append(f"{tid}: dependencia inexistente {dep}")
                continue
            if backlog[dep]["lane"] == task["lane"]:
                if position.get(dep, -1) >= position.get(tid, 0):
                    errors.append(f"{tid}: {dep} no aparece antes en la cola {task['lane']}")
            elif backlog[dep]["wave"] > task["wave"]:
                errors.append(f"{tid}: depende de {dep}, que empieza en ola posterior")
        for dep in task["closes_after"]:
            if dep not in backlog:
                errors.append(f"{tid}: cierre dependiente inexistente {dep}")

    for lane in LANES:
        declared = totals.get(lane)
        if declared is None:
            errors.append(f"{lane}: falta la fila de carga declarada")
            continue
        tasks = [task for task in backlog.values() if task["lane"] == lane]
        actual = (
            sum(t["probable"] for t in tasks if t["tier"] == "T1"),
            sum(t["probable"] for t in tasks if t["tier"] in {"T1", "T2"}),
            sum(t["probable"] for t in tasks),
        )
        if any(abs(a - d) > 0.001 for a, d in zip(actual, declared)):
            errors.append(f"{lane}: carga calculada={actual}, declarada={declared}")

    match = re.search(r"Backend Tier 1: ([\d.]+).*Frontend Tier 1: ([\d.]+)", text)
    if match:
        backend = sum(t["probable"] for t in backlog.values() if t["owner"] == "backend" and t["tier"] == "T1")
        frontend = sum(t["probable"] for t in backlog.values() if t["owner"] == "frontend" and t["tier"] == "T1")
        for label, actual, declared in (
            ("Backend Tier 1", backend, float(match.group(1))),
            ("Frontend Tier 1", frontend, float(match.group(2))),
        ):
            if abs(actual - declared) > 0.001:
                errors.append(f"{label}: calculado={actual}, declarado={declared}")
    else:
        errors.append("No se pudo leer el total Backend/Frontend Tier 1")

    if set(gates) != set(GATES):
        errors.append("Faltan gates G0…G4")
    for gate, ids in gates.items():
        for tid in ids:
            if tid not in backlog:
                errors.append(f"{gate}: referencia inexistente {tid}")

    print("== VALIDACION DEL PLAN v0.4 (carriles, dependencias y gates) ==")
    print(f"  Tareas={len(backlog)}  Carriles={len(LANES)}  Gates={len(gates)}")
    for lane in LANES:
        print(f"  {lane}: {len(queues.get(lane, []))} tareas")
    print(f"  Dependencias revisadas={sum(len(t['deps']) + len(t['closes_after']) for t in backlog.values())}")
    if errors:
        for error in errors:
            print(f"  x {error}")
        print("  Resultado: FALLÓ")
        return 1
    print("  Resultado: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
