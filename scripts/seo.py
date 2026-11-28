"""SEO: autocompletar do YouTube + concorrência de cada busca (dados públicos).
Uso: canal.py busca sug "termo" ["termo" ...]      sugestões reais da busca (pt-BR)
     python canal.py seo PASTA "frase principal"   confere a publicacao.md
     canal.py busca top "busca" ["busca" ...]      10 primeiros vídeos: views, idade, canal e mediana"""
import json, re, unicodedata, statistics, sys, time, urllib.parse, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36", "Accept-Language": "pt-BR,pt;q=0.9", "Cookie": "SOCS=CAI"}
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25).read().decode("utf-8", "replace")
def sug(q):
    r = get("https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&hl=pt-BR&gl=BR&ie=utf-8&oe=utf-8&q=" + urllib.parse.quote(q))
    return json.loads(r)[1]
def anda(o, k):
    if isinstance(o, dict):
        if k in o: yield o[k]
        for v in o.values(): yield from anda(v, k)
    elif isinstance(o, list):
        for v in o: yield from anda(v, k)
def tx(o):
    return (o or {}).get("simpleText") or "".join(r.get("text", "") for r in (o or {}).get("runs", []))
def top(q, n=10):
    h = get("https://www.youtube.com/results?hl=pt-BR&gl=BR&search_query=" + urllib.parse.quote(q))
    d = json.loads(re.search(r"var ytInitialData = (\{.*?\});</script>", h, re.S).group(1))
    out, vistos = [], set()
    for v in anda(d, "videoRenderer"):
        if v.get("videoId") in vistos: continue
        vistos.add(v.get("videoId"))
        s = re.sub(r"\D", "", tx(v.get("viewCountText")))
        out.append((int(s or 0), tx(v.get("publishedTimeText")), tx(v.get("ownerText")), tx(v.get("title"))))
    return out[:n]
def nrm(s):
    return unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()
def valida(pasta, frase):
    t = open(pasta + "/publicacao.md", encoding="utf-8").read()
    tit = re.search(r"## Título\s+\*\*(.+?)\*\*", t).group(1)
    desc = re.search(r"## Descrição\s+```\n(.*?)```", t, re.S).group(1)
    tags = re.search(r"## Tags\s+```\n(.*?)```", t, re.S).group(1).strip()
    caps = [int(a) * 60 + int(b) for a, b in re.findall(r"^(\d\d):(\d\d) ", desc, re.M)]
    pal = [p for p in nrm(frase).split() if len(p) > 2]
    ok = lambda c, s: print(("OK   " if c else "FALHA"), s)
    ok(nrm(frase) in nrm(tit), f"frase exata no título: {tit}")
    ok(0 <= nrm(tit).find(pal[0]) < 25, "frase no começo do título")
    ok(len(tit) <= 70, f"título com {len(tit)} caracteres (até 70)")
    ok(nrm(frase) in nrm(desc[:200]), "frase exata nos 200 primeiros caracteres da descrição")
    ok(len(desc) <= 5000, f"descrição com {len(desc)} caracteres")
    ok(len(tags) <= 500, f"tags com {len(tags)} caracteres (limite 500)")
    ok(nrm(tags.split(",")[0]) == nrm(frase), "1ª tag = frase principal")
    ok(1 <= len(re.findall(r"#\w+", desc)) <= 3, "1 a 3 hashtags")
    ok(len(caps) >= 3 and caps[0] == 0 and all(b - a >= 10 for a, b in zip(caps, caps[1:])), f"{len(caps)} capítulos válidos")
    ok("youtube.com/watch" in desc or "youtu.be/" in desc, "link para outro vídeo do canal")
def cli(argv):
    sys.argv = ["seo.py", *argv]
    main_()


def main_():
    if sys.argv[1] == "valida":
        valida(sys.argv[2], sys.argv[3]); return
    for q in sys.argv[2:]:
        if sys.argv[1] == "sug":
            print(q, "->", " | ".join(sug(q)))
        else:
            t = top(q); print(f"\n## {q} · mediana {statistics.median([x[0] for x in t]) if t else '-':} · mín {min(x[0] for x in t) if t else '-'}")
            for x in t: print(f"  {x[0]:>9} | {x[1]:<14} | {x[2][:22]:<22} | {x[3][:80]}")
        time.sleep(.8)

if __name__ == "__main__":
    main_()
