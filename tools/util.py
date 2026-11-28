"""Utilidades: front matter, protocolo de archivos, lectura de contexto."""
import glob
import re
import shutil
import time
from pathlib import Path

from llm import ROOT

FM_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?", re.S)
FILE_RE = re.compile(r"^=== FILE: (?P<path>[^\n]+?) ===[ \t]*\n(?P<body>.*?)\n?^=== END FILE ===", re.S | re.M)
PROTECTED = {"APPROVED", "FROZEN", "ACEPTADA", "ACCEPTED"}


def read_fm(path):
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    if not p.exists():
        return {}
    m = FM_RE.match(p.read_text(encoding="utf-8"))
    out = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                out[k.strip()] = v.split("#")[0].strip()
    return out


def get_status(path):
    fm = read_fm(path)
    return (fm.get("status") or fm.get("estado") or "").upper()


def set_fm(path, **kv):
    p = ROOT / path
    text = p.read_text(encoding="utf-8")
    m = FM_RE.match(text)
    if not m:
        raise SystemExit(f"{path} no tiene encabezado YAML (--- ... ---).")
    lines = m.group(1).splitlines()
    for k, v in kv.items():
        for i, line in enumerate(lines):
            if line.split(":")[0].strip() == k:
                lines[i] = f"{k}: {v}"
                break
        else:
            lines.append(f"{k}: {v}")
    p.write_text("---\n" + "\n".join(lines) + "\n---\n" + text[m.end():], encoding="utf-8")


def check_requires(requires):
    """requires = {ruta o glob: [estados válidos]} -> devuelve lista de errores."""
    errs = []
    for path, ok in requires.items():
        pattern = str(ROOT / path)
        matches = sorted(glob.glob(pattern, recursive=True)) if any(c in path for c in "*?[") else [pattern]
        files = [str(Path(m).relative_to(ROOT)) for m in matches if Path(m).is_file()]
        if not files:
            errs.append(f"No existe {path}")
            continue
        if any(get_status(f) in ok for f in files):
            continue
        found = ", ".join(f"{f}='{get_status(f) or '(vacío)'}'" for f in files)
        errs.append(f"{path}: {found} y se requiere {ok}. Revísalo y apruébalo: "
                    f"python tools/agent.py approve {files[0]} {ok[0]} --by TU_NOMBRE")
    return errs


def check_files(paths):
    """Comprueba existencia sin depender de front matter."""
    return [f"No existe {p}" for p in paths if not (ROOT / p.rstrip("?")).exists()]


def task_type(task_text):
    """Extrae el Tipo de un bloque TASK-xxx."""
    m = re.search(r"\*\*Tipo:\*\*\s*([A-Za-z_-]+)", task_text or "")
    return m.group(1).strip().lower() if m else ""


def _allowed(rel, allowed):
    return any(rel == a or (a.endswith("/") and rel.startswith(a)) for a in allowed)


def write_outputs(text, allowed):
    """Extrae bloques FILE y los escribe respetando rutas permitidas y documentos protegidos."""
    written = []
    for m in FILE_RE.finditer(text):
        rel = m.group("path").strip()
        rel = rel[2:] if rel.startswith("./") else rel
        body = m.group("body")
        target = (ROOT / rel).resolve()
        if ROOT not in target.parents and target != ROOT:
            print(f"  ✖ Ruta fuera del proyecto ignorada: {rel}")
            continue
        if not _allowed(rel, allowed):
            print(f"  ✖ Ruta no permitida para este agente, ignorada: {rel}")
            continue
        lines = body.strip("\n").splitlines()
        if len(lines) >= 2 and lines[0].startswith("```") and lines[-1].strip() == "```":
            body = "\n".join(lines[1:-1])
        if target.exists():
            if get_status(rel) in PROTECTED:
                target = target.with_name(target.name + ".new")
                print(f"  ⚠ {rel} está protegido ({get_status(rel)}); guardo propuesta en {target.name}")
            else:
                bk = ROOT / "docs" / ".backup" / time.strftime("%Y%m%d-%H%M%S") / rel
                bk.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, bk)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body.rstrip() + "\n", encoding="utf-8")
        written.append(str(target.relative_to(ROOT)))
        print(f"  ✔ escrito {target.relative_to(ROOT)}")
    return written


def expand_reads(patterns, max_file, max_total):
    """Devuelve texto con los archivos de entrada. Patrón con '?' final = opcional."""
    chunks, total = [], 0
    for pat in patterns:
        optional = pat.endswith("?")
        pat = pat.rstrip("?")
        files = sorted(glob.glob(str(ROOT / pat), recursive=True))
        files = [f for f in files if Path(f).is_file() and ".gitkeep" not in f
                 and "__pycache__" not in f and "node_modules" not in f]
        if not files and not optional:
            raise SystemExit(f"Falta la entrada obligatoria: {pat}")
        for f in files:
            rel = str(Path(f).relative_to(ROOT))
            try:
                content = Path(f).read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            if len(content) > max_file:
                content = content[:max_file] + "\n[... archivo truncado por límite ...]"
            if total + len(content) > max_total:
                chunks.append(f"<<<ARCHIVO OMITIDO POR LÍMITE DE CONTEXTO: {rel}>>>")
                continue
            total += len(content)
            chunks.append(f"<<<ARCHIVO: {rel}>>>\n{content}\n<<<FIN ARCHIVO>>>")
    return "\n\n".join(chunks)


def extract_task(plan_text, task_id):
    m = re.search(rf"^### {re.escape(task_id)}\b.*?(?=^### TASK-|^## |\Z)", plan_text, re.S | re.M)
    return m.group(0).strip() if m else None
