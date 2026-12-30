// core.jsx — основа библиотеки (RM.*): шрифты, текст, замеры, группы, плашки и кнопки UmarbekScript.
// Все размеры и координаты пишутся как в кадре 1080×1920. В 4K или другом размере группа масштабируется сама.
// ExtendScript (старый JavaScript): без const/let/стрелок. Текстовая анимация — ТОЛЬКО кнопками, ключей на тексте здесь нет.
var RM = { VERSION: "2.0", comp: null, K: 1, OX: 0, OY: 0, ROOT: "", PLANDIR: "", F: {}, SCRIPT: null, LOG: [], TAG: "", ORDER: 0 };

RM.COLORS = {
    cream: "#FAEBD7", white: "#FCFCFC", dark: "#2E403D", ink: "#1C1C1E", paper: "#F2F2F7", grey: "#8E8E93",
    green: "#2A684C", greenDeep: "#0B3600", orange: "#FF6900", orangeDeep: "#802400", red: "#E5484D", blue: "#0A84FF", wine: "#3D0813", wineBg: "#3E0015"
};
RM.err = function (m) { throw new Error("RM: " + m); };
RM.hex = function (h) {
    if (h instanceof Array) return h;
    h = String(RM.COLORS[h] || h).replace("#", "");
    if (!/^[0-9a-fA-F]{6}$/.test(h)) RM.err("цвет должен быть вида #RRGGBB, а пришло: " + h);
    return [parseInt(h.substr(0, 2), 16) / 255, parseInt(h.substr(2, 2), 16) / 255, parseInt(h.substr(4, 2), 16) / 255];
};
RM.T = function (l) { return l.property("ADBE Transform Group"); };
RM.P = function (l, n) { return RM.T(l).property({ pos: "ADBE Position", scale: "ADBE Scale", rot: "ADBE Rotate Z", op: "ADBE Opacity", anchor: "ADBE Anchor Point" }[n]); };

// ───────── композиция ─────────
RM.find = function (name) {
    for (var i = 1; i <= app.project.numItems; i++) { var it = app.project.item(i); if (it instanceof CompItem && (it.name === name || String(it.id) === String(name))) return it; }
    return null;
};
RM.init = function (comp, cfg) {
    var c = comp instanceof CompItem ? comp : RM.find(comp);
    if (!c) RM.err("нет композиции «" + comp + "»");
    RM.comp = c; RM.LOG = []; RM.TAG = "";
    RM.K = Math.min(c.width / 1080, c.height / 1920);
    RM.OX = (c.width - 1080 * RM.K) / 2; RM.OY = (c.height - 1920 * RM.K) / 2;
    RM.ROOT = File($.fileName).parent.parent.fsName;
    if (cfg && cfg.root) RM.ROOT = cfg.root; RM.PLANDIR = (cfg && cfg.dir) || RM.ROOT;
    RM.fonts(cfg && cfg.fonts);
    return c;
};
RM.pt = function (x, y) { return [RM.OX + x * RM.K, RM.OY + y * RM.K]; };           // точка макета 1080×1920 → точка композиции
RM.log = function (s) { RM.LOG.push(s); };
RM.mark = function (l, name) { l.name = "UR · " + (RM.TAG ? RM.TAG + " · " : "") + name; l.comment = "RM|" + RM.TAG; return l; };
RM.clear = function (tag) {                                                          // убрать только то, что ставила библиотека в этой сцене
    var c = RM.comp, i, n = 0, l;
    for (i = c.numLayers; i >= 1; i--) { l = c.layer(i); if (l.comment === "RM|" + tag) { l.locked = false; l.remove(); n++; } }
    if (n) RM.sweep(); return n;
};
RM.snap = function (t) { var f = RM.comp.frameDuration; return Math.round(t / f) * f; };   // ровно на кадр, иначе текст задержится на кадр после склейки
RM.trim = function (l, a, b) {                                                        // сначала начало, потом конец: AE сдвигает конец вслед за началом
    var c = RM.comp; l.startTime = 0; l.inPoint = RM.snap(a); l.outPoint = Math.min(RM.snap(b), c.duration); return l;
};
// Слой начинается раньше склейки, а виден только с неё (анимация уже в движении, как в эталоне)
RM.gate = function (l, t) { t = RM.snap(t); if (l.inPoint < t - 0.001) RM.P(l, "op").expression = "time < " + (t - RM.comp.frameDuration / 2).toFixed(4) + " ? 0 : value;"; return l; };

