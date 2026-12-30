#!/usr/bin/env python3
"""words.py — речь ролика → время каждого слова (words.json) и планы (cuts, plan.txt).

  python3 tools/words.py имя                      распознать речь с таймлайна (первый раз скачает модель, около 500 МБ)
  python3 tools/words.py имя --model large-v3-turbo   точнее, но дольше и больше
  python3 tools/words.py имя --srt субтитры.srt   взять время из готовых субтитров (Premiere, CapCut)
  python3 tools/words.py имя --lang en            речь не на русском
  python3 tools/words.py имя --plans              человек перерезал картинку: пересчитать планы, речь не трогать
Слово распозналось с ошибкой — поправь его в words.json, время не трогай.
"""
import os, re, sys
import rm, ae, scan, plans, resolve


def mix(segs, dur, rate=16000):
    """собрать звук таймлайна из файлов: какие куски стоят, такие и берём"""
    import numpy as np
    o = np.zeros(int(dur * rate) + rate, "f4")
    for g in segs:
        if not g["audio"] or not os.path.exists(g["file"]): continue
        x = rm.audio(g["file"], g["src"], (g["b"] - g["a"]) * g["rate"], rate)
        if abs(g["rate"] - 1) > 0.001 and len(x): x = np.interp(np.arange(0, len(x), g["rate"]), np.arange(len(x)), x).astype("f4")
        i = int(g["a"] * rate); x = x[: max(0, len(o) - i)]; o[i:i + len(x)] += x
    return o[: int(dur * rate)]


def listen(x, model, lang="ru"):
    try: from faster_whisper import WhisperModel
    except Exception: rm.die("нет распознавания речи. Запусти: python3 tools/install.py   (или дай готовые субтитры: --srt файл.srt)")
    import numpy as np
    try: import ctranslate2, logging; ctranslate2.set_log_level(logging.ERROR)       # чтобы не пугал английскими подсказками
    except Exception: pass
    m = WhisperModel({"large-v3-turbo": "mobiuslabsgmbh/faster-whisper-large-v3-turbo"}.get(model, model), device="cpu", compute_type="int8"); p = float(np.abs(x).max() or 1)
    S, _ = m.transcribe(x / p * 0.9, language=lang, word_timestamps=True, condition_on_previous_text=False, beam_size=5)
    return tidy([[round(w.start, 3), round(w.end, 3), w.word.strip()] for s in S for w in (s.words or []) if w.word.strip()])


def tidy(W):
    """склеить куски одного слова («из» + «-за», «3» + «.0») и убрать титры, которые распознавание дописывает в тишине"""
    o = []
    for w in W:
        if o and re.match(r"^[-.,]\w", w[2]): o[-1][2] += w[2]; o[-1][1] = max(o[-1][1], w[1])
        else: o.append(w)
    for i, w in enumerate(o):
        if i >= len(o) - 8 and re.match(r"(?i)^(корректор|редактор)$", w[2]) and re.search(r"(?i)егоров|синецк|семкин|субтитр", " ".join(q[2] for q in o[i:])): return o[:i]
        if i >= len(o) - 8 and re.match(r"(?i)^(субтитры|продолжение)$", w[2]) and re.match(r"(?i)^(сделал|создавал|подогнал|следует)", (o[i + 1][2] if i + 1 < len(o) else "")): return o[:i]
    return o


def srt(path):
    """субтитры → слова: время внутри строки делим по длине слов"""
    T = lambda s: sum(float(v) * k for v, k in zip(re.split("[:]", s.replace(",", ".")), (3600, 60, 1))); W = []
    if not os.path.exists(path): rm.die("нет файла " + path)
    raw = open(path, "rb").read(); text = None
    for enc in ("utf-16",) if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "cp1251"):     # старые программы на Windows пишут не в UTF-8
        try: text = raw.decode(enc); break
        except UnicodeDecodeError: pass
    for b in re.split(r"\n\s*\n", (text or "").replace("\r\n", "\n").replace("\r", "\n")):
        m = re.search(r"([\d:.,]+)\s*-->\s*([\d:.,]+)[^\n]*\n([\s\S]+)", b)
        if not m: continue
        a, e = T(m.group(1)), T(m.group(2)); ws = re.sub(r"<[^>]+>", "", m.group(3)).split(); n = sum(len(w) + 1 for w in ws); t = a
        for w in ws: d = (e - a) * (len(w) + 1) / n; W.append([round(t, 3), round(t + d * 0.92, 3), w]); t += d
    return W


