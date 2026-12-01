"""Validadores determinísticos: no dependen de ningún LLM."""
import re
import sys
from pathlib import Path

from llm import ROOT
from util import get_status

ID = {k: re.compile(rf"\b{k}-\d{{3}}\b") for k in
      ["RF", "RNF", "BR", "AC", "DRV", "ADR", "CMP", "TASK", "TEST", "ALT", "OPEN-Q"]}
SPEC_SECTIONS = ["Objetivo", "Contexto", "Alcance", "Actores", "Requisitos funcionales",
                 "Requisitos no funcionales", "Reglas de negocio", "Flujos principales",
                 "Flujos alternativos", "Casos límite", "Criterios de aceptación", "Dependencias",
                 "Restricciones", "Fuera de alcance", "Preguntas abiertas", "Trazabilidad",
                 "Historial de cambios"]
ARCH_SECTIONS = ["Drivers", "Restricciones", "Atributos de calidad", "Alternativas", "Matriz de decisión",
                 "Arquitectura recomendada", "Diagrama", "Componentes", "Integraciones", "ADR",
                 "Decisiones de diseño", "Patrones", "Riesgos", "Supuestos", "Preguntas abiertas",
                 "Trazabilidad"]
PLAN_FIELDS = ["Tipo", "Requisitos", "Criterios", "Componentes", "Dependencias",
               "Archivos esperados", "Definición de hecho", "Contexto mínimo"]
SELF_TESTS = {"test_workflow.py"}
TECH_WORDS = ["PostgreSQL", "MySQL", "MongoDB", "React", "Angular", "Vue", "FastAPI", "Django",
              "Spring", "microservicios", "hexagonal", "Kubernetes", "Docker", "Redis", "Kafka"]


def _read(rel):
    p = ROOT / rel
    return p.read_text(encoding="utf-8") if p.exists() else None


def _section(text, name):
    parts = re.split(r"^##\s+", text, flags=re.M)
    for p in parts[1:]:
        if name.lower() in p.split("\n", 1)[0].lower():
            return p
    return ""


def _without_section(text, name):
    parts = re.split(r"^##\s+", text, flags=re.M)
    kept = [parts[0]]
    for part in parts[1:]:
        if name.lower() not in part.split("\n", 1)[0].lower():
            kept.append("## " + part)
    return "".join(kept)


def _ids(kind, text):
    return sorted(set(ID[kind].findall(text or "")))


def _report(title, errors, warnings):
    print(f"\n== {title} ==")
    for e in errors:
        print(f"  ✖ {e}")
    for w in warnings:
        print(f"  ⚠ {w}")
    if not errors and not warnings:
        print("  ✔ sin hallazgos")
    return not errors


def validate_spec(path="docs/spec.md"):
    t = _read(path)
    if t is None:
        return _report("SPEC", [f"No existe {path}"], [])
    errs, warns = [], []
    status = get_status(path)
    for s in SPEC_SECTIONS:
        if not re.search(rf"^#+\s*(\d+\.)?\s*{re.escape(s)}", t, re.I | re.M):
            errs.append(f"Falta la sección '{s}'")
    rfs = _ids("RF", _section(t, "Requisitos funcionales"))
    ac_text = _section(t, "Criterios de aceptación")
    for rf in rfs:
        if rf not in ac_text:
            errs.append(f"{rf} no está cubierto por ningún AC (usa '**Cubre:** {rf}')")
    for br in _ids("BR", _section(t, "Reglas de negocio")):
        if br not in ac_text:
            warns.append(f"{br} no aparece en ningún AC")
    if not rfs:
        errs.append("No se encontraron RF-xxx en la sección de requisitos funcionales")
    for ac in _ids("AC", ac_text):
        blk = ac_text.split(ac, 1)[1][:600].lower()
        if not (("dado" in blk or "given" in blk) and ("cuando" in blk or "when" in blk)
                and ("entonces" in blk or "then" in blk)):
            warns.append(f"{ac} no parece tener formato Dado/Cuando/Entonces")
    if status in ("APPROVED", "FROZEN"):
        for line in t.splitlines():
            if "OPEN-Q" in line and "cr" in line.lower() and "pendiente" in line.lower():
                errs.append("Pregunta crítica pendiente con SPEC cerrada: " + line.strip()[:90])
    body = _without_section(t, "Restricciones")
    for w in TECH_WORDS:
        if re.search(rf"\b{w}\b", body, re.I):
            warns.append(f"Posible decisión técnica en la SPEC: '{w}' (¿es una restricción confirmada?)")
    return _report(f"SPEC (status={status or '?'})", errs, warns)


def validate_architecture():
    pkg = _read("docs/architecture/package.md")
    if pkg is None:
        return _report("ARQUITECTURA", ["No existe docs/architecture/package.md"], [])
    errs, warns = [], []
    for s in ARCH_SECTIONS:
        if not re.search(rf"^#+.*{re.escape(s)}", pkg, re.I | re.M):
            errs.append(f"Falta la sección '{s}'")
    if len(_ids("ALT", pkg)) < 3:
        errs.append("Menos de 3 alternativas (ALT-001...)")
    if not _ids("DRV", pkg):
        errs.append("No hay Architecture Drivers (DRV-xxx)")
    adrs = sorted((ROOT / "docs/architecture/adr").glob("ADR-*.md"))
    if not adrs:
        errs.append("No hay ADR en docs/architecture/adr/")
    for a in adrs:
        st = get_status(str(a.relative_to(ROOT)))
        if not st:
            errs.append(f"{a.name} sin estado")
        if not _ids("DRV", a.read_text(encoding="utf-8")):
            warns.append(f"{a.name} no referencia ningún DRV")
    spec = _read("docs/spec.md") or ""
    for rnf in _ids("RNF", spec):
        if rnf not in pkg:
            warns.append(f"{rnf} de la SPEC no se menciona en la arquitectura")
    if not re.search(r"mermaid|\.mmd", pkg, re.I) and not list((ROOT / "docs/architecture/diagrams").glob("*.mmd")):
        warns.append("No hay diagrama Mermaid")
    return _report(f"ARQUITECTURA (status={get_status('docs/architecture/package.md') or '?'})", errs, warns)