// ───────── шрифты ─────────
// Роли, а не имена: main — SF Pro Display, script — рукописный с русскими буквами. Нет шрифта — берётся замена из списка.
RM.WEIGHTS = ["Light", "Regular", "Medium", "Semibold", "Bold"];
RM.FAMILY = [
    { id: "SF Pro Display", ps: function (w, i) { return "SFProDisplay-" + (w === "Regular" && i ? "RegularItalic" : w + (i ? "Italic" : "")); }, k: 1 },
    { id: "SF Pro Text", ps: function (w, i) { return "SFProText-" + (w === "Regular" && i ? "RegularItalic" : w + (i ? "Italic" : "")); }, k: 0.97 },
    { id: "Inter Display", ps: function (w, i) { var n = { Semibold: "SemiBold" }[w] || w; return "InterDisplay-" + (n === "Regular" && i ? "Italic" : n + (i ? "Italic" : "")); }, k: 0.985 },
    { id: "Inter", ps: function (w, i) { var n = { Semibold: "SemiBold" }[w] || w; return "Inter-" + (n === "Regular" && i ? "Italic" : n + (i ? "Italic" : "")); }, k: 0.95 },
    { id: "Helvetica Neue", ps: function (w, i) { var n = { Regular: "", Semibold: "-Bold", Bold: "-Bold", Light: "-Light", Medium: "-Medium" }[w]; return "HelveticaNeue" + (i ? (n ? n + "Italic" : "-Italic") : n); }, k: 1 },
    { id: "Arial", ps: function (w, i) { var b = w === "Bold" || w === "Semibold"; return "Arial" + (b && i ? "-BoldItalicMT" : (b ? "-BoldMT" : (i ? "-ItalicMT" : "MT"))); }, k: 0.97 }
];
RM.SCRIPTS = [{ ps: "GoodVibesPro", k: 1 }, { ps: "GoodVibesCyr", k: 1 }, { ps: "GreatVibesCyrillic-Regular", k: 1 }, { ps: "GreatVibes-Regular", k: 1 }];   // ширина у всех одинаковая
RM.fontInfo = function (ps, need) {                                                   // есть ли такой шрифт в этом After Effects (need — какие буквы он обязан уметь)
    try {
        if (app.fonts && app.fonts.getFontsByPostScriptName) {
            var a = app.fonts.getFontsByPostScriptName(ps), i;
            for (i = 0; i < a.length; i++) if (!a[i].isSubstitute && (!need || RM.hasGlyphs(a[i], need))) return a[i];
            return null;
        }
    } catch (e) {}
    return undefined;                                                                 // старый AE: не умеет отвечать, проверит tools/doctor.py
};
RM.CYR = "\u0416\u044B\u0449";                                                        // Жыщ: рукописный без русских букв нам не подходит
RM.hasGlyphs = function (f, s) { try { if (f && f.hasGlyphsFor) return f.hasGlyphsFor(s); } catch (e) {} return true; };
RM.fonts = function (cfg) {
    var i, f; RM.F = { main: null, script: null };
    if (cfg && cfg.main) for (i = 0; i < RM.FAMILY.length; i++) if (RM.FAMILY[i].id === cfg.main) RM.F.main = RM.FAMILY[i];
    if (cfg && cfg.script) for (i = 0; i < RM.SCRIPTS.length; i++) if (RM.SCRIPTS[i].ps === cfg.script) { RM.F.script = RM.SCRIPTS[i]; RM.F.script.obj = RM.fontInfo(RM.SCRIPTS[i].ps, RM.CYR) || null; }
    for (i = 0; !RM.F.main && i < RM.FAMILY.length; i++) { f = RM.fontInfo(RM.FAMILY[i].ps("Semibold", false)); if (f || (f === undefined && i === 0)) RM.F.main = RM.FAMILY[i]; }
    for (i = 0; !RM.F.script && (!cfg || cfg.script !== "none") && i < RM.SCRIPTS.length; i++) { f = RM.fontInfo(RM.SCRIPTS[i].ps, RM.CYR); if (f || (f === undefined && i === 0)) { RM.F.script = RM.SCRIPTS[i]; RM.F.script.obj = f || null; } }
    if (!RM.F.main) RM.err("нет ни одного подходящего шрифта: поставь SF Pro или Inter (python3 tools/doctor.py подскажет)");
    return RM.F;
};
// "Semibold", "BoldItalic", "script" → { ps, k }. k — поправка размера, чтобы замена занимала ту же ширину
RM.font = function (role) {
    if (role === "script") return RM.F.script ? { ps: RM.F.script.ps, k: RM.F.script.k, obj: RM.F.script.obj } : { ps: RM.F.main.ps("Medium", true), k: 0.62 * RM.F.main.k };
    var it = /Italic$/.test(role), w = role.replace("Italic", "") || "Regular";
    return { ps: RM.F.main.ps(w, it), k: RM.F.main.k };
};

// Нуль. Источник у каждого свой: подменить его общим и удалить старый нельзя, после первого же рендера AE теряет такой нуль, и слова пропадают из кадра.
// Лишние источники убирает RM.sweep, когда их слои уже удалены
RM.addNull = function () { var n = RM.comp.layers.addNull(); n.source.name = "UR · null"; return n; };
RM.sweep = function () { var i, it; for (i = app.project.numItems; i >= 1; i--) { it = app.project.item(i); if (it.name === "UR · null" && it instanceof FootageItem && !it.usedIn.length) it.remove(); } };

// ───────── группа: пустой слой, который держит всю связку и чуть дышит ─────────
RM.group = function (name, x, y, a, b, o) {
    o = o || {}; var n = RM.addNull(), k = 100 * RM.K * (o.scale || 1), p = RM.pt(x, y);
    RM.mark(n, name || "group"); RM.trim(n, a, b); RM.P(n, "anchor").setValue([0, 0]); RM.P(n, "pos").setValue(p); RM.P(n, "scale").setValue([k, k]); n.label = 9;
    if (o.breathe) RM.P(n, "scale").expression = "s = linear(time, inPoint, outPoint, " + (o.breathe[0] / 100) + ", " + (o.breathe[1] / 100) + "); value * s;";
    if (o["float"] !== false) RM.P(n, "pos").expression = "value + [Math.sin(time * 1.6) * " + (3 * RM.K).toFixed(2) + ", Math.cos(time * 1.25) * " + (3 * RM.K).toFixed(2) + "];";
    return n;
};

