"""Salida segura en consolas con codificaciones restrictivas (p. ej. cp1252 en Windows)."""
import os
import sys

_REPLACEMENTS = {
    "✔": "OK", "✖": "X", "⚠": "!", "⏳": "...", "▶": ">",
    "→": "->", "·": "-", "█": "#", "—": "-",
}
_ASCII = False


def _force_ascii(text):
    out = []
    for ch in text:
        if ch in _REPLACEMENTS:
            out.append(_REPLACEMENTS[ch])
        elif ord(ch) < 128:
            out.append(ch)
        else:
            out.append("?")
    return "".join(out)


def configure():
    """Ajusta stdout/stderr una vez para que ningún símbolo rompa la salida."""
    global _ASCII
    _ASCII = os.environ.get("AGENTES_FORCE_ASCII", "") == "1"
    encoding = "ascii" if _ASCII else "utf-8"
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding=encoding, errors="backslashreplace")
        except (ValueError, OSError):
            pass


def safe_print(*args, **kwargs):
    """Imprime sustituyendo símbolos sólo si AGENTES_FORCE_ASCII=1."""
    text = " ".join(str(a) for a in args)
    if _ASCII:
        text = _force_ascii(text)
    print(text, **kwargs)
