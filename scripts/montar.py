"""Montagem: desenha o vídeo quadro a quadro a partir do plano.json, sincronizado com cada palavra da narração.
Uso: canal.py quadros PASTA   (folha com 1 quadro de cada cena, para revisar antes)
     canal.py render PASTA    (vídeo final com música, efeitos e legendas .srt)"""
import json, math, subprocess, sys, wave
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from comum import FONTES, SR, config, ffmpeg, projeto, tokens

W, H, FPS = 1920, 1080, 30
TEMA = {"fundo": [222, 219, 246], "tinta": [24, 20, 48], "destaque": [92, 60, 224], "alerta": [232, 38, 66],
        "ok": [0, 140, 96], "marca": [255, 214, 64], "cinza": [112, 108, 140], "papel": [255, 255, 255]}
P = None
C = {}
PAL = []
PERS = None


# ---------------------------------------------------------------- base
def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


@lru_cache(None)
def fonte(tipo, tam):
    arq = {"titulo": "titulo.ttf", "texto": "texto.ttf", "mono": "mono.ttf"}[tipo]
    try:
        f = ImageFont.truetype(str(FONTES / arq), int(tam))
        if tipo == "texto":
            try:
                f.set_variation_by_axes([14, 700])
            except Exception:
                pass
        return f
    except OSError:
        return ImageFont.load_default(int(tam))


def cor(k):
    """Letra minúscula = cor do texto; MAIÚSCULA = texto branco numa caixa daquela cor."""
    nome = {"t": "tinta", "d": "destaque", "a": "alerta", "o": "ok", "c": "cinza", "m": "marca"}[k.lower()]
    c = tuple(C[nome])
    if k.isupper():
        return (tuple(C["tinta"]) if k == "M" else tuple(C["papel"])), c
    return c, None


def cola(base, im, cx, cy, esc=1.0, alfa=1.0):
    if alfa <= 0:
        return
    if esc != 1.0:
        im = im.resize((max(1, int(im.width * esc)), max(1, int(im.height * esc))), Image.BILINEAR)
    if alfa < 1:
        im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * alfa)))
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


@lru_cache(maxsize=600)
def bloco(s, tam, k="t", tipo="titulo"):
    f = fonte(tipo, tam)
    tc, fundo = cor(k)
    bb = f.getbbox(s)
    pad = 60 if fundo else 12
    w, h = bb[2] - bb[0] + pad, int(tam * 1.22) + (24 if fundo else 0)
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    if fundo:
        d.rounded_rectangle((0, 0, w - 1, h - 1), 12, fill=fundo + (255,))
    d.text((pad / 2 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), s, font=f, fill=tc + (255,))
    return im


def ajusta(s, tam, larg, tipo="titulo"):
    while tam > 20 and fonte(tipo, tam).getlength(s) > larg:
        tam -= 4
    return tam


def linhas(base, ls, t, cx=W / 2, cy=H / 2, tam=150, larg=1640):
    its = [bloco(s, ajusta(s, tam, larg - 70), k) for s, k in ls]
    y = cy - (sum(i.height for i in its) + 18 * (len(its) - 1)) / 2
    for i, im in enumerate(its):
        lt = t - i * .12
        if lt >= 0:
            cola(base, im, cx, y + im.height / 2 + 30 * (1 - ease(lt / .22)), 1, min(1, lt / .1))
        y += im.height + 18


@lru_cache(maxsize=40)
def _sombra(w, h):
    m = Image.new("L", (w + 100, h + 100), 0)
    ImageDraw.Draw(m).rounded_rectangle((50, 50, 50 + w, 50 + h), 18, fill=120)
    s = Image.new("RGBA", m.size, (20, 10, 50, 0)); s.putalpha(m.filter(ImageFilter.GaussianBlur(22)))
    return s


def sombra(base, im, cx, cy, alfa=1.0):
    cola(base, _sombra(im.width, im.height), cx + 8, cy + 16, 1, alfa)
    cola(base, im, cx, cy, 1, alfa)