// ───────── текст ─────────
// o: font, size, track, color, align (left|center|right), x, y (базовая линия от группы), group, from, to, shadow, opacity, maxW, lead, name
RM.text = function (s, o) {
    s = String(s).replace(/(\d) (?=\d{3}(\D|$))/g, "$1\u00A0");                                    // 20 000: пробел внутри числа узкий
    var c = RM.comp, l = c.layers.addText(String(s)), D = l.property("ADBE Text Properties").property("ADBE Text Document"), d = D.value, f = RM.font(o.font || "Semibold");
    try { d.resetCharStyle(); d.resetParagraphStyle(); } catch (e) {}
    d.text = String(s).replace(/\n/g, "\r"); d.font = f.ps; if (f.obj) { try { d.fontObject = f.obj; } catch (e1) {} } d.fontSize = o.size * f.k; d.applyFill = true; d.fillColor = RM.hex(o.color || "cream"); d.applyStroke = false; d.tracking = o.track || 0;
    try { d.autoLeading = !o.lead; if (o.lead) d.leading = o.lead * f.k; } catch (e2) {}
    d.justification = o.align === "left" ? ParagraphJustification.LEFT_JUSTIFY : (o.align === "right" ? ParagraphJustification.RIGHT_JUSTIFY : ParagraphJustification.CENTER_JUSTIFY);
    D.setValue(d); RM.spaces(l);
    RM.mark(l, o.name || String(s).replace(/[\r\n]+/g, " ").substr(0, 24));
    if (o.maxW) RM.fit(l, o.maxW);
    if (o.group) l.setParentWithJump(o.group);
    RM.P(l, "anchor").setValue([0, 0]); RM.P(l, "pos").setValue([o.x || 0, o.y || 0]); RM.P(l, "scale").setValue([100, 100]);
    if (!o.group) { RM.P(l, "scale").setValue([100 * RM.K, 100 * RM.K]); RM.P(l, "pos").setValue(RM.pt(o.x || 0, o.y || 0)); }
    if (o.opacity !== undefined) RM.P(l, "op").setValue(o.opacity);
    if (o.from !== undefined) RM.trim(l, o.from, o.to);
    if (o.shadow !== false) RM.shadow(l, RM.vivid(o.color || "cream") ? "accent" : o.shadow || "soft");
    l.label = 1; return l;
};
// Секрет плотной типографики: буквы сжаты (−40), а пробел шире (+45), иначе слова слипаются. Работает с AE 24.3, в старых просто пропускается
RM.spaces = function (l, wide) {
    var D = l.property("ADBE Text Properties").property("ADBE Text Document"), d = D.value, s = d.text, k, t = d.tracking;
    if ((!(t < -5) && wide === undefined) || s.indexOf(" ") < 1 || !d.characterRange) return l;
    try { for (k = 1; k < s.length; k++) if (s.charAt(k) === " ") { if (wide === undefined) d.characterRange(k - 1, k).tracking = 0; d.characterRange(k, k + 1).tracking = wide === undefined ? 45 : wide; } D.setValue(d); } catch (e) {}
    return l;
};
// Кусок строки другим начертанием: RM.span(слой, 1, 6, "Semibold"). В старых AE просто останется как было
RM.span = function (l, a, b, role) {
    var D = l.property("ADBE Text Properties").property("ADBE Text Document"), d = D.value;
    try { if (d.characterRange) { d.characterRange(a, b).font = RM.font(role).ps; D.setValue(d); } } catch (e) {} return l;
};
RM.tail = function (d) { try { if (d.characterRange && d.text.length) return d.characterRange(d.text.length - 1, d.text.length).tracking; } catch (e) {} return d.tracking || 0; };
RM.doc = function (l) { return l.property("ADBE Text Properties").property("ADBE Text Document").value; };
// Видимая рамка текста в его координатах. AE не досчитывает правый край при отрицательном трекинге — возвращаем его на место
RM.box = function (l, at) {
    var t = at === undefined ? l.inPoint : at, r = l.sourceRectAtTime(t, false), d = RM.doc(l), q = RM.tail(d), add = q < 0 ? -q * d.fontSize / 1000 : 0, x = r.left;
    return { x: x, y: r.top, w: r.width + add, h: r.height, r: x + r.width + add, b: r.top + r.height };
};
RM.fit = function (l, maxW) {
    var b = RM.box(l), D = l.property("ADBE Text Properties").property("ADBE Text Document"), d;
    if (b.w > maxW) { d = D.value; d.fontSize = d.fontSize * maxW / b.w; D.setValue(d); }
    return l;
};
RM.size = function (l) { return RM.doc(l).fontSize; };
RM.setSize = function (l, v) { var D = l.property("ADBE Text Properties").property("ADBE Text Document"), d = D.value; d.fontSize = v; D.setValue(d); return l; };
// Верх строчных букв слова в координатах группы: на него садится мелкая строка. ЗАГЛАВНЫЕ — берём верх рамки
RM.pos = function (l) { return RM.P(l, "pos").valueAtTime(Math.max(l.inPoint, l.outPoint - 0.02), true); };       // где слово встанет в итоге: без отскока и доезда
RM.xTop = function (l) {
    var s = RM.doc(l).text, y = RM.pos(l)[1] - RM.P(l, "anchor").value[1], up = s === s.toUpperCase() && s !== s.toLowerCase();
    return up ? y + RM.box(l).y : y - 0.53 * RM.size(l);
};
// Поставить видимый левый край / центр / правый край рамки в точку x (от группы). Возвращает рамку в координатах группы
RM.place = function (l, how, x, y) {
    var b = RM.box(l), p = RM.P(l, "pos"), nx = how === "left" ? x - b.x : (how === "right" ? x - b.r : x - (b.x + b.w / 2)), ny = y === undefined ? p.value[1] : y;
    p.setValue([nx, ny]); return { x: nx + b.x, r: nx + b.r, w: b.w, top: ny + b.y, bottom: ny + b.b, cx: nx + b.x + b.w / 2, cy: ny + b.y + b.h / 2, h: b.h, base: ny };
};
// Точка вращения и масштаба — в центр рамки, картинка не сдвигается (нужно для bounce)
RM.center = function (l) {
    var b, p = RM.P(l, "pos"), a = RM.P(l, "anchor"), v = p.value, o = a.value, n;
    if (l instanceof TextLayer) b = RM.box(l); else { b = l.sourceRectAtTime(l.inPoint, false); b = { x: b.left, y: b.top, w: b.width, h: b.height }; }
    n = [b.x + b.w / 2, b.y + b.h / 2]; a.setValue(n); p.setValue([v[0] + n[0] - o[0], v[1] + n[1] - o[1]]); return l;
};
RM.compBox = function (l, at) {                                                       // рамка слоя в пикселях композиции (группа без поворота)
    var b = RM.box(l, at), p = RM.pos(l), a = RM.P(l, "anchor").value, k = 1, gx = 0, gy = 0;
    if (l.parent) { k = RM.P(l.parent, "scale").valueAtTime(l.inPoint, true)[0] / 100; gx = RM.P(l.parent, "pos").valueAtTime(l.inPoint, true)[0]; gy = RM.P(l.parent, "pos").valueAtTime(l.inPoint, true)[1]; } else { k = 1; b.x *= RM.K; b.y *= RM.K; b.w *= RM.K; b.h *= RM.K; }
    return { x: gx + (p[0] + b.x - a[0]) * k, y: gy + (p[1] + b.y - a[1]) * k, w: b.w * k, h: b.h * k };
};

