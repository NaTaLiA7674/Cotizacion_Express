#!/usr/bin/env python3
"""Orquestador de agentes Spec-Driven.  Uso: python tools/agent.py --help"""
import argparse
import glob
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import console                  # noqa: E402
import llm                      # noqa: E402
import util                     # noqa: E402
import validate                 # noqa: E402
from llm import ROOT            # noqa: E402

console.configure()


def build_system(name, acfg):
    parts = [(ROOT / "agents/_common.md").read_text(encoding="utf-8"),
             (ROOT / acfg["prompt"]).read_text(encoding="utf-8")]
    for c in acfg.get("context", []):
        parts.append(f"## Plantilla/contexto: {c}\n" + (ROOT / c).read_text(encoding="utf-8"))
    parts.append("## Rutas donde puedes escribir\n" + "\n".join(f"- {a}" for a in acfg["allowed_write"]))
    return "\n\n".join(parts)


def gate(acfg):
    errs = util.check_requires(acfg.get("requires", {}))
    errs += util.check_files(acfg.get("requires_files", []))
    if errs:
        print("⛔ Compuerta humana no superada:")
        for e in errs:
            print("  -", e)
        sys.exit(1)


def cmd_doctor(a):
    ok = True

    def line(good, label, detail=""):
        nonlocal ok
        ok = ok and good
        print(f"  {'✔' if good else '✖'} {label}" + (f" — {detail}" if detail else ""))

    def note(label, detail=""):
        print(f"  · {label}" + (f" — {detail}" if detail else ""))

    print("Diagnóstico del entorno:")
    line(sys.version_info >= (3, 10), "Python >= 3.10", sys.version.split()[0])
    line(importlib.util.find_spec("openai") is not None, "openai instalado")
    line(importlib.util.find_spec("pytest") is not None, "pytest instalado")
    line((ROOT / ".env").exists(), ".env presente", "copia .env.example si falta")
    cfg = llm.load_config()
    with_keys = []
    for name, provider in cfg["providers"].items():
        if llm.has_key(name):
            with_keys.append(name)
            line(True, f"clave de {provider['api_key_env']}", name)
            line(bool(provider.get("model")), f"modelo de {name}", provider.get("model", "(vacío)"))
        else:
            note(f"{name} sin clave de {provider['api_key_env']} (opcional)")
    line(bool(with_keys), "al menos un proveedor utilizable", ", ".join(with_keys) or "ninguno")

    print("\nArtefactos del pipeline (informativo; se generan con el workflow):")
    for agent, acfg in cfg["agents"].items():
        pending = set()
        for pat in acfg.get("reads", []):
            optional = pat.endswith("?")
            pat = pat.rstrip("?")
            if not optional and not glob.glob(str(ROOT / pat), recursive=True):
                pending.add(pat)
        for rel in list(acfg.get("requires", {})) + list(acfg.get("requires_files", [])):
            if not (ROOT / rel.rstrip("?")).exists():
                pending.add(rel)
        for rel in sorted(pending):
            note(f"{agent}: falta {rel} (aún no generado)")

    print("\n✔ Entorno listo para ejecutar agentes" if ok else "\n✖ Hay problemas de entorno pendientes")
    sys.exit(0 if ok else 1)


def cmd_ping(a):
    cfg = llm.load_config()
    names = [a.provider] if a.provider else list(cfg["providers"])
    for n in names:
        if not llm.has_key(n):
            print(f"- {n}: sin clave (omitido)")
            continue
        pcfg = cfg["providers"][n]
        models = [a.model] if a.model else [pcfg["model"]] + list(pcfg.get("fallbacks", []))
        for model in models:
            try:
                r = llm.chat(n, [{"role": "user", "content": "Responde solo: OK"}],
                             max_retries=0, model=model)
                print(f"- {n} ({model}): {r.strip()[:40]}")
                break
            except llm.LLMError as e:
                print(f"- {n} ({model}): ERROR {str(e)[:200]}")


def cmd_models(a):
    for m in llm.list_models(a.provider):
        print(m)