def cartao(w, h, fundo="papel"):
    im = Image.new("RGBA", (int(w), int(h)))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), 16, fill=tuple(C[fundo]) + (255,))
    return im


def rodape(base, s):
    cola(base, bloco(s, 28, "c", "texto"), W / 2, H - 40)


@lru_cache(None)
def fundo_base():
    yy, xx = np.mgrid[:H, :W].astype(np.float32)
    a = np.zeros((H, W, 3), np.float32); a[:] = C["fundo"]
    a += (14 * np.exp(-(((xx - 500) / 800) ** 2 + ((yy - 250) / 500) ** 2)))[..., None]
    a += np.random.default_rng(5).normal(0, 1.3, (H, W, 1))
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im)
    pc = tuple(int(v * .88) for v in C["fundo"])
    for x in range(30, W, 60):
        for y in range(30, H, 60):
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=pc)
    return im


def novo():
    return fundo_base().copy()


@lru_cache(maxsize=30)
def pose(nome, alt):
    if not PERS:
        return None
    f = PERS / f"{nome}.png"
    if not f.exists():
        fs = sorted(PERS.glob("*.png"))
        if not fs:
            return None
        f = fs[0]
    p = Image.open(f).convert("RGBA")
    p = p.crop(p.getchannel("A").getbbox() or (0, 0, p.width, p.height))
    return p.resize((int(p.width * alt / p.height), alt), Image.LANCZOS)


@lru_cache(maxsize=40)
def imagem(n):
    f = Path(n) if Path(n).is_absolute() else P / "imagens" / n
    return Image.open(f).convert("RGB")


def quando(c, v):
    """Número = segundos desde o início da cena; texto = momento em que a narração diz essas palavras."""
    if not isinstance(v, str):
        return float(v)
    alvo = tokens(v)
    toks = [(a, tk) for a, b, w in PAL for tk in tokens(w)]
    for i, (ts, tk) in enumerate(toks):
        if c["_t0"] - .3 <= ts <= c["_t1"] + .5 and [x[1] for x in toks[i:i + len(alvo)]] == alvo:
            return ts - c["_t0"]
    print("  aviso: âncora interna não achada:", v)
    return 1.0


def selo(base, c, t, y=860):
    if c.get("selo") and t > quando(c, c.get("at_selo", 1.2)):
        u = t - quando(c, c.get("at_selo", 1.2))
        k = bloco(c["selo"], ajusta(c["selo"], 88, 1300), c.get("cor_selo", "A"))
        cola(base, k, W / 2, y, 1 + .5 * (1 - ease(u / .16)), min(1, u / .06))


# ---------------------------------------------------------------- cenas
def cena_titulo(c, t, d):
    im = novo(); linhas(im, c["linhas"], t, tam=c.get("tam", 150))
    if c.get("sub"):
        rodape(im, c["sub"])
    return im


def cena_numero(c, t, d):
    im = novo()
    v = c["valor"]
    num = isinstance(v, (int, float))
    txt = lambda x: c.get("pre", "") + (f"{int(round(x)):,}".replace(",", ".") if num else str(v)) + c.get("suf", "")
    tem_p = c.get("pose") and pose(c["pose"], 860)
    cx, larg = (700, 1100) if tem_p else (W / 2, 1600)
    tam = ajusta(txt(v if num else 0), c.get("tam", 320), larg)
    cola(im, bloco(txt(v * ease(t / 1.0) if num else v), tam, c.get("cor", "d")), cx, H / 2 - 50, 1 + .12 * (1 - ease(t / .2)), min(1, t / .08))
    if t > .3:
        linhas(im, [(c.get("rotulo", ""), "T")], t - .3, cx=cx, cy=H / 2 + 200, tam=64, larg=larg)
    if tem_p:
        p = pose(c["pose"], 860); cola(im, p, 1540 + 80 * (1 - ease(t / .3)), H + 20 - p.height / 2, 1, min(1, t / .12))
    if c.get("sub"):
        rodape(im, c["sub"])
    return im


