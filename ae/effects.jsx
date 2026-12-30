// effects.jsx — текстовые эффекты с образцов (FX.*). Каждый: слова + время слов → готовая связка в кадре.
// Сцена s: { id, fx, from, to, words:[...], hits:[секунда каждого слова], x, y, accent, ... }.  from/to — границы плана (склейки).
// Числа сняты с готовых роликов (references/). Не подгоняй их на глаз: меняй слова, время и место.
var FX = {};
FX.LEAD = 0.5;                                                                        // анимация стартует за полсекунды ДО слова
FX.GRAD = { green: ["#2B694C", "#0A3600"], orange: ["#FF6900", "#802400"], blue: ["#4B8DFF", "#0B2E8A"], red: ["#E0405A", "#5E0815"], light: ["#FFFAF5", "#D9CDB8"] };
FX.need = function (s, n, what) {
    var w = s.words || []; if (w.length < n) RM.err("сцена " + s.id + " (" + s.fx + "): нужно " + what + ", а слов " + w.length);
    if (!(s.to > s.from)) RM.err("сцена " + s.id + ": to должно быть больше from"); return w;
};
FX.hits = function (s, n) {                                                           // время слов: из плана, а если нет — ровно по сцене
    var h = s.hits || [], i, step = (s.to - s.from) * 0.7 / Math.max(1, n), o = [];
    for (i = 0; i < n; i++) o.push(typeof h[i] === "number" ? h[i] : (i ? o[i - 1] + step : s.from + 0.1));
    return o;
};
FX.on = function (l, btn, hit, dur, s, lead) { RM.trim(l, hit - (lead === undefined ? FX.LEAD : lead), s.to); RM.press(l, btn, dur); return RM.gate(l, s.from); };
FX.hard = function (l, a, b) { return RM.trim(l, a, b); };                            // без анимации: ровно на слове
FX.gbox = function (l) { var b = RM.box(l), p = RM.pos(l), a = RM.P(l, "anchor").value; return { x: p[0] + b.x - a[0], r: p[0] + b.r - a[0], top: p[1] + b.y - a[1], bottom: p[1] + b.b - a[1], w: b.w }; };
FX.bounds = function (L) { var i, b, o = null; for (i = 0; i < L.length; i++) { if (!L[i]) continue; b = FX.gbox(L[i]); if (!o) o = b; else o = { x: Math.min(o.x, b.x), r: Math.max(o.r, b.r), top: Math.min(o.top, b.top), bottom: Math.max(o.bottom, b.bottom) }; } o.w = o.r - o.x; return o; };
FX.shift = function (L, dx, dy) { var i, p; for (i = 0; i < L.length; i++) if (L[i]) { p = RM.P(L[i], "pos"); p.setValue([p.value[0] + dx, p.value[1] + (dy || 0)]); } };
FX.middle = function (g, L, cx, maxW) {                                               // связку — по центру кадра; шире рабочей зоны — уменьшаем всю целиком
    var b = FX.bounds(L), k, v; FX.shift(L, (cx || 0) - (b.x + b.r) / 2);
    if (b.w > (maxW || 920)) { k = (maxW || 920) / b.w; v = RM.P(g, "scale").value; RM.P(g, "scale").setValue([v[0] * k, v[1] * k]); }
    return b;
};
FX.outline = function (l, color, w) {                                                 // тонкая светлая обводка поверх градиента
    if (/^Inter/.test(RM.F.main.id)) return null;                                     // у замены буквы сложены из частей: обводка покажет швы внутри букв
    var d2 = l.duplicate(), D = d2.property("ADBE Text Properties").property("ADBE Text Document"), d = D.value, E = d2.property("ADBE Effect Parade"), i;
    d.applyFill = false; d.applyStroke = true; d.strokeColor = RM.hex(color || "#FFFFFF"); d.strokeWidth = w || 1; D.setValue(d);
    for (i = E.numProperties; i >= 1; i--) E.property(i).remove(); d2.name = l.name + " · контур"; d2.comment = l.comment; return d2;
};
FX.cap = function (t) { t = String(t); return RM.F.script ? t.charAt(0).toUpperCase() + t.substr(1) : t; };   // рукописное слово — с большой буквы, иначе «ч» читается как «r»
FX.accent = function (l, name) { var g = FX.GRAD[name] || (name ? [name, name] : null); if (g) RM.gradient(l, g[0], g[1], [-0.24, 0.8], [1.6, 0.8]); return l; };
// ═════════ СПОКОЙНЫЙ СТИЛЬ (образец r08) ═════════

// Рукописные буквы размашистые: у «Т, К, М» широкая перекладина, у «б, в» хвост вверх, у «р, у, з» — вниз. Мелкие строки их обходят, а не ложатся сверху.
// Замеры в долях кегля от начала буквы: [слева, справа, насколько далеко от строки]. NOTCH — заглавные, у которых справа сверху пусто
FX.NOTCH = { "\u0418": 0.74, "\u0423": 0.76, "\u0426": 0.74, "\u0427": 0.73, "\u0428": 0.74, "\u0429": 0.74, "U": 0.74, "Y": 0.76, "Q": 0.74 };
FX.UP = { "\u0431": [0.17, 0.6, 0.83], "\u0432": [0.23, 0.67, 0.83], "\u0434": [0.05, 0.41, 0.72], "b": [0.23, 0.39, 0.63], "d": [0.42, 0.56, 0.63], "f": [0.21, 0.36, 0.63], "h": [0.22, 0.35, 0.62], "k": [0.22, 0.37, 0.62], "l": [0.19, 0.34, 0.63], "t": [0.19, 0.32, 0.6] };
FX.DOWN = { "\u0440": [-0.15, 0.02, 0.27], "\u0443": [-0.17, 0.22, 0.32], "\u0437": [-0.2, 0.21, 0.31], "\u0444": [0.03, 0.2, 0.27], "\u0446": [0.08, 0.31, 0.21], "\u0449": [0.27, 0.49, 0.21], "\u0434": [-0.11, 0.28, 0.32],
    "g": [-0.11, 0.29, 0.32], "j": [-0.4, 0, 0.32], "p": [-0.15, 0.02, 0.27], "q": [0.09, 0.21, 0.29], "y": [-0.17, 0.22, 0.32], "z": [-0.19, 0.21, 0.31], "f": [-0.12, 0.1, 0.35],
    "\u0417": [0.04, 0.89, 0.4], "\u0423": [0.21, 1.12, 0.4], "\u0426": [0.36, 1.24, 0.4], "\u0429": [0.65, 1.53, 0.4], "Y": [0.21, 1.12, 0.4], "G": [0, 0.84, 0.38], "J": [0, 0.8, 0.38],
    "\u041A": [0.97, 1.45, 0.18], "K": [0.97, 1.45, 0.18], "L": [0.73, 0.87, 0.31], "Z": [0.42, 1, 0.21] };