// ───────── вид: тень и градиент ─────────
// На тексте эффекты считаются в пикселях композиции, поэтому домножаем на K сами
RM.SHADOWS = { accent: [200, 135, 12, 50], soft: [38, 135, 8, 140], tight: [38, 135, 4, 70], dyn: [28, 135, 0, 46], small: [42, 135, 0, 26], strong: [60, 135, 0, 30] };   // прозрачность 0–255: тени еле видны
RM.vivid = function (c) { c = RM.hex(c); var a = Math.max(c[0], c[1], c[2]), b = Math.min(c[0], c[1], c[2]); return a > 0.35 && (a - b) / a > 0.45; };       // цветное слово: ему нужна плотная тень, иначе на съёмке тонет
RM.firm = function (l) { var e = l.property("ADBE Effect Parade").property("ADBE Drop Shadow"), s = RM.SHADOWS.accent, N = [2, 3, 4, 5], i; if (e) for (i = 0; i < 4; i++) e.property("ADBE Drop Shadow-000" + N[i]).setValue(s[i] * (i > 1 ? RM.K : 1)); return l; };
RM.shadow = function (l, kind) {
    var s = RM.SHADOWS[kind] || RM.SHADOWS.soft, k = l instanceof TextLayer || l instanceof ShapeLayer ? RM.K : 1, e = l.property("ADBE Effect Parade").addProperty("ADBE Drop Shadow");
    e.property("ADBE Drop Shadow-0001").setValue([0, 0, 0]); e.property("ADBE Drop Shadow-0002").setValue(s[0]); e.property("ADBE Drop Shadow-0003").setValue(s[1]);
    e.property("ADBE Drop Shadow-0004").setValue(s[2] * k); e.property("ADBE Drop Shadow-0005").setValue(s[3] * k); return l;
};
// Градиент по рамке текста: from/to — доли рамки [0..1, 0..1]
RM.gradient = function (l, c1, c2, from, to) {
    var b = RM.compBox(l), E = l.property("ADBE Effect Parade"), e = E.addProperty("ADBE Ramp"), i = e.propertyIndex;
    from = from || [0, 0]; to = to || [0, 1];
    e.property("ADBE Ramp-0001").setValue([b.x + b.w * from[0], b.y + b.h * from[1]]); e.property("ADBE Ramp-0002").setValue(RM.hex(c1));
    e.property("ADBE Ramp-0003").setValue([b.x + b.w * to[0], b.y + b.h * to[1]]); e.property("ADBE Ramp-0004").setValue(RM.hex(c2));
    if (i > 1) E.property(i).moveTo(1);
    if (RM.vivid(c1)) RM.firm(l);
    return l;
};