def cena_pose(c, t, d):
    im = novo()
    if not pose(c.get("pose", "padrao"), 960):
        linhas(im, c["linhas"], t, tam=c.get("tam", 140)); return im
    dd = ImageDraw.Draw(im)
    dd.ellipse((1030, 170, 1870, 1010), fill=tuple(C["destaque"]) + (255,))
    p = pose(c.get("pose", "padrao"), 960)
    if p:
        cola(im, p, 1450 + 80 * (1 - ease(t / .28)), H + 24 - p.height / 2, 1, min(1, t / .1))
    linhas(im, c["linhas"], t - .12, cx=560, cy=H / 2, tam=c.get("tam", 120), larg=960)
    return im


def cena_lista(c, t, d):
    im = novo()
    its = c["itens"]; n = len(its)
    ats = [quando(c, a) for a in c.get("ats", [.2 + .5 * i for i in range(n)])]
    esp = min(180, 780 / n)
    for i, (s, mk) in enumerate(its):
        if t < ats[i]:
            continue
        lt = t - ats[i]
        y = 200 + (H - 300) / 2 - (n - 1) * esp / 2 + i * esp
        fo = cartao(1500, esp - 24); dd = ImageDraw.Draw(fo); h2 = fo.height / 2
        k = C["alerta"] if mk == "x" else C["ok"] if mk == "ok" else C["tinta"]
        dd.ellipse((40, h2 - 40, 120, h2 + 40), fill=tuple(k))
        if mk == "x":
            dd.line((64, h2 - 16, 96, h2 + 16), fill=tuple(C["papel"]), width=9); dd.line((64, h2 + 16, 96, h2 - 16), fill=tuple(C["papel"]), width=9)
        elif mk == "ok":
            dd.line([(60, h2), (76, h2 + 16), (102, h2 - 18)], fill=tuple(C["papel"]), width=9)
        else:
            dd.text((80, h2), str(mk), font=fonte("titulo", 46), fill=tuple(C["marca"]), anchor="mm")
        dd.text((160, h2), s, font=fonte("texto", ajusta(s, 50, 1290, "texto")), fill=tuple(C["tinta"]), anchor="lm")
        sombra(im, fo, W / 2 + 60 * (1 - ease(lt / .25)), y, min(1, lt / .12))
    if c.get("titulo"):
        linhas(im, [(c["titulo"], c.get("cor_titulo", "D"))], t, cy=110, tam=62)
    if c.get("sub"):
        rodape(im, c["sub"])
    return im


JX, JY, JW, JH, BAR = 120, 102, 1680, 872, 62


@lru_cache(maxsize=12)
def moldura(url):
    im = Image.new("RGBA", (JW, JH + BAR)); d = ImageDraw.Draw(im)
    esc = tuple(int(v * .55) for v in C["destaque"])
    d.rounded_rectangle((0, 0, JW - 1, JH + BAR - 1), 20, fill=esc + (255,))
    for i, k in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):
        d.ellipse((26 + i * 34, 20, 48 + i * 34, 42), fill=k)
    d.rounded_rectangle((150, 10, JW - 30, 52), 21, fill=tuple(min(255, v + 30) for v in esc) + (255,))
    d.text((176, 31), url, font=fonte("texto", 28), fill=(235, 232, 250), anchor="lm")
    return im


def vista(c, t, iw, ih):
    ks = c.get("kfs") or [[0, [iw / 2, min(ih, iw * JH / JW) / 2, iw]]]
    ks = [(quando(c, a), v) for a, v in ks]
    v = ks[0][1]
    for (_, _), (b, dest) in zip(ks, ks[1:]):
        if t > b:
            u = ease((t - b) / .7); v = [p + (q - p) * u for p, q in zip(v, dest)]
    cx, cy, w = v
    w = min(w * (1 - .025 * min(1, t / 6)), iw, ih * JW / JH)
    h = w * JH / JW
    return min(max(cx - w / 2, 0), iw - w), min(max(cy - h / 2, 0), ih - h), w, h


