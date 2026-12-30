// vary.jsx — движение и место сцены. Поле move раздаёт tools/vary.py. Нет поля — слова двигаются, как на образце.
// Движение («почерк») сцены — поле move. Нет поля — слова двигаются, как на образце. Раздаёт движения tools/vary.py.
// big — чем появляются крупные слова, small — мелкие строки. slide — слово ещё и доезжает на место
RM.MOVES = {
    rise: { big: ["word up"], small: ["word up"] },
    letters: { big: ["char up"], small: ["1by1"], slide: [75, 0] },
    side: { big: ["word left"], small: ["word right"] },
    wave: { big: ["char left"], small: ["char up"] },
    drift: { big: ["1by1"], small: ["word left"], slide: [0, 64] }
};
RM.MOVE = null; RM.MOVEN = [0, 0]; RM.FROM = 0;
// Кнопка из почерка сцены вместо кнопки с образца. Рукописное слово остаётся как есть: ему идёт только «буквы сбоку»
RM.moved = function (l, name, dur) {
    var M = RM.MOVES[RM.MOVE], keep = RM.MOVE, big = RM.size(l) >= 88, k = big ? 0 : 1, L = big ? M.big : M.small, b, d, room = l.outPoint - l.inPoint;
    if (RM.F.script && RM.doc(l).font === RM.F.script.ps) b = name; else b = L[RM.MOVEN[k]++ % L.length];
    d = Math.max(dur, Math.min(big ? 1.1 : 0.95, room * 0.55));                       // размеренно: слово встаёт около секунды, если хватает места
    RM.MOVE = null;
    try {
        if (/bounce/.test(b)) { RM.center(l); RM.press(l, b, 0.42); }
        else { RM.press(l, b, d); if (big) { if (M.slide) RM.slide(l, M.slide[0], M.slide[1], d); } }
    } finally { RM.MOVE = keep; }
    return l;
};
// Слово доезжает на место: трогается вместе с буквами и долго тормозит. Выражением, а не ключами: место слова остаётся обычным числом
RM.slide = function (l, dx, dy, dur) {
    var k = l.parent ? 1 : RM.K;
    RM.P(l, "pos").expression = "k = Math.pow(1 - clamp((time - inPoint) / " + dur.toFixed(3) + ", 0, 1), 3); d = [" + (dx * k).toFixed(1) + " * k, " + (dy * k).toFixed(1) + " * k]; value + (value.length > 2 ? [d[0], d[1], 0] : d);"; return l;
};
// Сдвинуть всю сцену (dx, dy в макете 1080×1920) вместе с градиентами
RM.nudge = function (tag, dx, dy) {
    var c = RM.comp, i, j, l, p, v, e, q, N = ["ADBE Ramp-0001", "ADBE Ramp-0003"];
    for (i = 1; i <= c.numLayers; i++) {
        l = c.layer(i); if (l.comment !== "RM|" + tag) continue;
        if (l.nullLayer && !l.parent) { p = RM.P(l, "pos"); if (p.numKeys) for (j = 1; j <= p.numKeys; j++) { v = p.keyValue(j); v[0] += dx * RM.K; v[1] += dy * RM.K; p.setValueAtKey(j, v); } else { v = p.valueAtTime(l.inPoint, true); v[0] += dx * RM.K; v[1] += dy * RM.K; p.setValue(v); } }
        e = l instanceof TextLayer ? l.property("ADBE Effect Parade").property("ADBE Ramp") : null; if (e) for (j = 0; j < 2; j++) { q = e.property(N[j]); v = q.value; q.setValue([v[0] + dx * RM.K, v[1] + dy * RM.K]); }     // градиент живёт в пикселях композиции
    }
};
// Место сцены: side — left | right | center, level — low | high (над головой, если там есть место)
RM.layout = function (s) {
    if (!s.side && !s.level) return; var A = FX.area(RM.TAG), dx = 0, dy = 0, f = s.face, top; if (!A) return;
    if (s.side === "left") dx = 84 - A.x; else if (s.side === "right") dx = 984 - A.r;
    if ((s.side === "left" && dx > 0) || (s.side === "right" && dx < 0)) dx = 0;       // слова и так шире: не двигаем
    if (s.level === "low") dy = Math.max(0, Math.min(130, 1500 - A.b));
    if (s.level === "high" && f) { top = f[1] - 0.35 * f[3] - 24; if (top - (A.b - A.y) >= 210) dy = top - A.b; }
    if (Math.abs(dx) > 3 || Math.abs(dy) > 3) RM.nudge(RM.TAG, dx, dy);
};