// ───────── фигуры ─────────
// o: w, h, r (скругление), color, opacity, stroke, strokeW, x, y, group, from, to, name, shadow
RM.rect = function (o) {
    var l = RM.comp.layers.addShape(), root = l.property("ADBE Root Vectors Group"), g = root.addProperty("ADBE Vector Group"), v = g.property("ADBE Vectors Group"), s = v.addProperty("ADBE Vector Shape - Rect"), f;
    s.property("ADBE Vector Rect Size").setValue([o.w, o.h]); s.property("ADBE Vector Rect Roundness").setValue(o.r || 0);
    if (o.stroke) { f = v.addProperty("ADBE Vector Graphic - Stroke"); f.property("ADBE Vector Stroke Color").setValue(RM.hex(o.stroke)); f.property("ADBE Vector Stroke Width").setValue(o.strokeW || 3); }
    if (o.color) { f = v.addProperty("ADBE Vector Graphic - Fill"); f.property("ADBE Vector Fill Color").setValue(RM.hex(o.color)); f.property("ADBE Vector Fill Opacity").setValue(o.opacity === undefined ? 100 : o.opacity); }
    RM.mark(l, o.name || "plate"); if (o.group) l.setParentWithJump(o.group);
    RM.P(l, "anchor").setValue([0, 0]); RM.P(l, "scale").setValue(o.group ? [100, 100] : [100 * RM.K, 100 * RM.K]); RM.P(l, "pos").setValue(o.group ? [o.x || 0, o.y || 0] : RM.pt(o.x || 0, o.y || 0));
    if (o.from !== undefined) RM.trim(l, o.from, o.to);
    if (o.shadow) RM.shadow(l, o.shadow);
    l.label = 11; return l;
};
RM.addRect = function (l, w, h, r, color, x, y) {                                      // ещё один прямоугольник в тот же слой (ручки рамки)
    var g = l.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group"), v = g.property("ADBE Vectors Group"), s = v.addProperty("ADBE Vector Shape - Rect"), f;
    s.property("ADBE Vector Rect Size").setValue([w, h]); s.property("ADBE Vector Rect Roundness").setValue(r); s.property("ADBE Vector Rect Position").setValue([x, y]);
    f = v.addProperty("ADBE Vector Graphic - Fill"); f.property("ADBE Vector Fill Color").setValue(RM.hex(color)); return l;
};
// Линия по точкам: тонкая связка между словами, росчерк под словом, галочка. o: pts, tin, tout, color, w, dash, group, x, y, from, to, draw: [с, по] — рисуется сама
RM.curve = function (o) {
    var l = RM.comp.layers.addShape(), g = l.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group"), v = g.property("ADBE Vectors Group"), sh = new Shape(), i, z = [], p, t, e, d;
    for (i = 0; i < o.pts.length; i++) z.push([0, 0]);
    sh.vertices = o.pts; sh.inTangents = o.tin || z; sh.outTangents = o.tout || z; sh.closed = !!o.closed;
    v.addProperty("ADBE Vector Shape - Group").property("ADBE Vector Shape").setValue(sh);
    if (o.fill) { p = v.addProperty("ADBE Vector Graphic - Fill"); p.property("ADBE Vector Fill Color").setValue(RM.hex(o.fill)); }
    if (o.color) {
        p = v.addProperty("ADBE Vector Graphic - Stroke"); p.property("ADBE Vector Stroke Color").setValue(RM.hex(o.color)); p.property("ADBE Vector Stroke Width").setValue(o.w || 3); p.property("ADBE Vector Stroke Line Cap").setValue(2); p.property("ADBE Vector Stroke Line Join").setValue(2);
        if (o.dash) { d = p.property("ADBE Vector Stroke Dashes"); d.addProperty("ADBE Vector Stroke Dash 1").setValue(o.dash[0]); d.addProperty("ADBE Vector Stroke Gap 1").setValue(o.dash[1]); }
    }
    RM.mark(l, o.name || "линия"); if (o.group) l.setParentWithJump(o.group);
    RM.P(l, "anchor").setValue([0, 0]); RM.P(l, "scale").setValue(o.group ? [100, 100] : [100 * RM.K, 100 * RM.K]); RM.P(l, "pos").setValue(o.group ? [o.x || 0, o.y || 0] : RM.pt(o.x || 0, o.y || 0)); if (o.opacity !== undefined) RM.P(l, "op").setValue(o.opacity);
    RM.trim(l, o.from, o.to);
    if (o.draw) { t = v.addProperty("ADBE Vector Filter - Trim").property("ADBE Vector Trim End"); t.setValueAtTime(o.draw[0], 0); t.setValueAtTime(o.draw[1], 100); e = new KeyframeEase(0, 60); t.setTemporalEaseAtKey(1, [e], [e]); t.setTemporalEaseAtKey(2, [e], [e]); }
    if (o.shadow) RM.shadow(l, o.shadow); l.label = 11; return l;
};
// Покрасить кусок строки (скобки, одно слово). Старые AE пропускают
RM.tint = function (l, a, b, color) { var D = l.property("ADBE Text Properties").property("ADBE Text Document"), d = D.value; try { if (d.characterRange) { d.characterRange(a, b).fillColor = RM.hex(color); D.setValue(d); } } catch (e) {} return l; };
// Разбить фразу на строки по ширине: возвращает текст с переносами
RM.wrap = function (s, o, maxW) {
    if (String(s).indexOf("\n") >= 0) return String(s); var w = String(s).split(" "), l = RM.text("x", { font: o.font, size: o.size, track: o.track, shadow: false }), D = l.property("ADBE Text Properties").property("ADBE Text Document"), out = [], cur = "", i, d, t;
    for (i = 0; i < w.length; i++) { t = cur ? cur + " " + w[i] : w[i]; d = D.value; d.text = t; D.setValue(d); if (cur && RM.box(l).w > maxW) { out.push(cur); cur = w[i]; } else cur = t; }
    out.push(cur); l.remove(); return out.join("\n");
};
RM.glow = function (l, color, soft) {                                                  // мягкое свечение плашки штатной тенью цвета
    var e = l.property("ADBE Effect Parade").addProperty("ADBE Drop Shadow"); e.property("ADBE Drop Shadow-0001").setValue(RM.hex(color)); e.property("ADBE Drop Shadow-0002").setValue(215); e.property("ADBE Drop Shadow-0004").setValue(0); e.property("ADBE Drop Shadow-0005").setValue(soft * RM.K); return l;
};
// Объём: группа и её слои становятся 3D, группа мягко поворачивается (или сразу стоит под углом, если времени нет)
RM.tilt = function (g, L, rot, t0, t1) {
    var N = ["ADBE Rotate X", "ADBE Rotate Y", "ADBE Rotate Z"], i, p, e; g.threeDLayer = true; for (i = 0; i < L.length; i++) L[i].threeDLayer = true;
    for (i = 0; i < 3; i++) { p = RM.T(g).property(N[i]); if (t0 === undefined) { p.setValue(rot[i]); continue; } if (!rot[i]) continue; p.setValueAtTime(t0, 0); p.setValueAtTime(t1, rot[i]); e = [new KeyframeEase(0, 60)]; p.setTemporalEaseAtKey(1, [new KeyframeEase(0, 40)], [new KeyframeEase(0, 40)]); p.setTemporalEaseAtKey(2, [new KeyframeEase(0, 85)], [new KeyframeEase(0, 85)]); }
};
RM.rise3 = function (g, a, dy, dur) {                                                  // карточка въезжает снизу и мягко тормозит (это группа, не текст)
    var p = RM.P(g, "pos"), v = p.value, z = v.length > 2 ? v[2] : 0, e = new KeyframeEase(0, 88), e0 = new KeyframeEase(0, 5);
    p.setValueAtTime(a, [v[0], v[1] + dy * RM.K, z]); p.setValueAtTime(a + dur, [v[0], v[1], z]); p.setTemporalEaseAtKey(1, [e0], [e0]); p.setTemporalEaseAtKey(2, [e], [e]); return g;
};
// Плашка проявляется прозрачностью (это фигура, не текст)
RM.fade = function (l, a, dur) { var p = RM.P(l, "op"), v = p.value, e = new KeyframeEase(0, 60); p.setValueAtTime(a, 0); p.setValueAtTime(a + dur, v); p.setTemporalEaseAtKey(1, [e], [e]); p.setTemporalEaseAtKey(2, [e], [e]); return l; };
// Фото или видео из файла. Один файл импортируется один раз. box: [ширина, высота] в макете 1080×1920, кадр заполняет её целиком
RM.media = function (path, o) {
    var f = new File(path), i, it = null, c = RM.comp, l, k, w, h, m, sh, ay;
    if (!f.exists) f = new File(RM.PLANDIR + "/" + path); if (!f.exists) f = new File(RM.ROOT + "/" + path);
    if (!f.exists) RM.err("нет файла вставки: " + path);
    for (i = 1; i <= app.project.numItems; i++) if (app.project.item(i) instanceof FootageItem && app.project.item(i).file && app.project.item(i).file.fsName === f.fsName) { it = app.project.item(i); break; }
    if (!it) it = app.project.importFile(new ImportOptions(f));
    l = c.layers.add(it); RM.mark(l, o.name || it.name); try { l.audioEnabled = false; } catch (e) {}
    w = o.w || c.width / RM.K; h = o.h || c.height / RM.K; k = Math.max(w / it.width, h / it.height) * 100;
    ay = h / (k / 100) / 2; ay = ay + (it.height - 2 * ay) * (o.focus === undefined ? 0.5 : o.focus);                       // focus: 0 — верх кадра, 0.5 — середина, 1 — низ
    if (o.group) l.setParentWithJump(o.group); RM.P(l, "anchor").setValue([it.width / 2, ay]); RM.P(l, "scale").setValue(o.group ? [k, k] : [k * RM.K, k * RM.K]);
    RM.P(l, "pos").setValue(o.group ? [o.x || 0, o.y || 0] : (o.x === undefined ? [c.width / 2, c.height / 2] : RM.pt(o.x, o.y)));
    RM.trim(l, o.from, o.to); if (it.duration) { l.startTime = RM.snap(o.from) - (o.start || 0); l.inPoint = RM.snap(o.from); l.outPoint = RM.snap(o.to); if (l.outPoint < o.to - 0.02) RM.err("вставка «" + it.name + "» короче сцены: возьми другой кусок или укороти сцену"); }
    if (o.r !== undefined) { m = l.property("ADBE Mask Parade").addProperty("ADBE Mask Atom"); sh = RM.round(w / (k / 100), h / (k / 100), o.r / (k / 100), it.width / 2, ay); m.property("ADBE Mask Shape").setValue(sh); }
    return l;
};
RM.round = function (w, h, r, cx, cy) {                                                 // скруглённый прямоугольник для маски
    var s = new Shape(), q = 0.5523 * r, x0 = cx - w / 2, x1 = cx + w / 2, y0 = cy - h / 2, y1 = cy + h / 2;
    s.vertices = [[x0 + r, y0], [x1 - r, y0], [x1, y0 + r], [x1, y1 - r], [x1 - r, y1], [x0 + r, y1], [x0, y1 - r], [x0, y0 + r]];
    s.inTangents = [[-q, 0], [0, 0], [0, -q], [0, 0], [q, 0], [0, 0], [0, q], [0, 0]]; s.outTangents = [[0, 0], [q, 0], [0, 0], [0, q], [0, 0], [-q, 0], [0, 0], [0, -q]]; s.closed = true; return s;
};
// Фон на весь кадр (карточка)
RM.card = function (color, a, b, name) {
    var l = RM.rect({ w: 1100, h: 1940, color: color, x: 540, y: 960, from: a, to: b, name: name || "card" }), c = RM.comp;
    RM.P(l, "scale").setValue([c.width / 1080 * 100, c.height / 1920 * 100]); RM.P(l, "pos").setValue([c.width / 2, c.height / 2]); return l;
};

