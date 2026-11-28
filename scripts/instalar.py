"""Instala o ambiente da skill numa pasta própria (CANAL_DARK_HOME ou ~/canal-dark-narrado)."""
import subprocess, sys, urllib.request, venv
from comum import AMB, CASA, FONTES, py_amb

BASE = ["pillow", "numpy", "opencv-python-headless", "soundfile", "static-ffmpeg", "faster-whisper", "edge-tts"]
FONTES_URL = {
    "titulo.ttf": "https://github.com/google/fonts/raw/main/ofl/archivoblack/ArchivoBlack-Regular.ttf",
    "texto.ttf": "https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz,wght%5D.ttf",
    "mono.ttf": "https://github.com/google/fonts/raw/main/ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf",
}


def main(args):
    print("Pasta da skill:", CASA)
    CASA.mkdir(parents=True, exist_ok=True)
    if not py_amb().exists():
        print("1/4 Criando o ambiente Python...")
        venv.create(AMB, with_pip=True)
    py = str(py_amb())
    print("2/4 Instalando os pacotes (alguns minutos)...")
    subprocess.check_call([py, "-m", "pip", "install", "-q", "--upgrade", "pip"])
    subprocess.check_call([py, "-m", "pip", "install", "-q", *BASE])
    if "--omnivoice" in args:
        print("   + OmniVoice (voz clonada local, precisa de placa NVIDIA; demora mais)")
        subprocess.check_call([py, "-m", "pip", "install", "-q", "torch", "torchaudio", "--index-url", "https://download.pytorch.org/whl/cu128"])
        subprocess.check_call([py, "-m", "pip", "install", "-q", "omnivoice"])
    print("3/4 Baixando as fontes (Google Fonts, licença OFL)...")
    FONTES.mkdir(exist_ok=True)
    for n, u in FONTES_URL.items():
        if not (FONTES / n).exists():
            urllib.request.urlretrieve(u, FONTES / n)
    print("4/4 Preparando o ffmpeg e o modelo de transcrição...")
    subprocess.check_call([py, "-c", "import static_ffmpeg.run as r; r.get_or_fetch_platform_executables_else_raise()"])
    subprocess.check_call([py, "-c", "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')"])
    print("Pronto. Próximo passo: canal.py novo PASTA_DO_VIDEO")