FX.swash = function (b) {                                                             // где у слова размах: cap — правый край заглавной, up и down — хвосты [слева, справа, высота], от левого края слова
    var s = String(RM.doc(b).text), e = RM.size(b), B = RM.box(b), q = b.duplicate(), D = q.property("ADBE Text Properties").property("ADBE Text Document"), out = { cap: 0, up: [], down: [] }, i, ch, o, up = /^GreatVibes/.test(RM.F.script.ps);
    function box(t) { var d = D.value; d.text = t; D.setValue(d); return RM.box(q); }
    function add(L, v) { if (v) L.push([o + v[0] * e, o + v[1] * e, v[2] * e]); }
    ch = s.charAt(0); if (ch !== ch.toLowerCase()) out.cap = FX.NOTCH[ch] ? FX.NOTCH[ch] * e : box(ch).w;
    for (i = 0; i < s.length; i++) { ch = s.charAt(i); if (!FX.UP[ch] && !FX.DOWN[ch]) continue; o = (i ? B.r - box(s.substr(i)).r : 0) - B.x; if (ch !== "\u0434" || up) add(out.up, FX.UP[ch]); if (ch !== "\u0434" || !up) add(out.down, FX.DOWN[ch]); }   // «д» у этих двух шрифтов смотрит в разные стороны
    q.remove(); return out;
};
// ladder — лесенка: мелкая строка, рукописное слово, слово курсивом, тонкая строка
FX.ladder = function (s) {
    var w = FX.need(s, 3, "строка, рукописное слово, слово курсивом и (можно) тонкая строка"), h = FX.hits(s, w.length), g = RM.group("группа", s.x || 540, s.y || 1112, s.from - 1.2, s.to, { breathe: [103.5, 99.5] }), W, B, k, e, q, a, b, c, d, L, i, n, t, wa, wc, x, y, X, Y;
    b = RM.text(FX.cap(w[1]), { font: "script", size: 209, align: "left", group: g, maxW: 800 }); e = RM.size(b); k = e / (209 * RM.font("script").k); B = RM.box(b); W = B.w;
    a = RM.text(w[0], { font: "Regular", size: 60, track: 20, align: "left", group: g }); c = RM.text(w[2], { font: "MediumItalic", size: 81, track: -48, align: "left", group: g });
    q = RM.F.script ? FX.swash(b) : { cap: 0, up: [], down: [] }; wa = RM.box(a).w; wc = RM.box(c).w; x = Math.max(0.385 * W, q.cap + 0.1 * e); y = -115 * k; X = 0.58 * W; Y = 54 * k;
    if (x + wa > W + 0.3 * wa && x > 0.385 * W) { x = 0.3 * W; y = B.y - 16; }                       // слово короткое, а заглавная широкая: строка встаёт над ним
    for (i = 0; i < q.up.length; i++) { t = q.up[i]; if (t[0] < x + wa + 8 && t[1] > x - 8) y = Math.min(y, -t[2] - 14); }
    for (n = 0; n < 3; n++) for (i = 0; i < q.down.length; i++) { t = q.down[i]; if (t[0] < X + wc && t[1] > X - 6 && t[1] + 10 - X < 0.4 * e) X = Math.max(X, t[1] + 10); }
    for (i = 0; i < q.down.length; i++) { t = q.down[i]; if (t[0] < X + wc && t[1] > X) Y = Math.max(Y, t[2] + 47); }
    RM.place(b, "left", 0, 28); RM.place(a, "left", x, 28 + y); RM.place(c, "left", X, 28 + Y); L = [a, b, c];
    if (w[3]) { d = RM.text(w[3], { font: "Light", size: 46, track: -10, align: "left", group: g, opacity: 85 }); RM.place(d, "left", X + 21, 28 + Y + 65); L.push(d); }
    FX.middle(g, L, 0, 900);
    FX.on(b, "char left", h[1], 1.4, s); FX.on(a, "word up", h[0], 1.3, s, 0.6); FX.on(c, "word up", h[2], 1.3, s); if (d) FX.on(d, "word up", h[3], 1.15, s);
    return g;
};
// rule — три строки наступают друг на друга, последняя крупная с градиентом; сбоку меняется мелкое слово
FX.rule = function (s) {
    var w = FX.need(s, 3, "три слова: спокойное, главное, самое крупное"), h = FX.hits(s, 3), sm = s.small || [], sh = s.smallHits || [], g = RM.group("группа", s.x || 540, s.y || 1219, s.from - 1.2, s.to), a, b, c, L, o, i, t, k, end, B, X;
    a = RM.text(w[0], { font: "Semibold", size: 88, track: -50, color: "white", align: "left", group: g, shadow: "tight", y: -119 });
    b = RM.text(w[1], { font: "BoldItalic", size: 139, track: -55, color: "white", align: "left", group: g, shadow: "tight", y: -30, maxW: 820 });
    c = RM.text(w[2], { font: "BoldItalic", size: 177, track: -63, color: "white", align: "left", group: g, shadow: "tight", y: 59, maxW: 800 });
    RM.place(c, "left", 0); RM.place(a, "left", 82); RM.place(b, "left", 105); k = RM.size(c) / (177 * RM.font("BoldItalic").k); if (k < 1) RM.P(c, "pos").setValue([RM.P(c, "pos").value[0], 59 - 30 * (1 - k)]);
    L = [a, b, c]; B = FX.gbox(c); X = B.r + 2;
    for (i = 0; i < sm.length; i++) { t = RM.text(sm[i], { font: "Medium", size: 52, track: -20, color: "white", align: "left", group: g, shadow: "tight", y: 23 }); RM.place(t, "left", X); if (FX.gbox(t).r > Math.max(FX.gbox(b).r, B.r) + 60) RM.place(t, "right", Math.max(FX.gbox(b).r, B.r), 59 + 62); L.push(t); }
    FX.middle(g, L, 0, 930);
    FX.on(a, "word up", h[0], 1.15, s); FX.on(b, "word up", h[1], 1.64, s); FX.accent(c, s.accent || "green"); FX.on(c, "word up", h[2], 0.9, s); o = FX.outline(c, "#FFFFFF", 1);
    for (i = 0; i < sm.length; i++) {
        t = L[3 + i]; var at = typeof sh[i] === "number" ? sh[i] : h[1] - 0.1 + i * 1.05; end = i < sm.length - 1 ? (typeof sh[i + 1] === "number" ? sh[i + 1] : at + 1.05) - FX.LEAD + 0.4 : s.to;
        RM.trim(t, at - FX.LEAD, end); if (i < sm.length - 1) RM.press(t, "word left", Math.min(1, (end - at + FX.LEAD) * 0.62), "out"); RM.press(t, "word left", 1); RM.gate(t, s.from);
    }
    return g;
};
// number — крупная цифра и строка под ней, строки сменяют друг друга
FX.number = function (s) {
    var w = FX.need(s, 2, "число и строка под ним"), h = FX.hits(s, w.length), g = RM.group("группа", s.x || 540, s.y || 1222, s.from - 1.2, s.to), n, i, t, end, a;
    n = RM.text(w[0], { font: "Medium", size: 201, track: -60, group: g, maxW: 860 }); RM.place(n, "center", 0, 0); RM.gradient(n, "#FFFAF5", s.accent ? FX.GRAD[s.accent][1] : "#4D3300", [0.15, -0.1], [1.37, 4.03]); FX.on(n, "char up", h[0], 1.1, s, 0.6);
    for (i = 1; i < w.length; i++) {
        t = RM.text(w[i], { font: "Medium", size: 54, track: -30, group: g, maxW: 860 }); RM.place(t, "center", 0, 78); a = h[i] - FX.LEAD; end = i < w.length - 1 ? Math.max(a + 0.7, h[i + 1] - FX.LEAD + 0.17) : s.to;
        RM.trim(t, a, end); if (i < w.length - 1) RM.press(t, "word left", Math.min(1, (end - a) * 0.75), "out"); RM.press(t, "word left", i < w.length - 1 ? Math.min(1, (end - a) * 0.52) : 1); RM.gate(t, s.from);
    }
    return g;
};
// shout — одно слово во всю грудь, под ним мелкое вразрядку
FX.shout = function (s) {
    var w = FX.need(s, 1, "главное слово"), h = FX.hits(s, w.length), g = RM.group("группа", s.x || 540, s.y || 1222, s.from - 1.2, s.to), a, b; if (w[1] && h[1] < h[0]) h = [h[1], h[1] + 0.4];   // мелкое прозвучало раньше: главное всё равно встаёт первым
    a = RM.text(w[0], { font: "BoldItalic", size: 168, track: -55, group: g, maxW: 860 }); RM.place(a, "center", 0, 0); if (s.accent) FX.accent(a, s.accent); FX.on(a, "word up", h[0], 1.2, s);
    if (w[1]) { b = RM.spaces(RM.text(w[1], { font: "Medium", size: 68, track: 285, group: g, maxW: 760 }), 40); RM.place(b, "center", 0, 111); FX.on(b, "1by1", h[1], 0.6, s, 0.25); }
    RM.P(g, "rot").setValue(-1.4); return g;
};
// spaced — тихая строка вразрядку поверх живой вставки
FX.spaced = function (s) {
    var w = FX.need(s, 1, "короткая строка"), h = FX.hits(s, 1), g = RM.group("группа", s.x || 540, s.y || 985, s.from - 0.5, s.to), a = RM.text(w[0], { font: "Medium", size: s.size || 50, track: 260, group: g, maxW: 860 });
    RM.place(a, "center", 0, 0); FX.on(a, "1by1", Math.max(h[0], s.from), Math.min(1.2, (s.to - s.from) * 1.2), s, 0.5); return g;
};
// repeat — одно слово повторяется ступеньками, старые копии гаснут
FX.repeat = function (s) {
    var w = FX.need(s, 1, "слово"), h = s.hits && s.hits.length > 1 ? s.hits : [s.from, s.from + 0.24, s.from + 0.44, s.from + 0.67], g = RM.group("группа", s.x || 540, s.y || 1000, s.from - 0.2, s.to), i, l, n = h.length;
    for (i = 0; i < n; i++) {
        l = RM.text(w[0], { font: "Medium", size: 84, track: -48, group: g }); RM.place(l, "center", (i - (n - 1) / 2) * 46, (i - (n - 1) / 2) * 62); FX.hard(l, h[i], s.to);
        RM.P(l, "op").expression = "h = [" + h.join(", ") + "]; o = [100, 56, 39, 22, 12]; n = 0; for (i = 0; i < h.length; i++) if (time >= h[i] - 0.001) n = i; o[Math.max(0, Math.min(4, n - " + i + "))];";
    }
    return g;
};
// card — светлая карточка на весь кадр, тёмный текст
FX.card = function (s) {
    var w = FX.need(s, 1, "одна-три строки"), h = FX.hits(s, w.length), bg = RM.card(s.bg || "paper", s.from, s.to), g = RM.group("группа", 540, s.y || 960, s.from - 1.2, s.to), i, l, n = w.length;
    for (i = 0; i < n; i++) { l = RM.text(w[i], { font: "Semibold", size: s.size || 68, track: -30, color: s.color || "dark", group: g, shadow: false, maxW: 900 }); RM.place(l, "center", 0, 24 + (i - (n - 1) / 2) * 84); FX.on(l, "word up", h[i], 1.2, s, i ? 0.5 : 0.62); }
    return g;
};
// widget — белая карточка-виджет: счётчик растёт, столбики поднимаются, карточка мягко наклоняется
FX.widget = function (s) {
    var w = FX.need(s, 1, "заголовок над карточкой"), v = s.value || 20, unit = s.unit === undefined ? " \u0447" : s.unit, n = Math.min(24, Math.max(5, s.bars || v)), a = s.from, bg, g, c, t, i, ex, step, bw, y0 = 1000, root, gr, vv, r, f, L = [], grow;
    bg = RM.card(s.bg || "paper", a, s.to); g = RM.group("группа 3D", 540, y0, a, s.to, { "float": false, scale: 1.16 });
    c = RM.rect({ w: 700, h: 470, r: 62, color: "#FFFFFF", group: g, from: a, to: s.to, name: "карточка", shadow: "soft" }); L.push(c);
    r = RM.rect({ w: 62, h: 62, r: 15, color: s.iconBg || "#00005B", x: -270, y: -165, group: g, from: a, to: s.to, name: "иконка" }); L.push(r);
    t = RM.text(s.icon || "Ae", { font: "Semibold", size: 32, track: -20, color: s.iconColor || "#9999FF", group: g, shadow: false, from: a, to: s.to, name: "иконка буквы" }); RM.place(t, "center", -270, -154); L.push(t);
    t = RM.text(s.title || "After Effects", { font: "Semibold", size: 40, track: -20, color: "ink", align: "left", group: g, shadow: false, from: a, to: s.to, name: "название" }); RM.place(t, "left", -222, -151); L.push(t);
    t = RM.text(s.period || "\u0437\u0430 \u043C\u0435\u0441\u044F\u0446", { font: "Regular", size: 32, track: -10, color: "grey", align: "right", group: g, shadow: false, from: a, to: s.to, name: "период" }); RM.place(t, "right", 302, -153); L.push(t);
    t = RM.text(v + unit, { font: "Semibold", size: 104, track: -40, color: "ink", align: "left", group: g, shadow: false, from: a, to: s.to, name: "счётчик" }); RM.place(t, "left", -300, -30); L.push(t);
    step = 612 / n; bw = Math.min(40, step * 0.62); grow = Math.min(0.034, (s.to - a - 0.7) / n);
    t.property("ADBE Text Properties").property("ADBE Text Document").expression = "v = Math.round(linear(time, " + (a + 0.15).toFixed(3) + ", " + (a + Math.max(0.8, grow * n + 0.15)).toFixed(3) + ", 0, " + v + ")); v + \"" + String(unit).replace(/"/g, "") + "\";";
    r = RM.comp.layers.addShape(); RM.mark(r, "столбики"); r.setParentWithJump(g); RM.P(r, "pos").setValue([0, 0]); RM.P(r, "scale").setValue([100, 100]); RM.trim(r, a, s.to); L.push(r); root = r.property("ADBE Root Vectors Group");
    for (i = 0; i < n; i++) {
        gr = root.addProperty("ADBE Vector Group"); gr.name = String(i + 1); vv = gr.property("ADBE Vectors Group"); f = vv.addProperty("ADBE Vector Shape - Rect"); f.property("ADBE Vector Rect Roundness").setValue(6);
        ex = "h = ease(time, " + (a + 0.25 + i * grow).toFixed(3) + ", " + (a + 0.6 + i * grow).toFixed(3) + ", 0.01, 120); ";
        f.property("ADBE Vector Rect Size").expression = ex + "[" + bw.toFixed(1) + ", h];"; f.property("ADBE Vector Rect Position").expression = ex + "[" + (-306 + step * (i + 0.5)).toFixed(1) + ", 150 - h / 2];";
        f = vv.addProperty("ADBE Vector Graphic - Fill"); f.property("ADBE Vector Fill Color").setValue(RM.hex(s.barColor || "blue"));
    }
    t = RM.text(s.foot || "", { font: "Regular", size: 28, track: -8, color: "grey", align: "left", group: g, shadow: false, from: a, to: s.to, name: "подпись" }); if (s.foot) { RM.place(t, "left", -300, 200); L.push(t); } else t.remove();
    t = RM.text(w[0], { font: "Semibold", size: 68, track: -35, color: s.color || "dark", group: g, shadow: false, name: "заголовок", maxW: 860 }); RM.place(t, "center", 0, -290); FX.on(t, "word up", FX.hits(s, 1)[0], 1.1, s, 0.3); L.push(t);
    RM.tilt(g, L, [-28, 27, 9], a, Math.min(s.to, a + 1.25));
    RM.rise3(g, a, 120, 0.5); return g;
};
// subs — субтитры: 1–3 слова на экране, стоят ровно, меняются на слове. words — куски, hits — их начало
FX.subs = function (s) {
    var w = FX.need(s, 1, "куски субтитров"), h = FX.hits(s, w.length), i, l, out = [], y = s.y || (s.insert ? 985 : 1062);
    for (i = 0; i < w.length; i++) {
        if (!w[i]) continue; l = RM.text(w[i], { font: "Semibold", size: s.size || 58, track: -40, color: s.color || "cream", shadow: s.color ? false : "soft", maxW: 900, name: "суб " + w[i] }); RM.P(l, "pos").setValue(RM.pt(s.x || 540, y));
        FX.hard(l, Math.max(s.from, h[i]), i < w.length - 1 ? h[i + 1] : s.to); out.push(l);
    }
    return out;
};
// around — слова вокруг человека (до 11), в центре число или ничего
FX.around = function (s) {
    var w = FX.need(s, 3, "от трёх до одиннадцати коротких слов"), h = FX.hits({ from: s.from, to: s.from + Math.min(2, (s.to - s.from) * 0.6), hits: s.hits }, w.length), i, l, n, p,
        P = [[94, 263, "left", "char up"], [540, 263, "center", "char down"], [986, 263, "right", "char right"], [94, 503, "left", "char down"], [986, 503, "right", "1by1"], [94, 743, "left", "char up"], [986, 743, "right", "word up"], [94, 1223, "left", "char left"], [986, 1223, "right", "word left"], [94, 1423, "left", "word down"], [986, 1423, "right", "word right"]],
        O = { 3: [0, 1, 2], 4: [0, 2, 5, 6], 5: [0, 1, 2, 5, 6], 6: [0, 2, 3, 4, 7, 8], 7: [0, 1, 2, 3, 4, 7, 8], 8: [0, 2, 3, 4, 5, 6, 7, 8], 9: [0, 1, 2, 3, 4, 5, 6, 7, 8], 10: [0, 2, 3, 4, 5, 6, 7, 8, 9, 10], 11: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10] }[Math.min(11, w.length)], g = RM.group("группа", 540, 960, s.from - 1.2, s.to), hold = s.to - s.from;
    for (i = 0; i < Math.min(11, w.length); i++) {
        p = P[O[i]]; l = RM.text(w[i], { font: "Medium", size: 34, color: "#FFFFFF", align: p[2], group: g, shadow: "small", maxW: 330 }); RM.place(l, p[2], p[0] - 540, p[1] - 960 + 12);
        RM.trim(l, h[i] - 0.4, s.to); if (hold > 2.6) RM.press(l, p[3], 1.2, "out"); RM.press(l, p[3], Math.min(2, hold * 0.5)); RM.gate(l, s.from);
    }
    if (s.number) { n = RM.text(s.number, { font: "Semibold", size: 198, track: -60, color: "cream", group: g, maxW: 620 }); RM.place(n, "center", 0, 110); (s.accent ? FX.live : FX.accent)(n, s.accent || "orange"); RM.trim(n, (s.numberHit || s.from + 0.4) - FX.LEAD, s.to); RM.press(n, "char left", 1.1); RM.gate(n, s.from); }
    return g;
};
// plate — плашка с рамкой выделения, как объект в монтажной программе. kind: bad (красная), good (зелёная), blue, white
FX.plate = function (s) {
    var w = FX.need(s, 1, "текст плашки"), h = FX.hits(s, w.length), C = { bad: ["#6B0A1C", "#FCFCFC"], good: ["#1F6B53", "#FCFCFC"], blue: ["#0A84FF", "#FFFFFF"], white: ["#FFFFFF", "#1C1C1E"] }[s.kind || "bad"], g = RM.group("группа 3D", s.x || 540, s.y || 1420, s.from - 1.2, s.to), t, b, p, f, i, hx, hy, W, H = 148, L, at = Math.max(s.from, h[0] - 0.4);
    t = RM.text(w[0], { font: "Medium", size: 76, track: -45, color: C[1], group: g, shadow: false, maxW: 800 }); RM.place(t, "center", 0, 27); b = RM.box(t); W = b.w + 100;
    p = RM.rect({ w: W, h: H, r: 26, color: C[0], group: g, from: at, to: s.to, name: "плашка", shadow: "soft" }); p.moveAfter(t); L = [t, p]; RM.trim(t, at + 0.1, s.to); RM.press(t, "word up", 0.9);
    if (s.frame !== false && (s.kind || "bad") !== "white") {
        f = RM.rect({ w: W + 64, h: H + 62, stroke: "#FFFFFF", strokeW: 3, group: g, from: Math.max(at + 0.35, s.from), to: s.to, name: "рамка выделения" });
        for (hx = -1; hx <= 1; hx++) for (hy = -1; hy <= 1; hy++) if (hx || hy) RM.addRect(f, 19, 19, 3, "#FFFFFF", hx * (W + 64) / 2, hy * (H + 62) / 2);
        L.push(f);
    }
    if (s.tilt !== false && (s.kind || "bad") !== "white") RM.tilt(g, L, [0, -8, -1.2]);
    if ((s.kind || "bad") === "white") RM.fade(p, p.inPoint, 0.3); else RM.press(p, "scale bounce", 0.3); return g;
};
// cta — призыв: две строки, между ними можно оставить место под предмет (gap)
FX.cta = function (s) {
    var w = FX.need(s, 1, "призыв"), h = FX.hits(s, w.length), gap = s.gap || 0, g = RM.group("группа", s.x || 540, s.y || (gap ? 1216 : 1100), s.from - 1.2, s.to), i, l, n = w.length;
    for (i = 0; i < n; i++) { l = RM.text(w[i], { font: "Semibold", size: 68, track: -36, group: g, maxW: 900 }); RM.place(l, "center", 0, 22 + (i - (n - 1) / 2) * (gap || 86)); FX.on(l, "word up", h[i], 1.3, s); }
    return g;
};
// ═════════ ВСТАВКА НА ВЕСЬ КАДР (в любом стиле) ═════════
// insert — живое видео или фото из файла; words[0] можно дать тихой строкой вразрядку
FX.insert = function (s) {
    if (!s.file) RM.err("сцена " + s.id + " (insert): укажи file, путь к видео или фото"); var m = RM.media(s.file, { from: s.from, to: s.to, start: s.start || 0, focus: s.focus, name: "вставка" }); if (s.words && s.words[0]) FX.spaced(s); return m;
};