def recorte(img, v):
    import cv2
    x, y, w, h = v
    M = np.float32([[JW / w, 0, -x * JW / w], [0, JH / h, -y * JH / h]])
    return Image.fromarray(cv2.warpAffine(np.asarray(img), M, (JW, JH), flags=cv2.INTER_AREA if w > JW else cv2.INTER_CUBIC))


def caneta(dd, b, u, k, tipo):
    x0, y0, x1, y1 = b
    if tipo == "circulo":
        n = max(2, int(70 * u))
        pts = [((x0 + x1) / 2 + (x1 - x0) * .55 * math.cos(-2.2 + 6.7 * i / 69), (y0 + y1) / 2 + (y1 - y0) * .6 * math.sin(-2.2 + 6.7 * i / 69)) for i in range(n)]
        dd.line(pts, fill=k + (255,), width=10, joint="curve")
    elif tipo == "sublinhado":
        dd.line([(x0, y1 + 8), (x0 + (x1 - x0) * u, y1 + 8)], fill=k + (255,), width=10)
    else:
        dd.rounded_rectangle((x0, y0, x0 + max(1, (x1 - x0) * u), y1), 10, outline=k + (255,), width=8)


def quadro(im, c, t, foto, url, marcas):
    dy = int(50 * (1 - ease(t / .25)))
    sombra(im, moldura(url), W / 2, JY - BAR + (JH + BAR) / 2 + dy + 10)
    v = vista(c, t, *foto.size)
    r = recorte(foto, v).convert("RGBA"); dd = ImageDraw.Draw(r)
    x, y, w, h = v
    for mk in marcas:
        tm = t - quando(c, mk[0])
        if tm > 0:
            b = [(mk[1][0] - x) * JW / w, (mk[1][1] - y) * JH / h, (mk[1][2] - x) * JW / w, (mk[1][3] - y) * JH / h]
            caneta(dd, b, ease(tm / .45), tuple(C[{"a": "alerta", "m": "marca", "o": "ok"}[mk[3] if len(mk) > 3 else "a"]]), mk[2] if len(mk) > 2 else "circulo")
    im.paste(r, (JX, JY + dy + 10))


def cena_tela(c, t, d):
    im = novo(); quadro(im, c, t, imagem(c["img"]), c.get("url", ""), c.get("marcas", []))
    selo(im, c, t)
    if c.get("sub"):
        im.alpha_composite(bloco(c["sub"], 26, "c", "texto"), (JX + 10, H - 74))
    return im


def cena_antes_depois(c, t, d):
    im = novo()
    at = quando(c, c.get("at", 1.5)); u = ease(max(0, t - at) / .9)
    A, B = imagem(c["a"]), imagem(c["b"])
    quadro(im, c, t, A, c.get("url", ""), c.get("marcas", []) if u == 0 else [])
    if u > 0:
        r = recorte(B, vista(c, t, *B.size)); xx = int(JW * u); y = JY + 10 + int(50 * (1 - ease(t / .25)))
        im.paste(r.crop((0, 0, max(1, xx), JH)), (JX, y))
        if u < 1:
            ImageDraw.Draw(im).rectangle((JX + xx - 6, y, JX + xx + 6, y + JH), fill=tuple(C["marca"]))
    cola(im, bloco(*(("ANTES", 88, "A") if u < .5 else ("DEPOIS", 88, "O"))), W / 2, 900)
    return im


