// plan.jsx — сборка ролика по готовым сценам (их считает tools/resolve.py). Слои сцены помечены, повторная сборка меняет только их.
RM.has = function (a, v) { for (var i = 0; i < a.length; i++) if (String(a[i]) === String(v)) return true; return false; };
// Без beginUndoGroup вокруг сборки: кнопки UmarbekScript открывают и закрывают свою группу отмены, наша остаётся сбитой, и после первого рендера AE перестаёт рисовать собранные слова
RM.build = function (plan, only) { return RM.make(plan, only); };
RM.make = function (plan, only) {
    var i, s, A, dy, out = [], t0 = new Date().getTime(), c = RM.init(plan.comp, { root: plan.root, dir: plan.dir, fonts: plan.fonts });
    RM.umarbek();
    if (plan.clear) { for (i = c.numLayers; i >= 1; i--) if (/^RM\|/.test(c.layer(i).comment)) { c.layer(i).locked = false; c.layer(i).remove(); } RM.sweep(); }
    for (i = 0; i < plan.scenes.length; i++) {
        s = plan.scenes[i]; if (only && only.length && !RM.has(only, s.id)) continue;
        RM.TAG = String(s.id); RM.clear(RM.TAG);
        if (!FX[s.fx] || !/^[a-z0-9]+$/.test(s.fx)) RM.err("сцена " + s.id + ": нет эффекта «" + s.fx + "». Список: effects/CATALOG.md");
        RM.LOG = [];
        if (s.move && !RM.MOVES[s.move]) RM.err("сцена " + s.id + ": нет движения «" + s.move + "». Есть: rise, letters, side, wave, drift");
        RM.MOVE = s.move || null; RM.MOVEN = [0, 0]; RM.FROM = s.from;
        A = null; dy = 0; try { if (s.look) FX.look(s); FX[s.fx](s); RM.MOVE = null; RM.layout(s); dy = RM.avoid(s); if (s.tail) FX.tail(s); if (s.emojiFile) FX.emoji(s); } catch (e) { RM.MOVE = null; RM.clear(RM.TAG); throw new Error("сцена " + s.id + " (" + s.fx + "): " + String(e.message || e).replace(/^RM: /, "") + (e.line ? " [" + String(e.fileName || "").replace(/^.*\//, "") + ":" + e.line + "]" : "")); }
        try { A = FX.area(RM.TAG); } catch (e2) {}
        out.push({ id: s.id, fx: s.fx, buttons: RM.LOG.slice(0), moved: Math.round(dy), area: A ? [Math.round(A.x), Math.round(A.y), Math.round(A.r), Math.round(A.b)] : null });
    }
    if (plan.entry !== undefined) RM.entry(plan.entry, plan.entryAt);
    if (plan.shade) RM.shade(plan.shade);
    RM.TAG = ""; RM.order(plan.scenes); i = RM.audit(); c.openInViewer();
    return { comp: c.name, font: RM.F.main.id, script: RM.F.script ? RM.F.script.ps : null, scenes: out, audit: i, ms: new Date().getTime() - t0 };
};
// Вход ролика из размытия: резкость, крупность и линза приходят за первую секунду. Слой корректирующий, лежит над всем, поэтому слова приближаются вместе с человеком
RM.entry = function (on, at) {
    var c = RM.comp, d = 1.034, l, p, a, e = [new KeyframeEase(0, 17)], z = [new KeyframeEase(0, 100)], x = [new KeyframeEase(0, 0.1)];
    function keys(p, v0, v1) { p.setValueAtTime(0, v0); p.setValueAtTime(d, v1); p.setTemporalEaseAtKey(1, e, x); p.setTemporalEaseAtKey(2, z, e); }
    function fx(id) { return l.property("ADBE Effect Parade").addProperty(id); }
    function get(id, n) { return l.property("ADBE Effect Parade").property(id).property(n); }
    RM.clear("entry"); if (!on) return null; RM.TAG = "entry"; a = at ? RM.pt(at[0], at[1]) : RM.pt(540, 800);
    l = c.layers.addSolid([1, 1, 1], "UR · вход", c.width, c.height, 1, c.duration); l.adjustmentLayer = true; RM.mark(l, "вход из размытия"); RM.trim(l, 0, RM.snap(d) + c.frameDuration);
    fx("ADBE Gaussian Blur 2"); get("ADBE Gaussian Blur 2", "ADBE Gaussian Blur 2-0003").setValue(1); keys(get("ADBE Gaussian Blur 2", "ADBE Gaussian Blur 2-0001"), 70 * RM.K, 0);
    fx("ADBE Geometry2"); get("ADBE Geometry2", "ADBE Geometry2-0001").setValue(a); get("ADBE Geometry2", "ADBE Geometry2-0002").setValue(a); get("ADBE Geometry2", "ADBE Geometry2-0011").setValue(1); keys(get("ADBE Geometry2", "ADBE Geometry2-0003"), 171, 100);
    try { fx("CC Lens"); keys(get("CC Lens", "CC Lens-0002"), 169, 500); } catch (q) {}
    l.moveToBeginning(); return l;
};
// Мягкая тень под текстом, когда съёмка светлая: темнеет плавно от подбородка вниз. Лежит над слоями человека и под всеми сценами.
// L = [{from, to, y — подбородок в макете 1080×1920, a — сила 0–1}]
RM.shade = function (L) {
    var c = RM.comp, i, j, l, m, s, y, src = null, F = 260 * RM.K, w = c.width, h = c.height, low = null, D = []; RM.clear("shade"); RM.TAG = "shade";
    for (i = 0; i < L.length; i++) {
        if (src) l = c.layers.add(src); else { l = c.layers.addSolid([0, 0, 0], "UR · тень", w, h, 1, c.duration); src = l.source; }
        RM.mark(l, "тень под текст"); RM.trim(l, L[i].from, L[i].to); y = RM.pt(0, L[i].y + 90)[1];
        m = l.property("ADBE Mask Parade").addProperty("ADBE Mask Atom"); s = new Shape(); s.vertices = [[-2 * F, y], [w + 2 * F, y], [w + 2 * F, h + 2 * F], [-2 * F, h + 2 * F]]; s.closed = true;
        m.property("ADBE Mask Shape").setValue(s); m.property("ADBE Mask Feather").setValue([F, F]); RM.P(l, "op").setValue(100 * L[i].a); D.push(l);
    }
    for (j = 1; j <= c.numLayers; j++) if (/^RM\|/.test(c.layer(j).comment) && c.layer(j).comment !== "RM|shade") low = c.layer(j);
    if (low) for (i = 0; i < D.length; i++) D[i].moveAfter(low);
    return D.length;
};
// Лицо главнее текста: слова сцены уходят под подбородок, а если снизу нет места — над голову. s.face = [x, y, ширина, высота] в макете 1080×1920
RM.avoid = function (s) {
    var A, f = s.face, need, top, dy = 0; if (!f || s.y !== undefined) return 0; A = FX.area(RM.TAG); if (!A) return 0;
    need = f[1] + f[3] + 48; if (A.y >= need || A.b <= f[1] || A.r < f[0] + 12 || A.x > f[0] + f[2] - 12) return 0;
    top = f[1] - 0.35 * f[3];                                                         // рамка лица начинается со лба, волосы выше
    if (A.b + need - A.y <= 1600) dy = need - A.y; else if (A.y - (A.b - top + 20) >= 230) dy = -(A.b - top + 20); else if (A.y - (A.b - f[1] + 40) >= 230) dy = -(A.b - f[1] + 40); else dy = Math.max(0, 1600 - A.b);
    if (Math.abs(dy) < 3) return 0;
    RM.nudge(RM.TAG, 0, dy);
    return dy;
};
// Вставки на весь кадр лежат под всеми остальными сценами, но над слоями человека
RM.order = function (S) {
    var c = RM.comp, i, j, L, id = {}; for (i = 0; i < S.length; i++) if (S[i].fx === "insert") id[S[i].id] = 1;
    L = []; for (i = 1; i <= c.numLayers; i++) if (/^RM\|/.test(c.layer(i).comment)) L.push(c.layer(i));
    for (i = L.length - 1; i >= 0; i--) if (id[L[i].comment.substr(3)] && !(L[i] instanceof TextLayer) && !L[i].nullLayer) { for (j = L.length - 1; j >= 0; j--) if (!id[L[j].comment.substr(3)]) { L[i].moveAfter(L[j]); break; } }
};
// Проверка собранного: чужие шрифты, ручные ключи на тексте, текст за краем
RM.audit = function () {
    var c = RM.comp, i, k, l, d, b, p, out = [], N = ["ADBE Position", "ADBE Scale", "ADBE Opacity", "ADBE Rotate Z"], x0 = RM.OX + 24 * RM.K, x1 = c.width - x0, y0 = RM.OY + 120 * RM.K, y1 = c.height - RM.OY - 300 * RM.K, A, ok;
    for (i = 1; i <= c.numLayers; i++) {
        l = c.layer(i); if (!(l instanceof TextLayer) || !l.enabled) continue; ok = /^RM\|/.test(l.comment);
        if (!ok) { if (l.name.indexOf("RM") === 0) out.push("слой «" + l.name + "» похож на наш, но поставлен руками: убери его и собери через эффект"); continue; }
        d = RM.doc(l); if (!RM.allowed(d.font)) out.push(l.name + ": чужой шрифт " + d.font);
        for (k = 0; k < N.length; k++) { p = RM.T(l).property(N[k]); if (p && p.numKeys && l.property("ADBE Effect Parade").numProperties === 0) out.push(l.name + ": ключи руками на тексте"); }
        A = RM.animators(l); for (k = 1; k <= A.numProperties; k++) if (!/^UmarbekScript/.test(A.property(k).name)) out.push(l.name + ": анимация не из UmarbekScript (" + A.property(k).name + ")");
        if (l.threeDLayer || (l.parent && l.parent.parent) || (l.parent && /\u0432\u0438\u0434$/.test(l.parent.name))) continue;
        try { b = RM.compBox(l, (l.inPoint + 2 * l.outPoint) / 3); if (b.x < x0 - 1 || b.x + b.w > x1 + 1) out.push(l.name + ": вылезает за край кадра по ширине"); if ((b.y < y0 || b.y + b.h > y1) && !/\u043F\u043E\u0434\u0441\u043A\u0430\u0437\u043A\u0430$/.test(l.name)) out.push(l.name + ": стоит слишком " + (b.y < y0 ? "высоко" : "низко") + ", его закроет интерфейс соцсети"); } catch (e) {}
    }
    return out;
};
RM.allowed = function (ps) { var i, s = String(ps).replace(/-.*$/, ""), O = ["SFProDisplay", "SFProText", "InterDisplay", "Inter", "HelveticaNeue", "Arial", "ArialMT"]; for (i = 0; i < RM.SCRIPTS.length; i++) if (RM.SCRIPTS[i].ps === ps) return true; return RM.has(O, s); };
