"""Narração: gera um áudio por bloco do fala.md, encurta as pausas longas, junta tudo em audio/voz.wav,
transcreve com o Whisper (tempo de cada palavra) e compara com o roteiro para achar tomadas ruins.
Motores (config.json > voz > motor):
  "edge"      grátis, precisa de internet, sem placa de vídeo (padrão)
  "omnivoice" local, clona a SUA voz a partir de uma gravação (precisa de placa NVIDIA e de instalar com --omnivoice)
Uso: canal.py voz PASTA [números dos blocos para refazer]"""
import asyncio, difflib, json, re, subprocess, sys, wave
import numpy as np
from comum import SR, blocos, config, ffmpeg, projeto, tokens

PADRAO = {"motor": "edge", "nome": "pt-BR-AntonioNeural", "velocidade": "+8%", "whisper": "small",
          "pausa_max": .45, "entre_blocos": .3}


def ler(arq):
    out = subprocess.run([ffmpeg(), "-v", "error", "-i", str(arq), "-af", "highpass=f=70", "-ac", "1", "-ar", str(SR),
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(out, np.int16).astype(np.float32) / 32768


def grava(arq, x):
    with wave.open(str(arq), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def corta_pausas(x, teto=.45, ini=.28):
    """Silêncios internos acima de `ini` segundos ficam com 20% do excesso, até `teto`."""
    n = SR // 50
    m = len(x) // n
    if m < 3:
        return x
    r = 20 * np.log10(np.sqrt((x[:m * n].reshape(-1, n) ** 2).mean(1)) + 1e-9)
    q = r < np.percentile(r, 90) - 30
    out, i = [], 0
    while i < m:
        j = i
        while j < m and q[j] == q[i]:
            j += 1
        s = x[i * n:j * n]
        d = len(s) / SR
        if q[i] and d > ini and 0 < i and j < m:
            k = int(min(teto, ini + (d - ini) * .2) * SR / 2)
            h = min(240, k)
            a, b = s[:k].copy(), s[-k:].copy()
            a[-h:] *= np.linspace(1, 0, h); b[:h] *= np.linspace(0, 1, h)
            s = np.concatenate([a, b])
        out.append(s); i = j
    return np.concatenate(out + [x[m * n:]])


def gera_edge(textos, cfg, destino):
    import edge_tts

    async def um(t, arq):
        await edge_tts.Communicate(t, cfg["nome"], rate=cfg.get("velocidade", "+0%")).save(str(arq))
    for t, arq in textos:
        mp3 = arq.with_suffix(".mp3")
        asyncio.run(um(t, mp3))
        grava(arq, ler(mp3)); mp3.unlink()
        print("  pronto:", arq.name, flush=True)


def gera_omni(textos, cfg, p):
    import torch
    from omnivoice import OmniVoice
    ref = p / cfg.get("referencia", "minha-voz.wav")
    if not ref.exists():
        sys.exit(f"Grave 10 a 20 s da sua voz e salve como {ref.name} na pasta do projeto.")
    from faster_whisper import WhisperModel
    ref_txt = " ".join(s.text for s in WhisperModel("small", device="cpu", compute_type="int8").transcribe(str(ref), language="pt")[0])
    m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cuda", dtype=torch.float16)
    for i, (t, arq) in enumerate(textos):
        torch.manual_seed(5521 + i)
        g = m.generate(text=t, language="Portuguese", ref_audio=str(ref), ref_text=ref_txt, num_step=48, guidance_scale=1.5,
                       speed=float(cfg.get("velocidade", 1.1)), audio_chunk_threshold=99999)[0]
        x = g.detach().float().cpu().numpy().reshape(-1)
        import soundfile as sf
        tmp = arq.with_suffix(".tmp.wav"); sf.write(tmp, x, m.sampling_rate)
        grava(arq, ler(tmp)); tmp.unlink()
        print("  pronto:", arq.name, flush=True)


def norm(s):
    return " ".join(tokens(s))


def main(args):
    p = projeto(args[0])
    refazer = {int(a) for a in args[1:]}
    cfg = {**PADRAO, **config(p).get("voz", {})}
    au = p / "audio"; au.mkdir(exist_ok=True)
    bl = blocos(p)
    faltam = [(t, au / f"bloco-{i:02}.wav") for i, t in enumerate(bl, 1) if i in refazer or not (au / f"bloco-{i:02}.wav").exists()]
    print(f"{len(bl)} blocos; gerando {len(faltam)} com o motor {cfg['motor']}...")
    if faltam:
        (gera_omni(faltam, cfg, p) if cfg["motor"] == "omnivoice" else gera_edge(faltam, cfg, p))
    partes, pedacos, t = [], [], 0.0
    for i, txt in enumerate(bl, 1):
        s = corta_pausas(ler(au / f"bloco-{i:02}.wav"), cfg["pausa_max"])
        if i > 1:
            pedacos.append(np.zeros(int(SR * cfg["entre_blocos"]), np.float32)); t += cfg["entre_blocos"]
        partes.append({"id": i, "texto": txt, "ini": round(t, 3)})
        pedacos.append(s); t += len(s) / SR
        partes[-1]["fim"] = round(t, 3)
    pedacos.append(np.zeros(int(SR * 6), np.float32))   # respiro para a tela final
    voz = np.concatenate(pedacos)
    voz = voz / max(1e-6, float(np.abs(voz).max())) * .89
    grava(au / "voz.wav", voz)
    print(f"voz.wav: {len(voz) / SR:.1f} s. Transcrevendo para medir cada palavra...")
    from faster_whisper import WhisperModel
    mdl = WhisperModel(cfg["whisper"], device="cpu", compute_type="int8")
    segs, _ = mdl.transcribe(voz[::3], language="pt", word_timestamps=True, condition_on_previous_text=False)
    pal = [[round(w.start, 3), round(w.end, 3), w.word.strip()] for s in segs for w in (s.words or [])]
    (au / "palavras.json").write_text(json.dumps(pal, ensure_ascii=False), encoding="utf-8")
    print("\nConferência (texto do roteiro x o que a voz falou):")
    for m in partes:
        ouvido = " ".join(w[2] for w in pal if m["ini"] - .05 <= w[0] < m["fim"])
        r = difflib.SequenceMatcher(None, norm(m["texto"]).split(), norm(ouvido).split()).ratio()
        m["sim"] = round(r, 3)
        print(f"  {m['id']:02} {r:.2f}{'  <<< ouça e refaça se precisar' if r < .8 else ''}")
    (au / "partes.json").write_text(json.dumps(partes, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Pronto. Próximo passo: escrever o plano.json e rodar canal.py quadros PASTA")