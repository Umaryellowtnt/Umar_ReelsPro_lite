#!/usr/bin/env python3
"""build.py — проверить план, собрать его в After Effects, снять кадры и поставить рядом с образцом.

  python3 tools/build.py имя              весь ролик
  python3 tools/build.py имя --only s03   только эти сцены (через запятую)
Результат: reels/имя/check/s03.jpg — сверху образец из references/, снизу то, что собралось; check/sheet.jpg — весь ролик.
Слои человека не трогаются: сборка ставит и убирает только свои (они называются «UR · …»).
"""
import json, os, shutil, sys
import rm, ae, check, plans, resolve

W = 460


def moments(s):
    """четыре кадра сцены: появление, середина, последнее слово, итог"""
    a, b = s["from"], s["to"]; h = sorted(x for x in (s.get("hits") or [a]) if isinstance(x, (int, float))) or [a]
    e = b - (0.75 if s["fx"] == "around" and b - a > 2.6 else min(0.12, (b - a) * 0.08))           # around к концу уже уходит
    q = [h[0] - 0.05, (h[0] + h[-1]) / 2 + 0.15, h[-1] + 0.12, e] if len(h) > 1 else [h[0] + 0.02, h[0] + 0.3, (h[0] + e) / 2 + 0.2, e]
    if s["fx"] == "around" and b - a > 3.4: q = [a + 0.6, a + 1.3, a + (b - a) * 0.58, b - 0.45]
    out = []
    for t in q:
        t = max(a + 0.02, min(e, t)); out.append(max(t, out[-1] + 0.02) if out else t)
    return [min(b - 0.02, t) for t in out]


BASE = {"ladder": 1112, "rule": 1219, "number": 1222, "shout": 1222, "spaced": 985, "repeat": 1000, "plate": 1420, "subs": 1062, "list": 1190, "say": 1120, "bubble": 1260, "choice": 1110}


