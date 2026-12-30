// panel.jsx — панель «Umar_ReelsPro_lite»: те же эффекты руками, без нейронки. Выбрал эффект, вписал слова, нажал «Поставить».
// Слова встают на маркеры композиции, если они есть в пределах сцены, иначе ровно по длине.
(function (host) {
    var here = new File($.fileName).parent, root = here.parent, i, f, E, K = [], ui = {}, L = ["core.jsx", "effects.jsx", "vary.jsx", "plan.jsx"];
    for (i = 0; i < L.length; i++) { f = new File(here.fsName + "/" + L[i]); if (f.exists) $.evalFile(f); }
    $.global.RM = RM; $.global.FX = FX; f = new File(root.fsName + "/effects/effects.json"); f.encoding = "UTF-8"; f.open("r"); E = eval("(" + f.read() + ")"); f.close();
    var STYLE = [["calm", "\u0421\u043F\u043E\u043A\u043E\u0439\u043D\u044B\u0439"], ["modern", "Дополнительные"]];
    var PRO = "https://t.me/saeedreelsbot?start=7244930198";
    function link(u) {                                                                 // открыть ссылку в браузере
        try { system.callSystem(/Windows/i.test($.os) ? "cmd.exe /c start \"\" \"" + u + "\"" : "open \"" + u + "\""); } catch (e) { prompt("Открой ссылку в браузере:", u); }
    }
    function comp() { var c = app.project.activeItem; if (!(c instanceof CompItem)) throw new Error("Открой композицию с роликом и поставь ползунок туда, где начинается сцена"); return c; }
    function scenes(c) { var o = {}, k; for (k = 1; k <= c.numLayers; k++) if (/^RM\|/.test(c.layer(k).comment)) o[c.layer(k).comment.substr(3)] = 1; return o; }
    function marks(c, a, b) { var m = c.markerProperty, o = [], k; for (k = 1; m && k <= m.numKeys; k++) if (m.keyTime(k) >= a - 0.001 && m.keyTime(k) < b) o.push(m.keyTime(k)); return o; }
    function guard(fn, name) { return function () { try { fn(); } catch (e) { alert(String(e.message || e).replace(/^RM: /, ""), "Umar_ReelsPro_lite"); } }; }
    function fill() { var st = STYLE[ui.style.selection.index][0], k, it; ui.fx.removeAll(); K = []; for (k in E) if (E.hasOwnProperty(k) && (E[k].style === st || E[k].style === "any") && k !== "subs") { it = ui.fx.add("item", E[k].name); K.push(k); } ui.fx.selection = 0; }
    function pick() {
        if (!ui.fx.selection) return; var e = E[K[ui.fx.selection.index]], s = "", j, x;
        for (j = 0; j < e.slots.length && j < 5; j++) { x = e.slots[j]; s += (j + 1) + ". " + x.name + ", \u0434\u043E " + x.max + (x.opt ? " (можно без неё)" : "") + "\n"; }
        ui.when.text = e.when; ui.slots.text = s; ui.words.text = (e.example && e.example.words ? e.example.words : []).join("\r").replace(/\n/g, " / ").replace(/\r/g, "\n"); ui.len.text = String(Math.max(2.4, e.min)); ui.file.enabled = !!(e.extra && e.extra.file); if (!ui.file.enabled) ui.path = null; ui.file.text = "Выбрать видео или фото"; ui.num.enabled = !!(e.extra && (e.extra.number || e.extra.value || e.extra.num));
    }
    function put() {
        var c = comp(), k = K[ui.fx.selection.index], e = E[k], a = c.time, d = parseFloat(String(ui.len.text).replace(",", ".")), w = [], raw = String(ui.words.text).split(/[\r\n]+/), j, m, s, n = 1, all = scenes(c), t;
        for (j = 0; j < raw.length; j++) if (raw[j].replace(/\s/g, "")) w.push(raw[j].replace(/^\s+|\s+$/g, "").replace(/\s+\/\s+/g, "\n"));
        if (!(d >= e.min - 0.05)) throw new Error("Этому эффекту нужно от " + e.min + " секунды");
        for (j = 0; j < w.length && j < e.slots.length; j++) if (w[j].length > e.slots[j].max) throw new Error("«" + w[j] + "» длиннее, чем помещается: до " + e.slots[j].max + " букв");
        while (all["m" + n]) n++; m = marks(c, a, a + d); s = { id: "m" + n, fx: k, from: a, to: Math.min(c.duration, a + d), words: w }; if (m.length >= w.length && w.length) s.hits = m.slice(0, w.length);
        if (e.extra && e.extra.file) { if (!ui.path && !e.fileopt) throw new Error("Выбери файл: видео или фото"); if (ui.path) s.file = ui.path; }
        t = String(ui.num.text).replace(/\s/g, ""); if (ui.num.enabled && t) { if (e.extra.value) s.value = parseFloat(t); else if (e.extra.number) s.number = t; else s.num = t; }
        t = parseFloat(ui.y.text); if (t > 0) s.y = t;
        RM.build({ comp: c.name, root: root.fsName, dir: root.fsName, scenes: [s] }); c.time = a;
    }
    function drop() { var c = comp(), k, l, t = null, S = c.selectedLayers; for (k = 0; k < S.length; k++) if (/^RM\|/.test(S[k].comment)) t = S[k].comment.substr(3); for (k = 1; t === null && k <= c.numLayers; k++) { l = c.layer(k); if (/^RM\|m/.test(l.comment) && l.inPoint <= c.time && l.outPoint > c.time && !l.nullLayer) t = l.comment.substr(3); } if (t === null) throw new Error("Поставь ползунок на сцену или выдели её слой"); RM.init(c, { root: root.fsName }); RM.clear(t); }
    var w = host instanceof Panel ? host : new Window("palette", "Umar_ReelsPro_lite", undefined, { resizeable: true }), g;
    w.orientation = "column"; w.alignChildren = ["fill", "top"]; w.spacing = 6; w.margins = 10;
    g = w.add("group"); g.alignChildren = ["left", "center"]; g.spacing = 6; ui.style = g.add("dropdownlist", undefined, [STYLE[0][1], STYLE[1][1]]); ui.style.alignment = ["fill", "center"];
    ui.pro = g.add("button", undefined, "Reels Pro"); ui.pro.preferredSize = [76, 22]; ui.pro.alignment = ["right", "center"]; ui.pro.helpTip = "Полная версия, 59 эффектов, — в закрытом канале Reels Pro. Откроется Telegram"; ui.fx = w.add("dropdownlist", undefined, []);
    ui.when = w.add("statictext", undefined, "", { multiline: true }); ui.when.preferredSize = [250, 34]; ui.slots = w.add("statictext", undefined, "", { multiline: true }); ui.slots.preferredSize = [250, 80];
    ui.words = w.add("edittext", undefined, "", { multiline: true, wantReturn: true }); ui.words.preferredSize = [250, 90]; ui.words.helpTip = "Каждое слово или кусок с новой строки. Перенос внутри куска: пробел, косая черта, пробел";
    g = w.add("group"); g.add("statictext", undefined, "Длина, с"); ui.len = g.add("edittext", undefined, "2.4"); ui.len.characters = 4; g.add("statictext", undefined, "Высота"); ui.y = g.add("edittext", undefined, ""); ui.y.characters = 5; ui.y.helpTip = "Пусто — как на образце. Больше число — ниже в кадре (0–1920)"; g.add("statictext", undefined, "Число"); ui.num = g.add("edittext", undefined, ""); ui.num.characters = 4; ui.num.helpTip = "Номер пункта, число в центре или счётчик";
    ui.file = w.add("button", undefined, "Выбрать видео или фото"); ui.go = w.add("button", undefined, "Поставить от ползунка"); g = w.add("group"); g.alignChildren = ["fill", "center"]; ui.see = g.add("button", undefined, "Образец"); ui.del = g.add("button", undefined, "Убрать сцену");
    ui.pro.onClick = function () { link(PRO); };
    ui.style.onChange = fill; ui.fx.onChange = pick; ui.file.onClick = function () { var x = File.openDialog("Видео или фото"); if (x) { ui.path = x.fsName; ui.file.text = decodeURI(x.name); } };
    ui.go.onClick = guard(put, "Umar_ReelsPro_lite: поставить"); ui.del.onClick = guard(drop, "Umar_ReelsPro_lite: убрать"); ui.see.onClick = function () { var x = new File(root.fsName + "/references/strips/" + K[ui.fx.selection.index] + ".jpg"); if (x.exists) x.execute(); else alert("Для этого эффекта образца нет"); };
    ui.style.selection = 0; fill(); pick(); w.layout.layout(true); w.onResizing = w.onResize = function () { this.layout.resize(); }; $.global.RM_UI = ui;
    if (w instanceof Window) { w.center(); w.show(); }
})($.global.RM_HOST);