def cena_citacao(c, t, d):
    im = novo(); ls = c["texto"]
    fo = cartao(1600, 240 + len(ls) * 100); dd = ImageDraw.Draw(fo)
    dd.text((70, 72), c.get("titulo", "Fonte oficial"), font=fonte("texto", 40), fill=tuple(C["cinza"]), anchor="lm")
    tm = quando(c, c.get("at_marca", 1.0))
    for i, l in enumerate(ls):
        y = 176 + i * 100
        if i in c.get("marca", []) and t > tm:
            dd.rectangle((60, y - 42, 60 + (fonte("texto", 56).getlength(l) + 24) * ease((t - tm) / .5), y + 42), fill=tuple(C["marca"]))
        dd.text((72, y), l, font=fonte("texto", 56), fill=tuple(C["tinta"]), anchor="lm")
    dd.text((1540, fo.height - 40), c.get("fonte", ""), font=fonte("texto", 28), fill=tuple(C["cinza"]), anchor="rm")
    sombra(im, fo, W / 2, H / 2 + 20 + 40 * (1 - ease(t / .3)), min(1, t / .12))
    return im


def cena_barras(c, t, d):
    im = novo(); its = c["itens"]
    mx = max(float(v) for _, v, _, _ in its) or 1
    esp = 720 / len(its)
    for i, (n, v, k, rot) in enumerate(its):
        lt = t - quando(c, c.get("ats", [.2 + .5 * j for j in range(len(its))])[i])
        if lt < 0:
            continue
        fo = cartao(1640, esp - 30); dd = ImageDraw.Draw(fo)
        dd.text((50, 52), n, font=fonte("texto", 44), fill=tuple(C["tinta"]), anchor="lm")
        dd.rounded_rectangle((50, 92, 50 + max(16, 1150 * float(v) / mx * ease(lt / .7)), esp - 64), 14, fill=cor(k)[0] + (255,))
        dd.text((1600, (esp - 30) / 2 + 10), rot, font=fonte("titulo", 72), fill=cor(k)[0], anchor="rm")
        sombra(im, fo, W / 2, 210 + i * esp + (esp - 30) / 2, min(1, lt / .12))
    if c.get("titulo"):
        linhas(im, [(c["titulo"], "T")], t, cy=120, tam=56)
    if c.get("sub"):
        rodape(im, c["sub"])
    return im


def cena_like(c, t, d):
    im = novo(); cl = t > 1.0
    tc, fc = (tuple(C["marca"]), tuple(C["tinta"])) if cl else (tuple(C["tinta"]), tuple(C["papel"]))
    b = Image.new("RGBA", (800, 230)); dd = ImageDraw.Draw(b)
    dd.rounded_rectangle((0, 0, 799, 229), 115, fill=fc + (255,), outline=tuple(C["tinta"]) + (255,), width=6)
    pts = [(140, 175), (140, 105), (175, 97), (202, 40), (222, 36), (232, 56), (222, 97), (290, 97), (302, 113), (290, 175), (140, 175)]
    (dd.polygon(pts, fill=tc) if cl else dd.line(pts, fill=tc, width=9)); dd.rectangle((98, 103, 126, 175), fill=tc)
    dd.text((360, 115), c.get("rotulo", "Gostei"), font=fonte("texto", 88), fill=tc, anchor="lm")
    cola(im, b, 760 if PERS else W / 2, H / 2, 1 + .12 * math.sin(min(1, max(0, t - 1) / .3) * math.pi), min(1, t / .12))
    if c.get("texto"):
        cola(im, bloco(c["texto"], 46, "o", "texto"), 760 if PERS else W / 2, H / 2 + 200, 1, min(1, max(0, t - 1.2) / .2))
    p = pose(c.get("pose", "feliz"), 900)
    if p:
        cola(im, p, 1580, H + 20 - p.height / 2, 1, min(1, t / .1))
    return im