def cmd_spec(a):
    cfg = llm.load_config()
    acfg = cfg["agents"]["specification"]
    system = build_system("specification", acfg)
    hist_path = ROOT / "docs/.history/specification.json"
    msgs = json.loads(hist_path.read_text(encoding="utf-8")) if hist_path.exists() and not a.nuevo else []
    print("Specification Agent. Comandos: /archivo ruta.txt  (envía el contenido de un archivo) · /fin (salir)")
    if msgs:
        print(f"(Conversación retomada: {len(msgs)} mensajes. Usa --nuevo para empezar de cero.)")

    def persist():
        hist_path.parent.mkdir(parents=True, exist_ok=True)
        hist_path.write_text(json.dumps(msgs, ensure_ascii=False, indent=1), encoding="utf-8")

    first = a.necesidad
    try:
        while True:
            user = first if first is not None else input("\nTú> ").strip()
            first = None
            if not user:
                continue
            if user == "/fin":
                break
            if user.startswith("/archivo "):
                user = (ROOT / user.split(" ", 1)[1].strip()).read_text(encoding="utf-8")
            msgs.append({"role": "user", "content": user})
            reply = llm.chat(acfg["provider"], [{"role": "system", "content": system}] + msgs)
            msgs.append({"role": "assistant", "content": reply})
            persist()
            print("\n" + reply + "\n")
            if util.write_outputs(reply, acfg["allowed_write"]):
                validate.validate_spec()
    except (EOFError, KeyboardInterrupt):
        print("\n(entrada cerrada; conversación guardada)")
    persist()


def cmd_run(a):
    cfg = llm.load_config()
    acfg = cfg["agents"][a.agent]
    gate(acfg)
    lim = cfg["limits"]
    reads = util.expand_reads(acfg.get("reads", []), lim["max_file_chars"], lim["max_context_chars"])
    user = "# ENTRADAS\n" + reads + "\n\n"
    if acfg.get("needs_task"):
        if not a.task:
            sys.exit("Este agente requiere --task TASK-001")
        task = util.extract_task((ROOT / "docs/plan.md").read_text(encoding="utf-8"), a.task)
        if not task:
            sys.exit(f"No encontré {a.task} en docs/plan.md")
        task_type = util.task_type(task)
        owner = cfg.get("routing", {}).get(task_type, a.agent)
        if owner != a.agent:
            sys.exit(f"{a.task} es de tipo '{task_type}' y su agente es '{owner}'. "
                     f"Usa: python tools/agent.py run {owner} --task {a.task}")
        user += f"# TAREA A EJECUTAR (solo esta)\n{task}\n\n"
    if a.extra:
        user += f"# INSTRUCCIONES ADICIONALES DEL HUMANO\n{a.extra}\n\n"
    user += "Ejecuta tu rol según tus reglas. Si falta información, pregunta en lugar de inventar."
    system = build_system(a.agent, acfg)
    print(f"▶ {a.agent} con {acfg['provider']} · entrada ≈ {len(system) + len(user):,} caracteres")
    reply = llm.chat(acfg["provider"], [{"role": "system", "content": system},
                                         {"role": "user", "content": user}])
    log = ROOT / "docs/.history" / f"{a.agent}-{time.strftime('%Y%m%d-%H%M%S')}.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(reply, encoding="utf-8")
    print("\n" + reply + "\n")
    written = util.write_outputs(reply, acfg["allowed_write"])
    print(f"(respuesta completa guardada en {log.relative_to(ROOT)})")
    if a.agent == "architecture":
        validate.validate_architecture()
    elif a.agent == "planning":
        validate.validate_plan()
    elif a.agent == "qa":
        validate.trace()
    if not written:
        print("⚠ El agente no escribió archivos. Léelo: probablemente hace preguntas. Responde con --extra \"...\"")


def cmd_approve(a):
    util.set_fm(a.path, **{("estado" if "adr" in a.path else "status"): a.status, "approved_by": a.by})
    print(f"✔ {a.path} → {a.status} (por {a.by})")