// ───────── UmarbekScript: единственный источник текстовой анимации ─────────
// Имена кнопок: "word up/right/down/left", "char up/right/down/left", "1by1", "scale bounce", "position bounce".
// "fade on" есть, но она красит буквы в синий — в этом стиле её не нажимаем
RM.BUTTONS = ["1by1", "scale bounce", "position bounce", "fade on", "word up", "word right", "word down", "word left", "char up", "char right", "char down", "char left"];
RM.umarbekFile = function () {
    var a = [RM.ROOT + "/install/UmarbekScript/UmarbekScript.jsxbin", Folder.startup.fsName + "/Scripts/ScriptUI Panels/UmarbekScript.jsxbin", Folder.appPackage.parent.fsName + "/Scripts/ScriptUI Panels/UmarbekScript.jsxbin"], i, f;
    for (i = 0; i < a.length; i++) { f = new File(a[i]); if (f.exists) return f; }
    return null;
};
// UmarbekScript смотрит на клавиатуру: зажат Cmd или Ctrl — вместо появления ставит уход. Человек в это время может работать в другом окне,
// поэтому нашим кнопкам клавиатуру не показываем: своё окно открываем с подставным ScriptUI, где ничего не зажато
RM.shielded = function (RM_FILE) {
    var RM_REAL = ScriptUI, RM_DIR = Folder.current, RM_SRC;
    RM_FILE.encoding = "UTF-8"; if (!RM_FILE.open("r")) RM.err("не читается " + RM_FILE.fsName); RM_SRC = RM_FILE.read(); RM_FILE.close();
    (function () {
        var ScriptUI = { environment: { keyboardState: { metaKey: false, ctrlKey: false, altKey: false, shiftKey: false, keyName: "" } }, newImage: function (a, b, c, d) { return b === undefined ? RM_REAL.newImage(a) : RM_REAL.newImage(a, b, c, d); }, newFont: function (a, b, c) { return RM_REAL.newFont(a, b, c); }, Alignment: RM_REAL.Alignment, FontStyle: RM_REAL.FontStyle, version: RM_REAL.version };
        try { Folder.current = RM_FILE.parent; eval(RM_SRC); } finally { Folder.current = RM_DIR; }
    }).call($.global);
};
RM.umarbek = function () {
    if (RM.SCRIPT) { try { if (RM.SCRIPT.win.children.length) return RM.SCRIPT; } catch (e) {} }
    var w = null, old, f, S = { B: {}, dur: null, win: null }, i;
    try { if ($.global.RM_BUTTONS && $.global.RM_BUTTONS.children.length) w = $.global.RM_BUTTONS; } catch (e0) {}
    if (!w) {
        f = RM.umarbekFile(); if (!f) RM.err("нет UmarbekScript: файл install/UmarbekScript/UmarbekScript.jsxbin потерялся. Скачай репозиторий заново");
        old = []; while ((w = Window.find("palette", "UmarbekScript")) && old.length < 20) { old.push(w); w.text = "UmarbekScript " + old.length; }   // окна, которые человек открыл сам, не трогаем
        try { RM.shielded(f); w = Window.find("palette", "UmarbekScript"); if (w) w.text = "UmarbekScript · кнопки"; } finally { for (i = 0; i < old.length; i++) old[i].text = "UmarbekScript"; } $.global.RM_BUTTONS = w;
    }
    if (!w) RM.err("UmarbekScript не открылся: проверь Settings › Scripting & Expressions › Allow Scripts to Write Files");
    try { if (w.visible) w.hide(); } catch (e2) {}
    (function walk(g) { for (var i = 0; i < g.children.length; i++) { var c = g.children[i]; if (c.type === "iconbutton" || c.type === "button") S.B[String(c.helpTip).split(/[\r\n]/)[0]] = c; if (c.type === "edittext") S.dur = c; if (c.children) walk(c); } })(w);
    for (i = 0; i < RM.BUTTONS.length; i++) if (!S.B[RM.BUTTONS[i]]) RM.err("в UmarbekScript нет кнопки «" + RM.BUTTONS[i] + "»: нужна свежая версия из папки install");
    S.win = w; RM.SCRIPT = S; return S;
};
RM.animators = function (l) { return l.property("ADBE Text Properties").property("ADBE Text Animators"); };
// Нажать кнопку на слое. dur — сколько длится появление. mode: "in" (по умолчанию) | "out"
RM.press = function (l, name, dur, mode) {
    var S = RM.umarbek(), c = RM.comp, i, n0, r0 = 0, R, go, v, ok = false, bounce = /bounce/.test(name), z0 = bounce ? RM.P(l, "scale").value : null;
    if (!S.B[name]) RM.err("нет такой кнопки: " + name + ". Есть: " + RM.BUTTONS.join(", "));
    if (mode === "out") return RM.pressOut(l, name, dur);
    if (RM.MOVE && !bounce && l instanceof TextLayer) return RM.moved(l, name, dur);
    if (l instanceof TextLayer) n0 = RM.animators(l).numProperties;
    if (bounce) { R = RM.P(l, "rot"); r0 = R.value; }                                 // кнопка обнуляет наклон — вернём его после нажатия
    for (go = 0; go < 5 && !ok; go++) {                                               // панель изредка пропускает нажатие: проверяем и жмём ещё раз
        if (go) $.sleep(150);
        v = c.openInViewer(); try { if (v) v.setActive(); } catch (e) {}
        for (i = 1; i <= c.numLayers; i++) if (c.layer(i).selected) c.layer(i).selected = false;
        l.selected = true; S.dur.text = String(Math.round(dur * 1000) / 1000); S.dur.notify("onChange"); S.B[name].notify("onClick"); l.selected = false;
        ok = bounce ? (RM.P(l, "scale").numKeys > 1 || RM.P(l, "pos").numKeys > 1) : RM.animators(l).numProperties > n0;
    }
    if (!ok) RM.err("кнопка " + name + " не сработала на слое " + l.name);
    if (bounce && name === "scale bounce" && (Math.abs(z0[0] - 100) > 0.01 || Math.abs(z0[1] - 100) > 0.01)) { R = RM.P(l, "scale"); for (i = 1; i <= R.numKeys; i++) { v = R.keyValue(i); R.setValueAtKey(i, [v[0] * z0[0] / 100, v[1] * z0[1] / 100, v[2]]); } }   // кнопка всегда растит до 100 %, а у картинки свой размер
    if (bounce) { RM.rise(l, dur); R = RM.P(l, "rot"); if (r0) for (i = 1; i <= R.numKeys; i++) R.setValueAtKey(i, R.keyValue(i) + r0); }
    RM.log(name + " " + dur + " → " + l.name); return l;
};
// Bounce: сам подъём держим 0.33–0.40 с (кнопка ставит 5 кадров — это резко), частоту и затухание плагина не трогаем
RM.rise = function (l, dur) {
    var p, i, j, t0, t1, v, L = ["ADBE Scale", "ADBE Rotate Z", "ADBE Position", "ADBE Opacity"], d = Math.max(0.2, Math.min(dur || 0.36, 0.5));
    for (i = 0; i < L.length; i++) {
        p = RM.T(l).property(L[i]); if (!p || p.numKeys !== 2) continue;
        t0 = p.keyTime(1); t1 = p.keyTime(2); v = p.keyValue(2); if (Math.abs(t1 - t0 - d) < 0.005) continue;
        j = p.setValueAtTime(t0 + d, v); void 0; p.removeKey(p.nearestKeyIndex(t1));
    }
    return l;
};
// Уход: у скрипта он включается Cmd/Ctrl + клик, из кода клавишу не нажать. Поэтому берём ту же кнопку и переводим в его же формат Out
RM.OUTDIR = { up: "down", down: "up", left: "right", right: "left" };
RM.pressOut = function (l, name, dur) {
    var A = RM.animators(l), had = A.numProperties, back = [], i, a, s, m = l.property("ADBE Marker"), t = l.outPoint - dur, from, to, k, ev, inKey = null;
    for (i = 1; i <= m.numKeys; i++) if (m.keyValue(i).comment === "In") inKey = m.keyTime(i);
    k = RM.MOVE; RM.MOVE = null; try { RM.press(l, name, dur, "in"); } finally { RM.MOVE = k; }
    a = RM.animators(l).property(RM.animators(l).numProperties); a.name = "UmarbekScript_Out";
    s = a.property("ADBE Text Selectors").property(1).property("ADBE Text Percent Offset");
    from = name === "1by1" ? 100 : 100; to = name === "1by1" ? 0 : -100;
    s.expression = "// UmarbekScript_Out\nvar outPt = thisLayer.outPoint;\nvar startTime = outPt - 1.5;\nvar m = thisLayer.marker;\nfor (var i = 1; i <= m.numKeys; i++) {\n  if (m.key(i).comment === \"Out\") { startTime = m.key(i).time; break; }\n}\nlinear(time, startTime, outPt, " + from + ", " + to + ");";
    m = l.property("ADBE Marker");
    for (i = m.numKeys; i >= 1; i--) if (m.keyValue(i).comment === "In" && (inKey === null || Math.abs(m.keyTime(i) - inKey) > 0.002)) m.removeKey(i);
    if (inKey !== null) m.setValueAtTime(inKey, new MarkerValue("In"));
    m.setValueAtTime(t, new MarkerValue("Out"));
    RM.log(name + " (уход) " + dur + " → " + l.name); return l;
};