def cena_inscricao(c, t, d):
    im = novo(); tt = t; clq = .4 * d; feito = tt >= clq
    cx, cy = (760 if PERS else W / 2), 460
    b = Image.new("RGBA", (640, 150)); dd = ImageDraw.Draw(b)
    dd.rounded_rectangle((0, 0, 639, 149), 75, fill=((60, 62, 66) if feito else (230, 30, 36)) + (255,))
    dd.text((320, 75), "INSCRITO" if feito else "INSCREVER-SE", font=fonte("titulo", 66), fill=(255, 255, 255), anchor="mm")
    cola(im, b, cx, cy, (.94 if abs(tt - clq) < .12 else 1) * (.7 + .3 * ease(t / .2)))
    u = ease(tt / max(.01, clq)); mx, my = 1250 - (1250 - (cx + 150)) * u, 920 - (920 - (cy + 30)) * u
    ImageDraw.Draw(im).polygon([(mx + a * 1.3, my + bb * 1.3) for a, bb in [(0, 0), (0, 64), (16, 50), (28, 78), (40, 72), (28, 46), (50, 44)]], fill=(255, 255, 255), outline=tuple(C["tinta"]))
    if c.get("texto"):
        cola(im, bloco(c["texto"], 46, "t", "texto"), cx, 640, 1, min(1, max(0, t - .2) / .2))
    p = pose(c.get("pose", "apontando"), 860)
    if p:
        cola(im, p, 1620, H + 20 - p.height / 2, 1, min(1, t / .1))
    return im


def cena_final(c, t, d):
    """Espaço da tela final do YouTube: vídeo à esquerda e o botão de inscrição no círculo."""
    im = novo(); e = ease(t / .35); dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((134, 254, 1166, 848), 18, fill=tuple(C["alerta"]) + (int(255 * e),))
    dd.rectangle((150, 270, 1150, 832), fill=tuple(C["tinta"]) + (int(255 * e),))
    dd.ellipse((1190, 360, 1410, 580), fill=tuple(C["tinta"]) + (int(230 * e),), outline=tuple(C["alerta"]) + (int(255 * e),), width=8)
    p = pose(c.get("pose", "apontando"), 900)
    if p:
        cola(im, p.transpose(Image.FLIP_LEFT_RIGHT), 1720 + 90 * (1 - e), H + 30 - p.height / 2, 1, min(1, t / .12))
    return im


CENAS = {k[5:]: v for k, v in dict(globals()).items() if k.startswith("cena_")}
SOM = {"titulo": "whoosh", "numero": "pop", "pose": "whoosh", "lista": "clique", "tela": "whoosh", "antes_depois": "whoosh",
       "citacao": "clique", "barras": "clique", "like": "pop", "inscricao": "clique", "final": "whoosh"}


# ---------------------------------------------------------------- linha do tempo
def linha_do_tempo():
    partes = json.loads((P / "audio" / "partes.json").read_text(encoding="utf-8"))
    plano = json.loads((P / "plano.json").read_text(encoding="utf-8"))
    plano = plano["blocos"] if isinstance(plano, dict) else plano
    if len(plano) != len(partes):
        sys.exit(f"O plano.json tem {len(plano)} blocos e o fala.md tem {len(partes)}. Precisa ser 1 lista de cenas por bloco.")
    toks = [(a, tk) for a, b, w in PAL for tk in tokens(w)]
    cenas = []
    for m, lista in zip(partes, plano):
        ant = m["ini"] - .12
        for j, (anc, tipo, cfg) in enumerate(lista):
            if tipo not in CENAS:
                sys.exit(f"Bloco {m['id']}: tipo de cena desconhecido '{tipo}'. Tipos: {', '.join(CENAS)}")
            t0 = max(m["ini"] - .12, 0) if anc is None else None
            if anc is not None:
                alvo = tokens(anc)
                for i, (ts, tk) in enumerate(toks):
                    if ant + .35 <= ts <= m["fim"] and [x[1] for x in toks[i:i + len(alvo)]] == alvo:
                        t0 = ts - .05; break
                if t0 is None:
                    pos = m["texto"].lower().find(anc.lower())
                    t0 = m["ini"] + (pos / len(m["texto"]) if pos >= 0 else j / len(lista)) * (m["fim"] - m["ini"])
                    print(f"  aviso (bloco {m['id']}): âncora '{anc}' não achada na fala; usei {t0:.1f}s")
                t0 = max(t0, ant + .35)
            cenas.append(dict(t0=t0, tipo=tipo, cfg=dict(cfg), bloco=m["id"])); ant = t0
    with wave.open(str(P / "audio" / "voz.wav")) as w:
        total = w.getnframes() / w.getframerate()
    for a, b in zip(cenas, cenas[1:]):
        a["t1"] = b["t0"]
    cenas[-1]["t1"] = total
    for c in cenas:
        c["cfg"]["_t0"], c["cfg"]["_t1"] = c["t0"], c["t1"]
    return cenas, total


