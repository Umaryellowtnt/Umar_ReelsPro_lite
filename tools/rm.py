"""rm.py — общее для всех инструментов: пути, проект ролика, видео, склейки. Сам по себе ничего не делает."""
import glob, json, os, re, subprocess, sys

TOOLS = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(TOOLS); REELS = os.path.join(ROOT, "reels")
MAC, WIN = sys.platform == "darwin", os.name == "nt"
_V = os.path.join(ROOT, ".venv", "Scripts" if WIN else "bin", "python.exe" if WIN else "python")
if os.path.exists(_V) and not os.environ.get("RM_VENV") and os.path.normcase(os.path.abspath(sys.prefix)) != os.path.normcase(os.path.join(ROOT, ".venv")):
    os.environ["RM_VENV"] = "1"                                                      # install.py поставил пакеты в .venv — работаем оттуда
    r = subprocess.call([_V] + sys.argv); sys.exit(r)
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8")
    except Exception: pass


def die(msg): sys.exit("\n✗ " + msg)
def load(p, d=None):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else d
def save(p, x):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True); json.dump(x, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
def rel(p): return os.path.relpath(p, os.getcwd())
def catalog():
    """все эффекты"""
    return load(os.path.join(ROOT, "effects", "effects.json"))
def strip_of(fx):
    """полоска образца для эффекта: четыре кадра, снятые с готового ролика"""
    p = os.path.join(ROOT, "references", "strips", fx + ".jpg"); return p if os.path.exists(p) else None


def reel_dir(name):
    """имя ролика или путь к его папке → папка"""
    for d in (name, os.path.join(REELS, name)):
        if os.path.exists(os.path.join(d, "reel.json")): return os.path.abspath(d)
    have = sorted(os.listdir(REELS)) if os.path.isdir(REELS) else []
    die("нет ролика «%s». Есть: %s. Новый: python3 tools/new.py имя" % (name, ", ".join(x for x in have if not x.startswith(".")) or "пока ни одного"))


def has_speech(model="small"):
    """скачана ли модель распознавания речи"""
    h = os.environ.get("HF_HUB_CACHE") or os.path.join(os.environ.get("HF_HOME") or os.path.expanduser("~/.cache/huggingface"), "hub")
    return bool(glob.glob(os.path.join(h, "models--*faster-whisper-%s" % model, "snapshots", "*", "model.bin")))


def ready():
    """компьютер проверен: стоят UmarbekScript, пакеты и нужная версия After Effects"""
    s = load(os.path.join(ROOT, "my-setup.json"))
    if not s: die("сначала проверь компьютер и посмотри, какие скрипты и плагины стоят: python3 tools/doctor.py")
    if not s.get("ready"): die("проверка компьютера не пройдена. Запусти python3 tools/doctor.py, исправь всё с ✗ и повтори")


def opt(a, key, default=None):
    """--key значение"""
    if key in a:
        i = a.index(key)
        if i + 1 >= len(a): die("после %s нужно значение" % key)
        return a[i + 1]
    return default


def ffmpeg():
    try:
        import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception: pass
    import shutil; f = shutil.which("ffmpeg")
    if not f: die("нет ffmpeg. Запусти: python3 tools/install.py")
    return f


def probe(path):
    """ширина, высота, кадров в секунду, длина"""
    t = subprocess.run([ffmpeg(), "-hide_banner", "-i", path], stderr=subprocess.PIPE, stdout=subprocess.DEVNULL).stderr.decode("utf-8", "replace")
    m = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", t); f = re.search(r"([\d.]+) fps", t); d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", t)
    return (int(m.group(1)) if m else 0, int(m.group(2)) if m else 0, float(f.group(1)) if f else 0.0, int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3)) if d else 0.0, "Audio:" in t)


def audio(path, start=0.0, dur=None, rate=16000):
    """звук файла в numpy, моно"""
    import numpy as np
    c = [ffmpeg(), "-loglevel", "error", "-ss", "%.4f" % max(0, start)] + (["-t", "%.4f" % dur] if dur else []) + ["-i", path, "-vn", "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(c, stdout=subprocess.PIPE).stdout, dtype="<f4")


def jumps(path, start, dur, fps):
    """склейки внутри куска файла: секунды файла. Одиночный всплеск — склейка, даже если план тот же и сместились только руки; волна — просто движение"""
    import numpy as np
    w, h = 54, 96
    c = [ffmpeg(), "-loglevel", "error", "-ss", "%.4f" % start, "-t", "%.4f" % dur, "-i", path, "-an", "-vf", "fps=%.4f,scale=%d:%d,format=gray" % (fps, w, h), "-f", "rawvideo", "-"]
    b = subprocess.run(c, stdout=subprocess.PIPE).stdout; n = len(b) // (w * h)
    if n < 3: return []
    a = np.frombuffer(b[: n * w * h], dtype=np.uint8).reshape(n, h, w).astype("f4"); D = np.concatenate([[0], np.abs(a[1:] - a[:-1]).mean(axis=(1, 2))])
    M = np.array([np.median(D[max(0, i - 6):i + 7]) for i in range(n)])
    near = np.array([np.sort(np.concatenate([D[max(0, i - 5):i], D[i + 1:i + 6], [0, 0]]))[-2] for i in range(n)])
    J = [i for i in range(n) if (D[i] > 7.5 and D[i] > M[i] * 2.5 + 1.5) or (D[i] > 2.8 and D[i] > near[i] * 1.8 + 1)]
    if len(J) > max(4, dur): J = [i for i in J if D[i] > 25 and D[i] > near[i] * 2]     # экшен или мельтешащая вставка: берём только явную смену кадра
    return [start + i / fps for i in J]


def grab(path, times, w=540):
    """кадры видео → картинки Pillow"""
    from PIL import Image
    import io; out = []
    for t in times:
        b = subprocess.run([ffmpeg(), "-loglevel", "error", "-ss", "%.3f" % max(0, t), "-i", path, "-frames:v", "1", "-vf", "scale=%d:-2" % w, "-f", "image2pipe", "-c:v", "png", "-"], stdout=subprocess.PIPE).stdout
        out.append(Image.open(io.BytesIO(b)).convert("RGB") if b else None)
    return out


def font(size):
    from PIL import ImageFont
    for f in ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf", r"C:\Windows\Fonts\arial.ttf", "DejaVuSans.ttf"):
        try: return ImageFont.truetype(f, size)
        except Exception: pass
    return ImageFont.load_default()


def label(im, text, size=15):
    from PIL import ImageDraw
    ImageDraw.Draw(im).text((6, 4), text, font=font(size), fill=(255, 240, 0), stroke_width=2, stroke_fill=(0, 0, 0)); return im


NORM = lambda w: re.sub(r"[^0-9a-zа-я]+", "", str(w).lower().replace("ё", "е"))