def cmd_review(a):
    cfg = llm.load_config()
    judge = cfg["judge_provider"]
    if not llm.has_key(judge):
        judge = cfg["judge_fallback"]
        print(f"(sin clave para el juez preferido; uso {judge}. Idealmente usa un modelo distinto al que generó.)")
    rubric = (ROOT / f"rubrics/{a.rubric}.md").read_text(encoding="utf-8")
    lim = cfg["limits"]
    arts = util.expand_reads(a.artifacts, lim["max_file_chars"], lim["max_context_chars"])
    sys_p = ("Eres un revisor independiente y exigente de ingeniería de software. Evalúa SOLO con evidencia "
             "de los documentos (cita IDs). No elogies sin sustento. Responde en español.")
    user = f"# RÚBRICA\n{rubric}\n\n# MATERIAL A REVISAR\n{arts}"
    reply = llm.chat(judge, [{"role": "system", "content": sys_p}, {"role": "user", "content": user}], temperature=0.1)
    out = ROOT / f"docs/reviews/{a.rubric}-{time.strftime('%Y%m%d-%H%M%S')}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(reply, encoding="utf-8")
    print(reply + f"\n\n(guardado en {out.relative_to(ROOT)})")


def cmd_tests(a):
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=short", *a.args],
                       cwd=ROOT, capture_output=True, text=True)
    out = r.stdout + r.stderr
    (ROOT / "docs/test-report.txt").write_text(out, encoding="utf-8")
    print(out[-3000:])
    print("(reporte completo en docs/test-report.txt; ahora puedes correr: python tools/agent.py run qa)")


def cmd_status(a):
    print("Estado de los artefactos:")
    for p in ["docs/spec.md", "docs/architecture/package.md", "docs/plan.md"]:
        print(f"  {p:34} {util.get_status(p) or ('(no existe)' if not (ROOT / p).exists() else '(sin status)')}")
    for adr in sorted((ROOT / "docs/architecture/adr").glob("ADR-*.md")):
        print(f"  {str(adr.relative_to(ROOT)):34} {util.get_status(str(adr.relative_to(ROOT)))}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("doctor", help="diagnóstico de entorno y configuración"); p.set_defaults(f=cmd_doctor)
    p = sp.add_parser("ping", help="probar conexión con los proveedores")
    p.add_argument("provider", nargs="?"); p.add_argument("--model"); p.set_defaults(f=cmd_ping)
    p = sp.add_parser("models", help="listar modelos disponibles"); p.add_argument("provider"); p.set_defaults(f=cmd_models)
    p = sp.add_parser("spec", help="chat con el Specification Agent")
    p.add_argument("necesidad", nargs="?"); p.add_argument("--nuevo", action="store_true"); p.set_defaults(f=cmd_spec)
    p = sp.add_parser("run", help="ejecutar architecture|planning|backend|frontend|qa")
    p.add_argument("agent", choices=["architecture", "planning", "backend", "frontend", "qa"])
    p.add_argument("--task"); p.add_argument("--extra"); p.set_defaults(f=cmd_run)
    p = sp.add_parser("approve", help="aprobación humana"); p.add_argument("path"); p.add_argument("status"); p.add_argument("--by", required=True); p.set_defaults(f=cmd_approve)
    p = sp.add_parser("review", help="revisión con rúbrica por un modelo distinto")
    p.add_argument("rubric", choices=["spec-review", "architecture-review", "plan-review", "code-review"])
    p.add_argument("artifacts", nargs="+"); p.set_defaults(f=cmd_review)
    p = sp.add_parser("validate", help="validadores determinísticos")
    p.add_argument("kind", nargs="*", default=["spec", "architecture", "plan", "questions", "trace"])
    p.set_defaults(f=lambda a: sys.exit(0 if all([validate.run(k) for k in a.kind]) else 1))
    p = sp.add_parser("tests", help="ejecutar pytest y guardar reporte"); p.add_argument("args", nargs="*"); p.set_defaults(f=cmd_tests)
    p = sp.add_parser("status", help="estado de los artefactos"); p.set_defaults(f=cmd_status)
    a = ap.parse_args()
    try:
        a.f(a)
    except llm.LLMError as e:
        print(f"⛔ {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