def quadro_em(cenas, t, ci):
    c = cenas[ci]; lt, d = t - c["t0"], c["t1"] - c["t0"]
    im = CENAS[c["tipo"]](c["cfg"], lt, d)
    if c["cfg"].get("etiqueta") and c["tipo"] not in ("like", "inscricao", "final"):
        e = bloco(c["cfg"]["etiqueta"], 30, "M", "texto"); im.alpha_composite(e, (W - e.width - 34, 22))
    a = np.asarray(im.convert("RGB")).copy()
    nq = lt * FPS
    if nq < 5:   # transição: faixa que desliza
        x = int(W * (1 - ease((nq + 1) / 5)))
        if x > 8:
            a[:, W - x:] = C["destaque"]; a[:, max(0, W - x - 8):W - x] = C["marca"]
    return a


# ---------------------------------------------------------------- som
def sintetiza():
    r = np.random.default_rng(7); s = {}
    n = int(SR * .45); t = np.arange(n) / SR
    ru = r.normal(0, 1, n); env = np.sin(np.pi * t / t[-1]) ** 2
    k = np.convolve(ru, np.ones(40) / 40, "same"); s["whoosh"] = (k - np.convolve(k, np.ones(400) / 400, "same")) * env * .5
    t2 = np.arange(int(SR * .12)) / SR; s["pop"] = np.sin(2 * np.pi * (500 + 900 * t2 / t2[-1]) * t2) * np.exp(-t2 * 30) * .5
    t3 = np.arange(int(SR * .03)) / SR; s["clique"] = r.normal(0, 1, len(t3)) * np.exp(-t3 * 300) * .4
    for kk in s:
        s[kk] = (s[kk] / (np.abs(s[kk]).max() or 1) * .16).astype(np.float32)
    return s


