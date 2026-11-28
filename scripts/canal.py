"""Comando único da skill canal-dark-narrado.
  canal.py instalar [--omnivoice]   cria o ambiente (uma vez)
  canal.py novo PASTA               cria um projeto de vídeo
  canal.py voz PASTA [blocos...]    gera a narração, confere e mede o tempo de cada palavra
  canal.py quadros PASTA            prévia: 1 quadro por cena numa folha (revisao/folha.jpg)
  canal.py render PASTA             vídeo final + legendas .srt
  canal.py seo PASTA "frase"        confere título, descrição, tags e capítulos (publicacao.md)
  canal.py busca sug|top "termo"    sugestões reais da busca do YouTube / quem está no top 10"""
import shutil, subprocess, sys
from pathlib import Path
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "ajuda"):
        print(__doc__); return
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "instalar":
        import instalar; instalar.main(args); return
    import comum
    comum.garante_ambiente()
    if cmd == "novo":
        p = Path(args[0]); p.mkdir(parents=True, exist_ok=True)
        for f in (AQUI.parent / "exemplo").iterdir():
            d = p / f.name
            if not d.exists():
                shutil.copytree(f, d) if f.is_dir() else shutil.copy(f, d)
        for s in ("audio", "imagens", "revisao"):
            (p / s).mkdir(exist_ok=True)
        print("Projeto criado em", p.resolve())
    elif cmd == "voz":
        import voz; voz.main(args)
    elif cmd in ("quadros", "render"):
        import montar; montar.main(cmd, args)
    elif cmd == "seo":
        import seo; seo.valida(args[0], args[1])
    elif cmd == "busca":
        import seo; seo.cli(args)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()