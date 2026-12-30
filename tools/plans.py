#!/usr/bin/env python3
"""plans.py — как выглядит съёмка: по кадру на план, где лицо, чтобы текст на него не ложился.

  python3 tools/plans.py имя
Делает plans.jpg (планы с номерами и речью, открой и посмотри до того, как раскладывать эффекты) и записывает faces в reel.json.
Лицо находит сам Mac. На Windows faces останутся пустыми: смотри plans.jpg и двигай текст полем y.
new.py и words.py запускают это сами.
"""
import json, os, shutil, subprocess, sys, textwrap
import rm, ae, resolve

FACE = r"""
ObjC.import('Foundation'); ObjC.import('Vision');
function run(argv) {
  var out = [];
  for (var k = 0; k < argv.length; k++) {
    var q = $.VNDetectFaceRectanglesRequest.alloc.init, h = $.VNImageRequestHandler.alloc.initWithURLOptions($.NSURL.fileURLWithPath(argv[k]), $.NSDictionary.dictionary), e = $(), L = [];
    h.performRequestsError($.NSArray.arrayWithObject(q), e); var r = q.results;
    for (var i = 0; r && i < r.count; i++) { var b = r.objectAtIndex(i).boundingBox; L.push([b.origin.x, 1 - b.origin.y - b.size.height, b.size.width, b.size.height]); }
    out.push(L);
  }
  return JSON.stringify(out);
}
"""