def mixa(cenas, total, cfg):
    with wave.open(str(P / "audio" / "voz.wav")) as w:
        voz = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    n = len(voz); mus = np.zeros(n, np.float32)
    faixas = [P / f if not Path(f).is_absolute() else Path(f) for f in cfg.get("musica", [])]
    if faixas:
        out = subprocess.run([ffmpeg(), "-v", "error", "-i", str(faixas[0]), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        m = np.frombuffer(out, np.float32)
        mus = np.tile(m, n // len(m) + 1)[:n].copy()
        env = np.abs(voz); j = SR // 20
        env = np.convolve(env, np.ones(j) / j, "same") > .02
        env = np.convolve(env.astype(np.float32), np.ones(SR // 2) / (SR // 2), "same")
        rv = float(np.sqrt(np.mean(voz ** 2))) or 1e-6; rm = float(np.sqrt(np.mean(mus ** 2))) or 1e-6
        g_fala, g_pausa = rv * 10 ** (-cfg.get("musica_db", 20) / 20) / rm, rv * 10 ** (-12 / 20) / rm
        mus *= g_pausa + (g_fala - g_pausa) * np.clip(env, 0, 1)
        fi = SR * 2; mus[:fi] *= np.linspace(0, 1, fi); mus[-fi * 2:] *= np.linspace(1, 0, fi * 2)
    fx = np.zeros(n, np.float32); sons = sintetiza(); ult = -9
    for c in cenas:
        k = c["cfg"].get("som", SOM.get(c["tipo"]))
        if k in sons and (c["t0"] - ult > 2.0 or c["tipo"] in ("like", "inscricao", "final")):
            a = int(c["t0"] * SR); s = sons[k][:max(0, n - a)]; fx[a:a + len(s)] += s; ult = c["t0"]
    mix = np.clip(voz * .92 + mus + fx, -1, 1)
    with wave.open(str(P / "audio" / "mix.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())


def legendas(cfg):
    grupos, at = [], []
    for w in PAL:
        at.append(w)
        if len(at) >= 7 or (w[2].endswith((".", "?", "!", ",")) and len(at) >= 3):
            grupos.append(at); at = []
    if at:
        grupos.append(at)
    ts = lambda x: f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{x % 60:06.3f}".replace(".", ",")
    out = []
    for i, g in enumerate(grupos, 1):
        s = " ".join(x[2] for x in g)
        for a, b in cfg.get("correcoes", {}).items():
            s = s.replace(a, b)
        out.append(f"{i}\n{ts(g[0][0])} --> {ts(g[-1][1])}\n{s}\n")
    (P / "legendas.srt").write_text("\n".join(out), encoding="utf-8")


# ---------------------------------------------------------------- comandos
def encoder():
    r = subprocess.run([ffmpeg(), "-v", "error", "-f", "lavfi", "-i", "color=s=256x256:d=.1", "-c:v", "h264_nvenc", "-f", "null", "-"], capture_output=True)
    return ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "20"] if r.returncode == 0 else ["-c:v", "libx264", "-preset", "medium", "-crf", "20"]


def main(cmd, args):
    global P, C, PAL, PERS
    P = projeto(args[0]); cfg = config(P)
    C = {**TEMA, **cfg.get("tema", {})}
    pers = cfg.get("personagem")
    PERS = (P / pers) if pers and (P / pers).is_dir() else None
    PAL = json.loads((P / "audio" / "palavras.json").read_text(encoding="utf-8"))
    cenas, total = linha_do_tempo()
    print(f"{len(cenas)} cenas, {total:.1f} s, {total / len(cenas):.1f} s por cena")
    rv = P / "revisao"; rv.mkdir(exist_ok=True)
    if cmd == "quadros":
        ims = []
        for i, c in enumerate(cenas):
            t = c["t0"] + (c["t1"] - c["t0"]) * .85
            ims.append(Image.fromarray(quadro_em(cenas, t, i)).resize((384, 216)))
        col = 5; folha = Image.new("RGB", (col * 392, math.ceil(len(ims) / col) * 224), (20, 20, 20))
        for i, im in enumerate(ims):
            folha.paste(im, ((i % col) * 392 + 4, (i // col) * 224 + 4))
        folha.save(rv / "folha.jpg", quality=90)
        print("Folha de revisão:", rv / "folha.jpg"); return
    sem = rv / "video-sem-som.mp4"
    proc = subprocess.Popen([ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-framerate", str(FPS),
                             "-i", "pipe:0", *encoder(), "-pix_fmt", "yuv420p", str(sem)], stdin=subprocess.PIPE)
    ci = 0
    for k in range(int(total * FPS)):
        t = k / FPS
        while ci < len(cenas) - 1 and cenas[ci]["t1"] <= t:
            ci += 1
        proc.stdin.write(quadro_em(cenas, t, ci).tobytes())
        if k % (FPS * 20) == 0:
            print(f"  {t:5.0f}s de {total:.0f}s", flush=True)
    proc.stdin.close(); proc.wait()
    mixa(cenas, total, cfg); legendas(cfg)
    final = P / cfg.get("arquivo", "video-final.mp4")
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", str(sem), "-i", str(P / "audio" / "mix.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-shortest", str(final)], check=True)
    print("PRONTO:", final, "| legendas:", P / "legendas.srt")