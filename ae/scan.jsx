// scan.jsx — что лежит на таймлайне человека: слои, эффекты, шрифты, чем сделаны анимации. Только читает.
var SC = {};
SC.comp = function (n) { var i, it, a = app.project.activeItem; if (n === null) { if (a instanceof CompItem) return a; throw new Error("в нём не открыта ни одна композиция. Открой двойным щелчком ту, где лежит ролик. Проекта ещё нет, есть только видео — python3 tools/new.py имя --style calm --video файл.mp4"); }
    for (i = 1; i <= app.project.numItems; i++) { it = app.project.item(i); if (it instanceof CompItem && (it.name === n || String(it.id) === String(n))) return it; } throw new Error("нет композиции «" + n + "»"); };
SC.r = function (v) { return Math.round(v * 1000) / 1000; };
SC.keys = function (l) { var n = 0, i, t = l.property("ADBE Transform Group"), p; for (i = 1; i <= t.numProperties; i++) { p = t.property(i); try { n += p.numKeys || 0; } catch (e) {} } return n; };
SC.anims = function (l) {                                                             // чем сделана анимация текста: по имени аниматора и по выражению
    var A = l.property("ADBE Text Properties").property("ADBE Text Animators"), i, o = [], s, x; for (i = 1; i <= A.numProperties; i++) { x = ""; try { s = A.property(i).property("ADBE Text Selectors").property(1); x = s.property("ADBE Text Percent Offset").expression || ""; } catch (e) {} o.push(A.property(i).name + (/^\/\/\s*(\w+)/.test(x) ? " [" + RegExp.$1 + "]" : "")); } return o;
};
SC.layer = function (l) {
    var o = { n: l.index, name: l.name, on: l.enabled, "in": SC.r(l.inPoint), out: SC.r(l.outPoint), keys: SC.keys(l), fx: [] }, E = l.property("ADBE Effect Parade"), i, d, s = null;
    if (E) for (i = 1; i <= E.numProperties; i++) o.fx.push(E.property(i).name + (E.property(i).enabled ? "" : " (выкл)"));
    if (/^RM\|/.test(l.comment)) o.rm = l.comment.substr(3);
    if (l instanceof TextLayer) { d = l.property("ADBE Text Properties").property("ADBE Text Document").value; o.type = "текст"; o.text = d.text; o.font = d.font; o.size = d.fontSize; o.anim = SC.anims(l); return o; }
    if (l instanceof ShapeLayer) { o.type = "фигура"; return o; } if (l instanceof CameraLayer) { o.type = "камера"; return o; } if (l instanceof LightLayer) { o.type = "свет"; return o; }
    o.type = l.nullLayer ? "нуль" : (l.adjustmentLayer ? "корректирующий" : (l.source instanceof CompItem ? "композиция" : (l.source && l.source.file ? "файл" : "заливка")));
    if (l.source) { o.source = l.source.name; if (l.source.file) o.file = l.source.file.fsName; o.audio = !!(l.hasAudio && l.audioEnabled); o.video = !!l.hasVideo; }
    return o;
};
// Куски съёмки и звука в секундах композиции: [файл, начало, конец, с какой секунды файла, скорость, есть звук, есть картинка]
SC.segs = function (c, t0, k, a, b, out, deep) {
    var i, l, x, y, s, st, solo = false; for (i = 1; i <= c.numLayers; i++) if (c.layer(i).solo) solo = true;
    for (i = 1; i <= c.numLayers; i++) {
        l = c.layer(i); if (!l.source || (solo && !l.solo) || (!l.enabled && !(l.hasAudio && l.audioEnabled)) || l.adjustmentLayer || l.guideLayer || /^RM\|/.test(l.comment)) continue;
        st = l.stretch / 100; if (st <= 0) continue; x = Math.max(a, t0 + l.inPoint * k); y = Math.min(b, t0 + l.outPoint * k); if (y - x < 0.02) continue; s = t0 + l.startTime * k;
        if (l.source instanceof CompItem) { if (deep < 4) SC.segs(l.source, s, k * st, x, y, out, deep + 1); continue; }
        if (!l.source.file || !l.source.duration) continue;
        out.push({ file: l.source.file.fsName, a: SC.r(x), b: SC.r(y), src: SC.r((x - s) / (k * st)), rate: SC.r(1 / (k * st)), audio: !!(l.hasAudio && l.audioEnabled), video: !!(l.hasVideo && l.enabled), name: l.name, remap: !!l.timeRemapEnabled, fps: l.source.frameRate });
    }
    return out;
};
SC.scan = function (n) {
    var c = SC.comp(n), i, o = { comp: c.name, id: c.id, w: c.width, h: c.height, fps: SC.r(c.frameRate), dur: SC.r(c.duration), work: [SC.r(c.workAreaStart), SC.r(c.workAreaStart + c.workAreaDuration)], project: app.project.file ? app.project.file.fsName : null, layers: [], marks: [], segs: SC.segs(c, 0, 1, 0, c.duration, [], 0) }, m = c.markerProperty;
    for (i = 1; i <= c.numLayers; i++) o.layers.push(SC.layer(c.layer(i)));
    for (i = 1; m && i <= m.numKeys; i++) o.marks.push([SC.r(m.keyTime(i)), m.keyValue(i).comment]);
    return o;
};