def faces(paths):
    """самое крупное лицо на каждой картинке: [x, y, ширина, высота] в долях кадра или None"""
    if not rm.MAC or not paths: return [None] * len(paths)
    r = subprocess.run(["osascript", "-l", "JavaScript", "-e", FACE] + [os.path.abspath(p) for p in paths], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try: return [max(L, key=lambda b: b[2] * b[3]) if L else None for L in json.loads(r.stdout.decode())]
    except Exception: return [None] * len(paths)


def mock(b, w, h):
    """доли кадра → координаты макета 1080×1920"""
    k = min(w / 1080, h / 1920); ox, oy = (w - 1080 * k) / 2, (h - 1920 * k) / 2; x, y = (b[0] * w - ox) / k, (b[1] * h - oy) / k
    return [round(x), round(y), round(b[2] * w / k), round(b[3] * h / k)]


def show(comp, on):
    """спрятать или вернуть слои, которые ставила система: здесь нужна чистая съёмка"""
    return ae.js(ae.FIND + "(function(){ var c = __comp(%s), i, l, n = 0; for (i = 1; i <= c.numLayers; i++) { l = c.layer(i); if (/^RM\\|/.test(l.comment) && /%s$/.test(l.name)) { l.enabled = %s; l.name = %s; n++; } } return n; })();" % (ae.jstr(comp), " ·спрятан" if on else "", "true" if on else "false", "l.name.replace(/ ·спрятан$/, '')" if on else "l.name + ' ·спрятан'"))


def glance(comp, ts, folder):
    """чистая съёмка в эти секунды, без слоёв системы: (лицо в макете или None, [картинки])"""
    w, h = ae.js(ae.FIND + "(function(){ var c = __comp(%s); return [c.width, c.height]; })();" % ae.jstr(comp)); P = [(t, os.path.join(folder, "clean_%d.png" % i)) for i, t in enumerate(ts)]; hid = show(comp, False)
    try: ae.shots(comp, P, max(1, round(min(w, h) / 540)))
    finally:
        if hid: show(comp, True)
    F = [b for b in faces([p for _, p in P]) if b]; x, y = (min(b[0] for b in F), min(b[1] for b in F)) if F else (0, 0)
    return mock([x, y, max(b[0] + b[2] for b in F) - x, max(b[1] + b[3] for b in F) - y], w, h) if F else None, [p for _, p in P]


def look(d):
    from PIL import Image
    f = os.path.join(d, "reel.json"); R = rm.load(f); W = rm.load(os.path.join(d, "words.json"), []); P = resolve.plans(R); fd = os.path.join(d, "frames"); shutil.rmtree(fd, ignore_errors=True)
    size = ae.js(ae.FIND + "(function(){ var c = __comp(%s); return [c.width, c.height]; })();" % ae.jstr(R["comp"])); res = max(1, round(min(size) / 540)); T = [(n, a + (b - a) * q, os.path.join(fd, "p%02d_%d.png" % (n + 1, i))) for n, (a, b) in enumerate(P) for i, q in enumerate((0.2, 0.5, 0.8))]
    hid = show(R["comp"], False)
    try: ae.shots(R["comp"], [(t, p) for _, t, p in T], res)
    finally:
        if hid: show(R["comp"], True)
    F = faces([p for _, _, p in T]); out = []
    for n in range(len(P)):
        L = [F[i] for i, x in enumerate(T) if x[0] == n and F[i]]
        if not L: out.append(None); continue
        x0, y0, x1, y1 = min(b[0] for b in L), min(b[1] for b in L), max(b[0] + b[2] for b in L), max(b[1] + b[3] for b in L); out.append(mock([x0, y0, x1 - x0, y1 - y0], *size))
    R["faces"] = out; rm.save(f, R); ims, w = [], 250
    for n, (a, b) in enumerate(P):
        m = Image.open(T[n * 3 + 1][2]).convert("RGB"); m = m.resize((w, int(w * m.height / m.width)), Image.LANCZOS); say = " ".join(x[2] for x in W if a <= resolve.at(x) < b); o = Image.new("RGB", (w, m.height + 46), (24, 24, 24)); o.paste(rm.label(m, "план %d · %.1f–%.1f" % (n + 1, a, b)), (0, 0))
        for i, x in enumerate(textwrap.wrap(say, 32)[:2]): _t(o, x, 4, m.height + 4 + i * 20)
        ims.append(o)
    k = 7; o = Image.new("RGB", (min(k, len(ims)) * (w + 6), -(-len(ims) // k) * (ims[0].height + 6)), (60, 0, 60))
    for i, m in enumerate(ims): o.paste(m, (i % k * (w + 6), i // k * (m.height + 6)))
    o.save(os.path.join(d, "plans.jpg"), quality=86)
    for _, _, p in T:                                                                # чистые кадры пригодятся проверке: светло ли под словами
        m = Image.open(p).convert("RGB"); m.resize((270, int(270 * m.height / m.width)), Image.LANCZOS).save(p[:-4] + ".jpg", quality=80); os.remove(p)
    return out


def _t(im, text, x, y):
    from PIL import ImageDraw
    ImageDraw.Draw(im).text((x, y), text, font=rm.font(14), fill=(235, 235, 235))


def light(d, reel, t, box):
    """насколько светло на съёмке под рамкой box=[x, y, r, b] (макет 1080×1920) в секунду t: 0–255"""
    P = resolve.plans(reel); n = next((i for i, (a, b) in enumerate(P) if a <= t < b), None)
    if n is None: return None
    a, b = P[n]; f = os.path.join(d, "frames", "p%02d_%d.jpg" % (n + 1, min(2, max(0, int((t - a) / (b - a) * 3)))))
    return lum(f, box) if os.path.exists(f) else None


def lum(f, box):
    """светлота картинки f под рамкой [x, y, r, b]: 0–255"""
    from PIL import Image
    m = Image.open(f).convert("L"); k = min(m.width / 1080, m.height / 1920); ox, oy = (m.width - 1080 * k) / 2, (m.height - 1920 * k) / 2
    q = [int(ox + box[0] * k), int(oy + box[1] * k), int(ox + box[2] * k), int(oy + box[3] * k)]; q = [max(0, q[0]), max(0, q[1]), min(m.width, max(q[2], q[0] + 1)), min(m.height, max(q[3], q[1] + 1))]
    if q[2] <= q[0] or q[3] <= q[1]: return None
    v = sorted(m.crop(q).getdata()); return v[int(len(v) * 0.75)]


def shade(d, reel):
    """светлая съёмка съедает белые буквы → мягкая тень под текстом, по планам: [{from, to, y, a}]. На тёмной её нет.
    В reel.json: "shade": false — не класть, "shade": 0.4 — положить везде с этой силой"""
    v = reel.get("shade", True); F = reel.get("faces") or []; L, out = [], []
    if v is False: return []
    for n, (a, b) in enumerate(resolve.plans(reel)):
        f = F[n] if n < len(F) else None; y = f[1] + f[3] if f else 860
        m = sorted(x for x in (light(d, reel, a + (b - a) * q, [190, y + 50, 890, y + 430]) for q in (0.2, 0.5, 0.8)) if x is not None); L.append((a, b, y, m[len(m) // 2] if m else 0))
    hot = sorted(m for _, _, _, m in L if m > 110)
    if v is True and not hot: return []
    k = float(v) if v is not True else min(0.6, 1 - 88.0 / hot[len(hot) // 2])
    for a, b, y, m in L:
        if v is True and m <= 110: continue
        if out and abs(out[-1]["y"] - y) < 90: y = out[-1]["y"]                       # крупность та же — тень не дёргается на склейке
        if out and out[-1]["to"] == a and out[-1]["y"] == y: out[-1]["to"] = b
        else: out.append({"from": a, "to": b, "y": y, "a": round(k, 3)})
    return out


def main(a):
    if not a or a[0].startswith("-"): print(__doc__); return
    d = rm.reel_dir(a[0]); F = look(d); print("планов %d, лицо видно на %d. Открой и посмотри: %s" % (len(F), len([x for x in F if x]), rm.rel(os.path.join(d, "plans.jpg"))))


if __name__ == "__main__": main(sys.argv[1:])