def cuts(scan):
    """границы планов: где кончается кусок видео и где склейка внутри самого файла"""
    V = [g for g in scan["segs"] if g["video"] and os.path.exists(g["file"]) and rm.probe(g["file"])[0]]; end = max([g["b"] for g in V] or [scan["dur"]]); P = {0.0, round(end, 3)}; fps = scan["fps"]
    for g in V:
        for t in (g["a"], g["b"]): P.add(round(t, 3))
        for t in rm.jumps(g["file"], g["src"], (g["b"] - g["a"]) * g["rate"], g.get("fps") or fps): P.add(round(g["a"] + (t - g["src"]) / g["rate"], 3))
    out = []
    for t in sorted(P):
        if out and t - out[-1] < 0.2:                                                # обрывок короче 0.2 с — это не план
            if t == max(P): out[-1] = t
            continue
        out.append(round(round(t * fps) / fps, 3) if 0 < t < end else t)
    return out


def lead(W, C):
    """голос часто начинает фразу чуть раньше склейки: первые слова новой фразы относим к новому плану, иначе они мелькнут на старом"""
    for i, w in enumerate(W):
        if i and not re.search(r"[.!?…]$", W[i - 1][2]): continue
        t = next((t for t in C[1:-1] if 0 < t - w[0] <= 0.4), None)
        if t is None or re.search(r"[.!?…]$", w[2]) and w[1] < t + 0.1: continue      # «Да.» целиком на старом плане — пусть там и будет
        for k in range(i, len(W)):                                                   # следующие слова не должны оказаться раньше сдвинутого
            if W[k][0] >= t: break
            W[k] = [round(t, 3), round(max(W[k][1], t + 0.12), 3), W[k][2]]; t += 0.12
    return W


def main(a):
    if not a or a[0].startswith("-"): print(__doc__); return
    d = rm.reel_dir(a[0]); f = os.path.join(d, "reel.json"); R = rm.load(f); s = scan.scan(R["comp"]); rm.save(os.path.join(d, "scan.json"), s)          # человек мог перерезать таймлайн
    if "--srt" in a: W = srt(rm.opt(a, "--srt"))
    elif "--plans" in a: W = rm.load(os.path.join(d, "words.json"), [])
    else:
        x = mix(s["segs"], s["dur"])
        if not len(x) or float(abs(x).max()) < 0.003: rm.die("на таймлайне нет слышной речи. Проверь, что голос включён, или дай субтитры: --srt файл.srt")
        print("слушаю %.0f с речи…%s" % (s["dur"], "" if rm.has_speech(rm.opt(a, "--model", "small")) else " Первый раз скачивается модель с huggingface.co, это несколько минут"), flush=True); W = listen(x, rm.opt(a, "--model", "small"), rm.opt(a, "--lang", "ru"))
    if not W: rm.die("слов не нашлось")
    R["cuts"] = cuts(s); W = lead(W, R["cuts"]); rm.save(os.path.join(d, "words.json"), W); rm.save(f, R); t = resolve.table(R, W); open(os.path.join(d, "plan.txt"), "w", encoding="utf-8").write(t + "\n"); F = plans.look(d)
    print("слов %d, планов %d\n\n%s\n\nПрочитай %s: слова с ошибкой поправь в words.json, время не трогай.\nОткрой %s: так выглядит каждый план%s." % (len(W), len(R["cuts"]) - 1, t, rm.rel(os.path.join(d, "plan.txt")), rm.rel(os.path.join(d, "plans.jpg")), ", лицо найдено на %d, текст встанет под ним сам" % len([x for x in F if x]) if any(F) else ". Лица система не нашла: следи за ними сама и двигай текст полем y"))


if __name__ == "__main__": main(sys.argv[1:])