def emoji(ch, d):
    """значок-эмодзи картинкой: After Effects рисует эмодзи одноцветными, поэтому берём их из системного шрифта"""
    from PIL import Image, ImageDraw, ImageFont
    out = os.path.join(d, "emoji", "-".join("%x" % ord(c) for c in ch if ord(c) != 0xFE0F) + ".png")
    if os.path.exists(out): return out
    f = "/System/Library/Fonts/Apple Color Emoji.ttc" if rm.MAC else r"C:\Windows\Fonts\seguiemj.ttf"
    if rm.MAC and native(ch, out): return out                                          # крупно и без ошибок: составной значок (человек + жест) умеет собрать только сама система
    z = 160 if rm.MAC else 420
    try: F = ImageFont.truetype(f, z)
    except Exception: rm.die("нет системного шрифта эмодзи (%s): убери emoji из плана" % f)
    im = Image.new("RGBA", (z * 2, z * 2), (0, 0, 0, 0)); ImageDraw.Draw(im).text((z // 3, z // 3), ch.replace("\ufe0f", ""), font=F, embedded_color=True); b = im.getbbox()
    if not b: rm.die("в системном шрифте нет значка «%s», возьми другой" % ch)
    square(im.crop(b), out); return out


def square(im, out):
    from PIL import Image
    n = max(im.size); o = Image.new("RGBA", (n, n), (0, 0, 0, 0)); o.paste(im, ((n - im.width) // 2, (n - im.height) // 2)); os.makedirs(os.path.dirname(out), exist_ok=True); o.save(out)


def native(ch, out):
    """нарисовать значок средствами macOS"""
    import subprocess
    from PIL import Image
    os.makedirs(os.path.dirname(out), exist_ok=True); p = out + ".tmp.png"
    subprocess.run(["osascript", "-l", "JavaScript", os.path.join(rm.ROOT, "tools", "emoji.js"), ch, p], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if not os.path.exists(p): return False
    im = Image.open(p).convert("RGBA"); im.load(); os.remove(p); b = im.getbbox()
    if b: square(im.crop(b), out)
    return bool(b)


def ready(S, d):
    """сцены с картинками значков: то, что уходит в After Effects"""
    out = []
    for s in S:
        s = dict(s)
        if s.get("emoji"): s["emojiFile"] = emoji(s["emoji"], d)
        if s.get("icons"): s["iconFiles"] = [emoji(x, d) if not rm.NORM(x) else None for x in map(str, s["icons"])]
        out.append(s)
    return out


def crop_of(s, c, moved=0, area=None):
    """какой кусок кадра сравнивать: тот же, что на образце, со сдвигом, если сцену подвинули или слова шире, чем там"""
    x0, y0, x1, y1 = c.get("crop") or [0, 0, 1080, 1920]; dx = s.get("x", 540) - c.get("example", {}).get("x", 540); dy = s["y"] - BASE[s["fx"]] if s.get("y") and s["fx"] in BASE else moved
    w, h = x1 - x0, y1 - y0; x0 = max(0, min(1080 - w, x0 + dx)); y0 = max(0, min(1920 - h, y0 + dy))
    if area:                                                                          # слова не режем краем картинки
        if area[0] < x0 + 8 or area[2] > x0 + w - 8: x0 = max(0, min(1080 - w, (area[0] + area[2]) / 2 - w / 2))
        if area[3] - area[1] <= h - 56: y0 = max(0, min(1920 - h, max(area[3] + (64 if s["fx"] in ("step", "plate") else 8) - h, min(y0, area[1] - 48))))     # сверху ещё подпись кадра
    return x0, y0, x0 + w, y0 + h


def sheet(s, pics, out, other=None, moved=0, area=None):
    """сверху полоска образца, снизу наши кадры. other = (чужой ролик, четыре секунды, левый верхний угол куска или None) — сравнить с ним, а не с нашим образцом"""
    from PIL import Image
    c = rm.catalog()[s["fx"]]; x0, y0, x1, y1 = crop_of(s, c, moved, area); w = W if (x1 - x0) >= (y1 - y0) else 300; row = []
    for p in pics:
        m = Image.open(p).convert("RGB"); k = min(m.width / 1080, m.height / 1920); ox, oy = (m.width - 1080 * k) / 2, (m.height - 1920 * k) / 2
        m = m.crop([int(v) for v in (ox + x0 * k, oy + y0 * k, ox + x1 * k, oy + y1 * k)]); row.append(m.resize((w, int(w * m.height / m.width)), Image.LANCZOS))
    h = row[0].height; ref = rm.strip_of(s["fx"]); R = Image.open(ref).convert("RGB") if ref else None
    if other:                                                                        # такой же по размеру кусок кадра из чужого ролика
        rx, ry = other[2] or crop_of(s, c)[:2]
        R = Image.new("RGB", (4 * (w + 4), h), (60, 0, 60))
        for i, m in enumerate(rm.grab(other[0], other[1], 1080)):
            if m is None: rm.die("в ролике %s нет секунды %.2f" % (other[0], other[1][i]))
            k = min(m.width / 1080, m.height / 1920); ox, oy = (m.width - 1080 * k) / 2, (m.height - 1920 * k) / 2
            R.paste(rm.label(m.crop([int(v) for v in (ox + rx * k, oy + ry * k, ox + (rx + x1 - x0) * k, oy + (ry + y1 - y0) * k)]).resize((w, h), Image.LANCZOS), "образец %.2f" % other[1][i]), (i * (w + 4), 0))
    if R: R = R.resize((4 * (w + 4), int(R.height * 4 * (w + 4) / R.width)), Image.LANCZOS)
    o = Image.new("RGB", (4 * (w + 4), h + (R.height + 6 if R else 0)), (60, 0, 60))
    if R: o.paste(R, (0, 0))
    for i, m in enumerate(row):
        rm.label(m, "%s · наш кадр %d" % (s["id"], i + 1)); o.paste(m, (i * (w + 4), R.height + 6 if R else 0))
    o.save(out, quality=88); return out


PLATES = {"plate", "bubble", "subs", "around"}         # у них своя подложка или своё место: свет под буквами не важен


def eyes(d, R, S, built, shade=()):
    """то, что глазом легко пропустить: слова на лице, белые буквы на светлом"""
    by, out = {s["id"]: s for s in S}, []
    for q in built:
        s, A = by.get(q["id"]), q.get("area")
        if not s or not A or resolve.full(s) or s.get("insert") or s["fx"] in ("around", "insert", "bubble"): continue
        f = resolve.face(R, s["from"], s["to"])
        if q.get("moved"): print("· %s %s: сдвинул на %+d, чтобы не закрывать лицо" % (s["id"], s["fx"], q["moved"]))
        if f and A[1] < f[1] + f[3] - 12 and A[3] > f[1] + 12 and A[0] < f[0] + f[2] - 12 and A[2] > f[0] + 12: out.append("%s %s: слова лежат на лице. Подбородок на %d, верх слов на %d: поставь \"y\" на %d больше или сделай слова короче" % (s["id"], s["fx"], f[1] + f[3], A[1], f[1] + f[3] + 48 - A[1]))
        v = None if s["fx"] in PLATES or s.get("look") == "dim" or s.get("kind") in ("plates",) else plans.light(d, R, (s["from"] + s["to"]) / 2, A)
        if v: v *= 1 - next((x["a"] for x in shade if x["from"] <= s["from"] + 0.02 and s["to"] <= x["to"] + 0.02), 0)
        if v and v > 125: out.append("%s %s: под словами светлая съёмка (%d из 255), белые буквы потеряются. Добавь \"look\": \"dim\" или подвинь по y" % (s["id"], s["fx"], v))
    return out


def overview(comp, P, cd):
    """весь ролик: по одному-три кадра на план"""
    from PIL import Image
    ts = []
    for a, b in P: ts += [a + (b - a) * q for q in ((0.55,) if b - a < 1.6 else (0.3, 0.8) if b - a < 4 else (0.2, 0.5, 0.85))]
    ps = ae.shots(comp, [(t, os.path.join(cd, "tmp", "o_%07.2f.png" % t)) for t in ts], 2); n, w, ims = 8, 226, []
    for t, p in zip(ts, ps):
        m = Image.open(p).convert("RGB"); ims.append(rm.label(m.resize((w, int(w * m.height / m.width)), Image.LANCZOS), "%.1f" % t))
    h = ims[0].height; o = Image.new("RGB", (min(n, len(ims)) * (w + 4), -(-len(ims) // n) * (h + 4)), (60, 0, 60))
    for i, m in enumerate(ims): o.paste(m, (i % n * (w + 4), i // n * (h + 4)))
    o.save(os.path.join(cd, "sheet.jpg"), quality=86)


def keep(cd, todo, M, only):
    """последний кадр каждой сцены, маленький: по нему final.py проверит готовый файл"""
    from PIL import Image
    d = os.path.join(cd, "last")
    if not only: shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d, exist_ok=True)
    for s in todo: m = Image.open(M[s["id"]][-1][1]).convert("RGB"); m.resize((360, int(360 * m.height / m.width)), Image.LANCZOS).save(os.path.join(d, s["id"] + ".jpg"), quality=92)


def main(a):
    if not a or a[0].startswith("-"): print(__doc__); return
    d = rm.reel_dir(a[0]); name = os.path.basename(d); R = rm.load(os.path.join(d, "reel.json")); S, E, H = check.check(d); check.show(E, H)
    if E: rm.die("план с ошибками, сборки не было. Исправь reels/%s/reel.json и повтори" % name)
    only = [x for x in (rm.opt(a, "--only", "") or "").split(",") if x]; miss = [x for x in only if x not in [s["id"] for s in S]]
    if miss: rm.die("нет сцен: %s. Есть: %s" % (", ".join(miss), ", ".join(s["id"] for s in S)))
    plan = {"comp": R["comp"], "root": rm.ROOT, "dir": d, "fonts": R.get("fonts"), "scenes": ready(S, d), "clear": not only, "entry": bool(R.get("entry"))}; f = resolve.face(R, 0, 1)
    if f: plan["entryAt"] = [f[0] + f[2] / 2.0, f[1] + f[3] / 2.0]
    plan["shade"] = plans.shade(d, R)
    if plan["shade"]: print("· съёмка светлая: кладу мягкую тень под текст, %d%%. Не нравится — \"shade\": false в reel.json" % round(100 * plan["shade"][0]["a"]))
    ae.alive(); r = ae.js("(function(){ %s return RM.build(%s, %s); })();" % (ae.LIB, json.dumps(plan, ensure_ascii=False), json.dumps(only) if only else "null"))
    print("собрано сцен: %d за %.0f с, шрифт %s, рукописный %s" % (len(r["scenes"]), r["ms"] / 1000.0, r["font"], r["script"] or "нет, вместо него курсив"))
    r["audit"] += eyes(d, R, S, r["scenes"], plan["shade"])
    for x in r["audit"]: print("! " + x)
    cd = os.path.join(d, "check"); tmp = os.path.join(cd, "tmp"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    todo = [s for s in S if (s["id"] in only if only else not s.get("auto"))]; auto = [s for s in S if s.get("auto")] if not only else []
    if auto: todo.append(max(auto, key=lambda s: s["to"] - s["from"]))                # субтитры сверяем по одному, самому длинному плану
    M = {s["id"]: [(t, os.path.join(tmp, "%s_%d.png" % (s["id"], i))) for i, t in enumerate(moments(s))] for s in todo}
    ae.shots(R["comp"], [x for s in todo for x in M[s["id"]]])
    if not only:
        for f in os.listdir(cd):
            if f.endswith(".jpg"): os.remove(os.path.join(cd, f))
    mv, ar = {q["id"]: q.get("moved") or 0 for q in r["scenes"]}, {q["id"]: q.get("area") for q in r["scenes"]}
    for s in todo: print("смотри: " + rm.rel(sheet(s, [p for _, p in M[s["id"]]], os.path.join(cd, s["id"] + ".jpg"), None, mv.get(s["id"], 0), ar.get(s["id"]))))
    keep(cd, todo, M, only); overview(R["comp"], resolve.plans(R), cd); print("смотри: " + rm.rel(os.path.join(cd, "sheet.jpg")) + "  (весь ролик)"); shutil.rmtree(tmp, ignore_errors=True)
    B = rm.load(os.path.join(d, "built.json"), {"scenes": {}, "look": []}); now = {s["id"]: resolve.key(s) for s in S}
    L = {s["id"]: {"t": M[s["id"]][-1][0], "area": ar.get(s["id"])} for s in todo}      # что сверяли: final.py сравнит с этим готовый файл
    if only: B["scenes"] = dict({k: v for k, v in B["scenes"].items() if k in now}, **{k: now[k] for k in only}); B["last"] = dict({k: v for k, v in B.get("last", {}).items() if k in now}, **L)
    else: B = {"scenes": now, "look": [s["id"] for s in todo], "last": L}
    B["audit"] = r["audit"]; B["base"] = resolve.base(R); rm.save(os.path.join(d, "built.json"), B)
    f = os.path.join(d, "review.json"); V = rm.load(f, {}); rm.save(f, {k: v for k, v in V.items() if v.get("ok") or only and v.get("id") not in only})     # «не совпало» снимаем: собрано заново, смотри снова
    if os.environ.get("RM_REST"): ae.rest()
    print("\nДальше: открой каждую картинку, сравни нижний ряд с верхним и запиши вердикт. Что смотреть, подскажет:\n  python3 tools/next.py %s" % name)


if __name__ == "__main__": main(sys.argv[1:])