FX.ACC = { orange: "#FF6A13", coral: "#D9694A", green: "#2A8C5F", blue: "#0A84FF", red: "#E5383B", light: "#FAEBD7", wine: "#8E1230", peach: "#FFDCC4" };
FX.GRAD.coral = ["#F78E6B", "#A8482B"]; FX.GRAD.peach = ["#FFE7D6", "#E0A988"];
FX.LIVE = { orange: ["#FF8126", "#F05A00"], coral: ["#F78E6B", "#CC5D3C"], green: ["#4CC98F", "#1E8A5B"], blue: ["#5AA6FF", "#0A6BE8"], red: ["#FF6166", "#D4262C"], light: ["#FFFAF5", "#E6D9C4"], wine: ["#E0496E", "#9C1A3A"], peach: ["#FFE7D6", "#F2BFA4"] };   // яркий вариант акцента: слово поверх съёмки
FX.live = function (l, name) { var g = FX.LIVE[name] || (name ? [name, name] : null); if (g) RM.gradient(l, g[0], g[1], [0, 0.8], [1, 0.8]); return l; };
FX.acc = function (s, d) { var n = s.accent || d || "orange"; return FX.ACC[n] || n; };
FX.ink = function (c) { if (c === FX.ACC.coral) return "#FFFFFF"; var v = RM.hex(c); return 0.299 * v[0] + 0.587 * v[1] + 0.114 * v[2] > 0.5 ? "#1C1C1E" : "#FFFFFF"; };   // буквы на плашке: тёмные или белые
FX.pop = function (l, dur) { var r = RM.P(l, "rot"), v = r.value, i; RM.press(l, "scale bounce", dur || 0.36); r = RM.P(l, "rot"); for (i = r.numKeys; i >= 1; i--) r.removeKey(i); r.setValue(v); return l; };   // bounce ровно, без качания: плашки, облачка, значки
FX.lines = function (t) { return String(t).split(/[\r\n]/).length; };
FX.bgOf = function (s, d) { var c = s.bg === undefined ? d : s.bg; if (!c) return null; RM.card(c, s.from, s.to); s._ink = FX.ink(c); return c; };   // цветная карточка под сценой; bg: false — поверх съёмки
// Слово на плашке: плашка растёт кнопкой scale bounce, слово приклеено к ней. o: h, padX, r, base (базовая линия от центра плашки)
FX.chip = function (g, t, o) {
    var b = RM.box(t), p = RM.rect({ w: o.w || b.w + o.pad * 2, h: o.h, r: o.r, color: o.color, opacity: o.opacity, stroke: o.stroke, strokeW: 2, x: o.x, y: o.y, group: g, from: o.from, to: o.to, name: "плашка " + t.name.replace(/^.* · /, ""), shadow: o.shadow === false ? null : "small" });
    if (o.rot) RM.P(p, "rot").setValue(o.rot); t.setParentWithJump(p); RM.P(t, "pos").setValue([0, 0]); RM.P(t, "rot").setValue(0); RM.P(t, "scale").setValue([100, 100]); RM.place(t, "center", 0, o.base); t.moveBefore(p); RM.trim(t, p.inPoint, o.to); return FX.pop(p);
};
// ───────── добавки к титрам ─────────
FX.adjust = function (name, a, b) {                                                    // корректирующий слой над съёмкой, под словами
    var c = RM.comp, i, it, src = null, l; for (i = 1; i <= app.project.numItems; i++) { it = app.project.item(i); if (it.name === "UR · поверх съёмки" && it instanceof FootageItem && it.width === c.width && it.height === c.height) { src = it; break; } }
    l = src ? c.layers.add(src) : c.layers.addSolid([1, 1, 1], "UR · поверх съёмки", c.width, c.height, 1, c.duration); l.adjustmentLayer = true; RM.mark(l, name); return RM.trim(l, a, b);
};
// look — съёмка под титром: dim (темнее), blur (размыта), bw (чёрно-белая). Мягко за треть секунды
FX.look = function (s) {
    var l, e, p, f = 0.35, k = String(s.look), z = new KeyframeEase(0, 60), ease = function (q) { q.setTemporalEaseAtKey(1, [z], [z]); q.setTemporalEaseAtKey(2, [z], [z]); };
    if (k === "dim") { l = RM.card("#000000", s.from, s.to, "затемнение"); p = RM.P(l, "op"); p.setValueAtTime(s.from, 0); p.setValueAtTime(s.from + f, 46); ease(p); return l; }
    if (k !== "blur" && k !== "bw") RM.err("look бывает dim, blur или bw, а стоит «" + k + "»");
    l = FX.adjust(k === "blur" ? "размытие" : "чёрно-белое", s.from, s.to);
    if (k === "blur") { e = l.property("ADBE Effect Parade").addProperty("ADBE Gaussian Blur 2"); e.property("ADBE Gaussian Blur 2-0003").setValue(1); p = e.property("ADBE Gaussian Blur 2-0001"); p.setValueAtTime(s.from, 0); p.setValueAtTime(s.from + f, 34 * RM.K); ease(p); }
    else l.property("ADBE Effect Parade").addProperty("ADBE Tint");
    return l;
};
// Где стоят слова сцены (в макете 1080×1920): рамка, самое крупное слово и высота для бегущей строки
FX.area = function (tag) {
    var c = RM.comp, i, l, b, o = null, best = null, y, z, p, q, g, k, ty = 0; for (i = 1; i <= c.numLayers; i++) {
        l = c.layer(i); if (l.comment !== "RM|" + tag || !(l instanceof TextLayer) || !l.enabled || / · (контур|свет)$/.test(l.name)) continue; p = RM.pos(l); q = RM.P(l, "anchor").value;
        if (l.parent && l.parent.parent) { g = l.parent.parent; k = RM.P(g, "scale").valueAtTime(l.inPoint, true)[0] / 100; b = FX.deep(l, g, k); y = b.base; } else { b = RM.compBox(l, (l.inPoint + 2 * l.outPoint) / 3); k = l.parent ? RM.P(l.parent, "scale").valueAtTime(l.inPoint, true)[0] / 100 : RM.K; y = (l.parent ? RM.P(l.parent, "pos").valueAtTime(l.inPoint, true)[1] : 0) + (p[1] - q[1]) * (l.parent ? k : 1); }
        b = { x: (b.x - RM.OX) / RM.K, y: (b.y - RM.OY) / RM.K, w: b.w / RM.K, h: b.h / RM.K, l: l }; z = RM.size(l) * k / RM.K; y = (y - RM.OY) / RM.K; ty = Math.max(ty, y + Math.max(92, 0.24 * z + 54)); b.z = z;
        if (!best || z * b.w > best.z * best.w) best = b; o = o ? { x: Math.min(o.x, b.x), y: Math.min(o.y, b.y), r: Math.max(o.r, b.x + b.w), b: Math.max(o.b, b.y + b.h) } : { x: b.x, y: b.y, r: b.x + b.w, b: b.y + b.h };
    }
    if (o) { o.best = best; o.tail = ty; } return o;
};
FX.deep = function (l, g, k) {                                                        // слово лежит на плашке, плашка в группе: складываем оба сдвига
    var b = RM.box(l), p = RM.pos(l), a = RM.P(l, "anchor").value, q = RM.P(l.parent, "pos").valueAtTime(l.outPoint - 0.05, true), o = RM.P(g, "pos").valueAtTime(l.inPoint, true), pa = RM.P(l.parent, "anchor").value;
    return { x: o[0] + (q[0] - pa[0] + p[0] + b.x - a[0]) * k, y: o[1] + (q[1] - pa[1] + p[1] + b.y - a[1]) * k, w: b.w * k, h: b.h * k, base: o[1] + (q[1] - pa[1] + p[1] - a[1]) * k };
};
// tail — титр стоит, а под ним в одном месте бежит остальная речь: мелко, ровно, без анимации. tailStyle: "[" — в скобках цвета акцента, "spaced" — вразрядку
FX.tail = function (s) {
    var A = FX.area(RM.TAG), T = s.tail, h = s.tailHits || [], i, l, st = String(s.tailStyle || ""), sp = st === "spaced", br = st === "[" || st === "brackets", y, t; if (!A || !(T instanceof Array) || !T.length) return;
    y = Math.min(1580, (s.tailY || A.tail) + (sp ? 14 : 0));
    for (i = 0; i < T.length; i++) {
        t = br ? "[" + T[i] + "]" : T[i]; l = RM.text(t, { font: "Medium", size: sp ? 40 : 48, track: sp ? 230 : -30, color: s._ink || "#FFFFFF", shadow: s._ink ? false : "soft", maxW: 880, x: s.tailX || 540, y: y, name: "строка " + T[i] });
        if (br) { RM.tint(l, 0, 1, FX.acc(s)); RM.tint(l, t.length - 1, t.length, FX.acc(s)); }
        FX.hard(l, Math.max(s.from, h[i]), i < T.length - 1 ? h[i + 1] : s.to);
    }
};
// emoji — цветной значок у правого верхнего угла самого крупного слова (картинку рисует tools/build.py)
FX.emoji = function (s) {
    var A = FX.area(RM.TAG), b, m, z = s.emojiSize || 118, h = typeof s.emojiHit === "number" ? s.emojiHit : (s.hits && s.hits.length ? s.hits[s.hits.length - 1] : s.from + 0.4); if (!A || !s.emojiFile) return; b = A.best;
    m = RM.media(s.emojiFile, { w: z, h: z, x: Math.min(980, b.x + b.w + z * 0.2), y: b.y - z * 0.12, from: Math.max(s.from, h), to: s.to, name: "значок" }); m.moveToBeginning(); FX.pop(m);
};
// росчерк от руки под словом, рисуется сам
FX.swoosh = function (g, b, color, at, s) {
    var w = b.r - b.x, y = b.bottom + 16, a = Math.max(s.from, at); return RM.curve({ pts: [[b.x - 6, y - 6], [b.x + w * 0.62, y + 10], [b.r + 16, y - 26]], tin: [[0, 0], [-w * 0.3, 2], [-w * 0.14, 20]], tout: [[w * 0.2, 14], [w * 0.2, -2], [0, 0]], color: color, w: 9, group: g, from: a, to: s.to, draw: [a, a + 0.5], name: "росчерк" });
};
// list — заголовок и пункты с цветными точками, каждый на своём слове. kind: dots | plates (пункты на цветных плашках) | glass (на стеклянных). plate: true — заголовок на плашке
FX.list = function (s) {
    var w = FX.need(s, 2, "заголовок (или пустая строка) и пункты"), h = FX.hits(s, w.length), n = w.length - 1, K = s.kind || "dots", C = FX.acc(s), bg = FX.bgOf(s, null), col = bg ? s._ink : "#FFFFFF", sh = bg ? false : "soft", step = K === "dots" ? (n > 4 ? 84 : 100) : (n > 3 ? 108 : 124), y0 = -((n - 1) * step) / 2 + (w[0] ? 62 : 0), g = RM.group("группа", s.x || 540, s.y || (bg ? 960 : (w[0] ? 1161 - y0 : 1190)), s.from - 1.2, s.to), i, t, d, L = [], X, mw = 0, T;
    if (w[0]) {
        t = RM.text(w[0], { font: "Semibold", size: s.plate ? 72 : 124, track: -46, color: s.plate ? FX.ink(C) : col, group: g, shadow: s.plate ? false : sh, maxW: 800 });
        if (s.plate) FX.chip(g, t, { h: 104, pad: 26, r: 22, base: 25, color: C, x: 0, y: y0 - 143, from: Math.max(s.from, h[0] - 0.15), to: s.to }); else { RM.place(t, "center", 0, y0 - 136); FX.on(t, "word up", h[0], 1.2, s); }
    }
    if (K === "dots") {
        for (i = 1; i <= n; i++) { t = RM.text(w[i], { font: "Medium", size: 56, track: -36, color: col, align: "left", group: g, shadow: sh, maxW: 720 }); mw = Math.max(mw, RM.box(t).w); L.push(t); }
        X = Math.min(-(mw + 50) / 2, -236);
        for (i = 0; i < n; i++) { RM.place(L[i], "left", X + 50, y0 + i * step); d = RM.rect({ w: 26, h: 26, r: 13, color: C, x: X + 13, y: y0 + i * step - 19, group: g, from: Math.max(s.from, h[i + 1] - 0.2), to: s.to, name: "точка " + (i + 1) }); RM.press(d, "scale bounce", 0.33); FX.on(L[i], "word left", h[i + 1], 0.95, s, 0.42); }
        return g;
    }
    T = K === "glass" ? { c: "#FFFFFF", o: 17, t: "#FFFFFF" } : { c: C, o: 100, t: FX.ink(C) };
    for (i = 1; i <= n; i++) { t = RM.text(w[i], { font: "Medium", size: 60, track: -36, color: T.t, group: g, shadow: false, maxW: 760 }); FX.chip(g, t, { h: 88, pad: 24, r: 20, base: 21, color: T.c, opacity: T.o, rot: s.tilt ? [-3.5, 2.4, -2.2, 3, -2][(i - 1) % 5] : 0, x: 0, y: y0 + (i - 1) * step - 20, from: Math.max(s.from, h[i] - 0.12), to: s.to, shadow: K === "glass" ? false : "small" }); }
    return g;
};
// say — фраза в две-пять строк, строка собирается на своих словах. bold — номер жирной строки, mark — номер цветной, underline: true — росчерк под последней, bg — на цветной карточке
FX.say = function (s) {
    var w = FX.need(s, 2, "от двух до пяти строк"), h = FX.hits(s, w.length), n = w.length, z = { 2: 100, 3: 88, 4: 74, 5: 64 }[Math.min(5, n)], ld = z * 1.02, bg = FX.bgOf(s, null), col = s.color || s._ink || "#FFFFFF", g = RM.group("группа", s.x || 540, s.y || (bg ? 960 : 1120), s.from - 1.2, s.to), i, l, b, bo = s.bold === undefined ? 0 : Number(s.bold);
    for (i = 0; i < n; i++) { l = RM.text(w[i], { font: bo === i + 1 ? "BoldItalic" : "Semibold", size: z, track: -44, color: col, group: g, shadow: bg ? false : "soft", maxW: 880 }); RM.place(l, "center", 0, z * 0.34 + (i - (n - 1) / 2) * ld); if (Number(s.mark) === i + 1) (bg && FX.ink(bg) === "#1C1C1E" ? FX.accent : FX.live)(l, s.accent || "coral"); b = FX.gbox(l); FX.on(l, "word up", h[i], 1, s, 0.45); }
    if (s.underline) FX.swoosh(g, b, FX.acc(s, "red"), h[n - 1] + 0.25, s); return g;
};
// bubble — белое облачко сообщения рядом с человеком. side: left | right | down — куда смотрит хвостик
FX.bubble = function (s) {
    var w = FX.need(s, 1, "одна-две короткие строки"), h = FX.hits(s, 1), sd = s.side || "left", n = w.length, g = RM.group("группа", s.x || (sd === "down" ? 700 : 600), s.y || (sd === "down" ? 330 : 1260), s.from - 0.2, s.to), i, l, L = [], mw = 0, W, H, p, T, tip, v = s.dark ? ["#0A84FF", "#FFFFFF"] : ["#FFFFFF", "#1C1C1E"], E, f, at = Math.max(s.from, h[0] - 0.15);
    for (i = 0; i < n; i++) { l = RM.text(w[i], { font: "Medium", size: 54, track: -32, color: v[1], align: "left", group: g, shadow: false, maxW: 640 }); mw = Math.max(mw, RM.box(l).w); L.push(l); }
    W = mw + 60; H = n * 57 + 50; T = { left: [[-W / 2 + 3, 2], [-W / 2 - 30, 22], [-W / 2 + 3, 42]], right: [[W / 2 - 3, 2], [W / 2 + 30, 22], [W / 2 - 3, 42]], down: [[-W * 0.3 - 26, H / 2 - 3], [-W * 0.3 - 6, H / 2 + 32], [-W * 0.3 + 16, H / 2 - 3]] }[sd]; if (!T) RM.err("сцена " + s.id + " (bubble): side бывает left, right или down"); tip = T[1];
    p = RM.rect({ w: W, h: H, r: 25, color: v[0], group: g, from: at, to: s.to, name: "облачко", shadow: "soft" }); E = p.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group"); f = new Shape(); f.vertices = T; f.closed = true; E.addProperty("ADBE Vector Shape - Group").property("ADBE Vector Shape").setValue(f); E.addProperty("ADBE Vector Graphic - Fill").property("ADBE Vector Fill Color").setValue(RM.hex(v[0]));
    for (i = 0; i < n; i++) { l = L[i]; l.setParentWithJump(p); RM.P(l, "pos").setValue([0, 0]); RM.P(l, "scale").setValue([100, 100]); RM.place(l, "left", -W / 2 + 30, -H / 2 + 25 + 43 + i * 57); l.moveBefore(p); RM.trim(l, at, s.to); }
    RM.P(p, "anchor").setValue(tip); RM.P(p, "pos").setValue(tip); FX.pop(p); return g;                                           // растёт из хвостика
};
// плитка с одним знаком или буквой: «?», «+», «х». Знак стоит ровно в середине
FX.sign = function (g, ch, o) {
    var t = RM.text(ch, { font: o.font || "Semibold", size: o.size, color: o.ink || FX.ink(o.color), group: g, shadow: false, name: o.name || ch }), b = RM.box(t);
    return FX.chip(g, t, { w: o.w, h: o.h, r: o.r, base: -(b.y + b.h / 2), color: o.color, rot: o.rot || 0, x: o.x, y: o.y, from: o.from, to: o.to, shadow: o.shadow });
};
// choice — вопрос с выбором: «Продавать дорого [или] часто [?]». mid — слово на плашке между ответами, end — знак в конце
FX.choice = function (s) {
    var w = FX.need(s, 2, "первый вариант (можно в две строки) и второй"), h = FX.hits(s, 2), C = FX.acc(s), g = RM.group("группа", s.x || 540, s.y || 1110, s.from - 1.2, s.to, { breathe: [102.5, 99.5] }), a, b, t, B, e = s.end === undefined ? "?" : s.end, n = FX.lines(w[0]), Q = e ? 92 : 0;
    a = RM.text(w[0], { font: "Semibold", size: 134, track: -50, lead: 108, color: "#FFFFFF", group: g, maxW: 880 }); RM.place(a, "center", 0, -(n - 1) * 108 * RM.size(a) / 134); FX.on(a, "word up", h[0], 1, s);
    b = RM.text(w[1], { font: "Semibold", size: 134, track: -50, color: "#FFFFFF", group: g, maxW: 760 }); RM.place(b, "center", -Q / 2, 160); B = FX.gbox(b); FX.on(b, "word up", h[1], 1, s);
    t = RM.text(s.mid || "\u0438\u043B\u0438", { font: "Semibold", size: 62, track: -30, color: s.ink || "#FFFFFF", group: g, shadow: false }); FX.chip(g, t, { h: 74, pad: 19, r: 17, base: 19, color: C, rot: -7, x: 0, y: 36, from: Math.max(s.from, h[1] - 0.4), to: s.to });
    if (e) FX.sign(g, e, { w: 78, h: 90, r: 20, size: 72, color: C, ink: s.ink || "#FFFFFF", rot: 9, x: B.r + 58, y: 160 - 0.36 * RM.size(b) + 12, from: Math.max(s.from, h[1] + 0.12), to: s.to }); return g;
};
// step — шаг с номером: крупная цифра выглядывает из-за цветной плашки, на плашке вопрос или название и список, который пополняется
FX.step = function (s) {
    var w = FX.need(s, 2, "номер, название шага и (можно) до пяти пунктов"), m = Math.min(5, w.length - 2), h = FX.hits(s, w.length), C = FX.acc(s), ink = "#1C1C1E", bg = FX.bgOf(s, "#FCFCFC"), g, q, t, i, l, b, W, H, n, p, at = Math.max(s.from, h[1] - 0.25), it = m > 0;
    g = RM.group("группа", s.x || 540, s.y || (bg ? 1000 : 1230), s.from - 1.2, s.to);
    t = RM.text(it ? w[1] : RM.wrap(w[1], { font: "Semibold", size: 72, track: -40 }, 520), { font: it ? "BoldItalic" : "Semibold", size: it ? 80 : 72, track: -40, lead: 74, color: ink, group: g, shadow: false, maxW: 640 }); n = FX.lines(RM.doc(t).text); b = RM.box(t); W = it ? 760 : Math.max(420, b.w + 84); H = it ? 158 + m * 92 : 92 + n * 74;
    p = RM.rect({ w: W, h: H, r: 44, color: C, stroke: ink, strokeW: 3, x: 0, y: 0, group: g, from: at, to: s.to, name: "плашка", shadow: bg ? false : "small" });
    t.setParentWithJump(p); RM.P(t, "pos").setValue([0, 0]); RM.P(t, "scale").setValue([100, 100]); RM.place(t, "center", 0, it ? -H / 2 + 100 : -(n - 1) * 37 + 25); t.moveBefore(p); RM.trim(t, at, s.to);
    for (i = 0; i < m; i++) { l = RM.text("\u2014 " + w[i + 2], { font: "MediumItalic", size: 60, track: -34, color: ink, align: "left", group: p, shadow: false, maxW: W - 110 }); RM.place(l, "left", -W / 2 + 56, -H / 2 + 196 + i * 92); FX.on(l, "word left", h[i + 2], 0.8, s, 0.35); l.moveBefore(p); }
    RM.press(p, "scale bounce", 0.36);
    q = RM.text(w[0], { font: "Semibold", size: 268, track: -46, color: bg ? s._ink : "#FFFFFF", group: g, shadow: bg ? false : "soft", maxW: 620 }); RM.place(q, "center", 0, -H / 2 + 26); FX.on(q, "char up", h[0], 1, s, 0.45); q.moveAfter(p); return g;
};