def validate_plan():
    plan = _read("docs/plan.md")
    if plan is None:
        return _report("PLAN", ["No existe docs/plan.md"], [])
    errs, warns = [], []
    tasks = re.split(r"^### (?=TASK-)", plan, flags=re.M)[1:]
    if not tasks:
        errs.append("No hay tareas TASK-xxx")
    for t in tasks:
        tid = t.split(":", 1)[0].strip()
        m = re.search(r"\*\*Tipo:\*\*\s*([A-Za-z_-]+)", t)
        tipo = m.group(1).lower() if m else ""
        for field in PLAN_FIELDS:
            if field == "Criterios" and tipo == "infra":
                continue
            if not re.search(rf"\*\*{re.escape(field)}:\*\*\s*\S", t):
                errs.append(f"{tid}: falta o está vacío el campo '{field}'")
    spec = _read("docs/spec.md") or ""
    for ac in _ids("AC", spec):
        if ac not in plan:
            warns.append(f"{ac} no está cubierto por ninguna tarea")
    return _report(f"PLAN (status={get_status('docs/plan.md') or '?'})", errs, warns)


def validate_questions():
    sources = ["docs/spec.md", "docs/open-questions.md", "docs/architecture/package.md"]
    texts = {rel: _read(rel) or "" for rel in sources}
    errs, warns = [], []
    spec_ids = set(ID["OPEN-Q"].findall(texts["docs/spec.md"]))
    for rel, text in texts.items():
        ids = ID["OPEN-Q"].findall(text)
        repeated = {q for q in ids if ids.count(q) > 1}
        for q in sorted(repeated):
            errs.append(f"{q} repetido dentro de {rel}")
        for q in sorted(set(ids) - spec_ids):
            errs.append(f"{q} en {rel} no existe en docs/spec.md")
    if get_status("docs/spec.md") in ("APPROVED", "FROZEN"):
        for line in texts["docs/spec.md"].splitlines():
            low = line.lower()
            if "open-q" in low and ("crítica" in low or "critica" in low or "critical" in low) and "pendiente" in low:
                errs.append("Pregunta crítica pendiente con SPEC cerrada: " + line.strip()[:90])
    if not any(ID["OPEN-Q"].findall(text) for text in texts.values()):
        warns.append("No se encontraron IDs OPEN-Q-xxx")
    return _report("PREGUNTAS ABIERTAS", errs, warns)


TEST_SCAN_DIRS = ("tests", "web/src/test", "app", "web/src")
TEST_EXTS = (".py", ".js", ".ts", ".tsx", ".feature", ".md", ".java", ".go")


def _looks_like_test(name, parts=()):
    low = name.lower()
    if low.endswith(".feature"):
        return True
    if "tests" in parts or "__tests__" in parts or "web/src/test" in "/".join(parts).replace("\\", "/"):
        return True
    return bool(re.search(r"(^|[._-])(test|spec)([._-]|$)", low))


def _test_text():
    chunks = []
    seen = set()
    for base in TEST_SCAN_DIRS:
        root = ROOT / base
        if not root.exists():
            continue
        for f in root.rglob("*"):
            if not f.is_file() or f in seen or f.name in SELF_TESTS:
                continue
            if f.suffix not in TEST_EXTS:
                continue
            parts = f.relative_to(ROOT).parts
            if _looks_like_test(f.name, parts):
                seen.add(f)
                chunks.append(f.read_text(encoding="utf-8", errors="ignore"))
    return "".join(chunks), bool(chunks)


def trace():
    spec = _read("docs/spec.md")
    if spec is None:
        return _report("TRAZABILIDAD", ["No existe SPEC"], [])
    errs, warns = [], []
    plan = _read("docs/plan.md")
    qa = _read("docs/qa.md") or ""
    tests, has_tests = _test_text()
    reqs = _ids("RF", spec) + _ids("RNF", spec) + _ids("BR", spec)
    print("\n== TRAZABILIDAD ==")
    print(f"  {'ID':10} {'Plan':6} {'Código/Tests'}")
    code = ""
    for f in (ROOT / "src").rglob("*"):
        if f.is_file():
            code += f.read_text(encoding="utf-8", errors="ignore")
    for r in reqs:
        in_plan = "sí" if plan and r in plan else ("—" if plan is None else "NO")
        in_code = "sí" if r in code or r in tests else "NO"
        print(f"  {r:10} {in_plan:6} {in_code}")
        if plan is not None and in_plan == "NO":
            errs.append(f"{r} sin tarea en el plan")
    for ac in _ids("AC", spec):
        covered = ac in tests or ac.replace("-", "_") in tests or ac in qa
        if has_tests and not covered:
            errs.append(f"{ac} sin prueba (busca '{ac}' o '{ac.replace('-', '_')}' en tests/)")
    if not has_tests:
        warns.append("No hay archivos de prueba; la cobertura de AC no se puede verificar todavía")
    return _report("Resultado trazabilidad", errs, warns)


def run(kind):
    ok = {"spec": validate_spec, "architecture": validate_architecture,
          "plan": validate_plan, "questions": validate_questions, "trace": trace}[kind]()
    return ok


if __name__ == "__main__":
    kinds = sys.argv[1:] or ["spec", "architecture", "plan", "questions", "trace"]
    sys.exit(0 if all(run(k) for k in kinds) else 1)
