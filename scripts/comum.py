"""Funções comuns da skill canal-dark-narrado: caminhos, ambiente, ffmpeg e leitura do projeto."""
import json, os, re, subprocess, sys, unicodedata
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
CASA = Path(os.environ.get("CANAL_DARK_HOME", Path.home() / "canal-dark-narrado"))
AMB = CASA / "ambiente"
FONTES = CASA / "fontes"
SR = 48000


def py_amb():
    return AMB / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def garante_ambiente():
    """Se não estiver rodando no ambiente da skill, reexecuta lá dentro."""
    if Path(sys.prefix).resolve() != AMB.resolve():
        if not py_amb().exists():
            sys.exit("O ambiente ainda não foi instalado. Rode: canal.py instalar")
        sys.exit(subprocess.call([str(py_amb()), *sys.argv]))


def ffmpeg():
    try:
        import static_ffmpeg.run
        f, _ = static_ffmpeg.run.get_or_fetch_platform_executables_else_raise()
        return f
    except Exception:
        return "ffmpeg"


def projeto(p):
    p = Path(p).resolve()
    if not (p / "fala.md").exists():
        sys.exit(f"Não achei {p / 'fala.md'}. Rode primeiro: canal.py novo PASTA")
    return p


def config(p):
    c = p / "config.json"
    return json.loads(c.read_text(encoding="utf-8")) if c.exists() else {}


def blocos(p):
    t = (p / "fala.md").read_text(encoding="utf-8-sig")
    return [b.strip() for b in t.replace("\r\n", "\n").split("\n\n") if b.strip() and not b.lstrip().startswith("#")]


def tokens(s):
    s = unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()
    return re.findall(r"[a-z0-9]+", s)