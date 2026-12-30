#!/usr/bin/env python3
"""ae.py — нейронка управляет открытым After Effects напрямую, без серверов и плагинов.

  ae.py ping                          версия AE, открытый проект, разрешена ли запись файлов
  ae.py run  файл.jsx                 выполнить JSX-файл, вернуть ответ или ошибку со строкой
  ae.py eval "app.project.numItems"   выполнить строчку
  ae.py comps                         список композиций
  ae.py frame  "Комп" 3.5 кадр.png    кадр композиции (секунды)
  ae.py frames "Комп" папка 0 1.5 3   несколько кадров
  ae.py save [новый_путь.aep]         сохранить проект (только если человек разрешил)
  ae.py render "Комп" ролик.mp4       рендер H.264 (только по просьбе человека)

Mac: команда уходит процессу After Effects по его номеру. Windows: через AfterFX.exe -r (на Windows не проверено).
Открыто два After Effects — укажи нужный: AE_PID=номер python3 tools/ae.py ping
"""
import rm
import glob, json, os, subprocess, sys, tempfile, time, uuid

TMP = os.path.join(tempfile.gettempdir(), "reels-ae"); os.makedirs(TMP, exist_ok=True)
jstr = lambda s: json.dumps(s, ensure_ascii=True)

SEND = r"""
ObjC.import('Foundation'); ObjC.import('AppKit');
function code(s) { var n = 0; for (var i = 0; i < 4; i++) n = (n * 256 + s.charCodeAt(i)) >>> 0; return n; }
function run(argv) {
  var t = $.NSAppleEventDescriptor.descriptorWithProcessIdentifier(parseInt(argv[0]));
  var ev = $.NSAppleEventDescriptor.appleEventWithEventClassEventIDTargetDescriptorReturnIDTransactionID(code('misc'), code('dosc'), t, -1, 0);
  ev.setParamDescriptorForKeyword($.NSAppleEventDescriptor.descriptorWithString(argv[1]), code('----'));
  var err = $(); var r = ev.sendEventWithOptionsTimeoutError(3, parseFloat(argv[2]), err);
  if (err.js !== undefined && !err.isNil()) return 'ERR ' + err.code + ' ' + ObjC.unwrap(err.localizedDescription);
  return 'OK';
}
"""

HARNESS = r"""
(function(){
  var __out = new File(%(out)s); __out.encoding = "UTF-8";
  function __ser(v, d){ d = d || 0; if (d > 8) return '"…"';
    if (v === null || v === undefined) return "null";
    var t = typeof v;
    if (t === "number") return isFinite(v) ? String(v) : "null";
    if (t === "boolean") return v ? "true" : "false";
    if (t === "string") { var s = ""; for (var i=0;i<v.length;i++){ var c=v.charCodeAt(i);
        if (c==34) s+='\\"'; else if (c==92) s+='\\\\'; else if (c<32) s+='\\u'+('000'+c.toString(16)).slice(-4); else s+=v.charAt(i);} return '"'+s+'"'; }
    if (v instanceof Array) { var a=[]; for (var j=0;j<v.length;j++) a.push(__ser(v[j], d+1)); return "["+a.join(",")+"]"; }
    if (t === "object") { if (v.reflect && v.name !== undefined && v.typeName) return __ser(String(v.typeName)+": "+v.name);
        var p=[]; for (var k in v) { try { if (typeof v[k] !== "function") p.push(__ser(k)+":"+__ser(v[k], d+1)); } catch(e){} } return "{"+p.join(",")+"}"; }
    return __ser(String(v));
  }
  var __r, __bad = null, __log = [], __g = $.global;
  if (__g.__rmHold) { try { app.onError = __g.__rmHold.was || null; } catch (x) {} __log = __g.__rmHold.log; __g.__rmHold = null; }   // сообщения, пришедшие после прошлой команды
  var __was = app.onError; app.onError = function (m, k) { if (String(k) !== "PROGRESS") __log.push(String(k) + ": " + String(m)); };                                                       // ошибки и предупреждения — в ответ, а не в окно, которое остановит работу
  app.beginSuppressDialogs();
  try { __r = $.evalFile(new File(%(target)s)); } catch (e) { __bad = e; }
  try { app.endSuppressDialogs(false); } catch (x) {}
  if (%(hold)s) __g.__rmHold = { was: __was, log: __log }; else { try { app.onError = __was || null; } catch (x) {} }
  __out.open("w");
  if (__bad) __out.write('{"ok":false,"error":' + __ser(String(__bad)) + ',"line":' + (__bad.line||0) + ',"file":' + __ser(String(__bad.fileName||"")) + ',"log":' + __ser(__log) + '}');
  else __out.write('{"ok":true,"result":' + __ser(__r) + ',"log":' + __ser(__log) + '}');
  __out.close();
})();
"""


def pids():
    """[(номер процесса, имя программы)] всех запущенных After Effects"""
    out = []
    for l in subprocess.run(["ps", "-axo", "pid=,comm="], stdout=subprocess.PIPE).stdout.decode("utf-8", "replace").splitlines():
        p, _, c = l.strip().partition(" ")
        if c.strip().endswith("/Contents/MacOS/After Effects"): out.append((int(p), c.split("/Contents/")[0].split("/")[-1].replace(".app", "")))
    return out


def ae_exe():
    c = sorted(glob.glob(r"C:\Program Files\Adobe\Adobe After Effects *\Support Files\AfterFX.exe"))
    return os.environ.get("AE_APP") or (c[-1] if c else None)


def target():
    if rm.WIN:
        e = ae_exe()
        return e or rm.die("After Effects не найден. Укажи путь: set AE_APP=...\\AfterFX.exe")
    P = pids()
    if os.environ.get("AE_PID"): return int(os.environ["AE_PID"])
    if not P: rm.die("After Effects не запущен. Попроси человека открыть After Effects и его проект, потом повтори.")
    if len(P) > 1: rm.die("открыто несколько After Effects: %s. Попроси закрыть лишний или укажи номер: AE_PID=%d" % (", ".join("%d (%s)" % p for p in P), P[0][0]))
    return P[0][0]


HOWTO_1743 = ("Mac не пускает программу к After Effects. Это включает только человек:\n"
              "  Системные настройки → Конфиденциальность и безопасность → Автоматизация → программа, где запущена нейронка → включить After Effects.\n"
              "  Если её нет в списке, запусти команду ещё раз и нажми «Разрешить» в окне, которое появится.")


STUCK = ("After Effects ждёт человека: в нём открыто окно с сообщением или вопросом, и команда стоит.\n"
         "  Попроси: «Открой After Effects, прочитай мне текст в окне и закрой его». Потом повтори команду.")


def cpu(pid):
    """сколько секунд процессора уже потратил After Effects (Mac); None — не узнать"""
    t = subprocess.run(["ps", "-o", "time=", "-p", str(pid)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.decode().strip()
    try: return sum(float(x) * 60 ** i for i, x in enumerate(reversed(t.replace("-", ":").split(":"))))
    except ValueError: return None


def born(pid):
    """когда запущен процесс (Mac), строкой; пусто — такого процесса нет"""
    return subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.decode("utf-8", "replace").strip()


def queue(t, out):
    """занять очередь. Вторая команда поверх незаконченной открывает в After Effects окно ошибки, и он встаёт до нажатия человеком"""
    lock = os.path.join(TMP, "busy-%s.json" % ("win" if rm.WIN else t)); me = {"out": out, "me": os.getpid(), "ae": "" if rm.WIN else born(t)}; t0, H, said = time.time(), [], False
    while True:
        try:
            f = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(f, json.dumps(me).encode()); os.close(f); return lock
        except FileExistsError: pass
        try: L = json.load(open(lock))
        except (OSError, ValueError): time.sleep(0.2); L = None
        if L is None:
            if time.time() - t0 > 3: L = {}                                                                 # пустой или битый файл очереди
            else: continue
        over = not L or os.path.exists(L["out"]) and os.path.getsize(L["out"]) or (not rm.WIN and L["ae"] != me["ae"]) or time.time() - os.path.getmtime(lock) > 14400 if os.path.exists(lock) else True
        if over:
            time.sleep(0.3)                                                                                 # хозяин ещё может сам дочитать ответ
            try:
                if not L or json.load(open(lock)) == L: os.remove(lock)
            except (OSError, ValueError): pass
            continue
        if not said and time.time() - t0 > 2: said = True; print("After Effects ещё делает прошлую команду, жду…", flush=True)
        time.sleep(0.4)
        if not rm.WIN and (not H or time.time() - H[-1][0] > 5):
            H.append((time.time(), cpu(t) or 0)); H = [h for h in H if H[-1][0] - h[0] <= 65]
            if H[-1][0] - H[0][0] >= 55 and H[-1][1] - H[0][1] < 0.45 * (H[-1][0] - H[0][0]):               # прошлая команда не движется: либо не дошла, либо открыто окно
                try: os.remove(lock)
                except OSError: pass


def run_code(code, timeout=1800, hold=False, tick=None):
    """выполнить JSX-код; ответ — словарь {ok, result, log} или {ok: False, error, line, log}
    hold — ловить сообщения и после команды, до следующей (кадры дорисовываются позже); tick(секунды) — вызывать, пока ждём"""
    n = uuid.uuid4().hex; src, out, wrap = [os.path.join(TMP, n + e) for e in (".jsx", ".json", ".wrap.jsx")]
    open(src, "wb").write(b"\xef\xbb\xbf" + code.encode("utf-8")); open(wrap, "wb").write(b"\xef\xbb\xbf" + (HARNESS % dict(out=jstr(out), target=jstr(src), hold="true" if hold else "false")).encode("utf-8"))
    t = target(); lock = queue(t, out); msg, t0 = "", time.time(); done = lambda: os.path.exists(out) and os.path.getsize(out)
    p = subprocess.Popen([t, "-r", wrap] if rm.WIN else ["osascript", "-l", "JavaScript", "-e", SEND, str(t), '$.evalFile(new File(%s));' % jstr(wrap), str(timeout)], **({} if rm.WIN else dict(stdout=subprocess.PIPE, stderr=subprocess.STDOUT)))
    H, end, said, free = [], t0 + timeout, False, lambda: os.path.exists(lock) and os.remove(lock)
    while time.time() < end and not done():
        time.sleep(0.05 if time.time() - t0 < 3 else 0.25); w = time.time() - t0
        if tick: tick(w)
        if rm.WIN:
            if w > 120 and not said and not tick: said = True; print("жду After Effects уже 2 минуты. Если долго, попроси человека посмотреть, нет ли в нём окна с вопросом", flush=True)
            continue
        if p.poll() is not None and not said:                                                              # osascript вернулся: ответ вот-вот ляжет в файл
            said, msg = True, p.stdout.read().decode("utf-8", "replace").strip()
            if "-1743" in msg: free(); rm.die(HOWTO_1743)
            end = min(end, time.time() + (2 if "ERR" in msg else 8))
        if not H or time.time() - H[-1][0] > 5:
            H.append((time.time(), cpu(t))); H = [h for h in H if H[-1][0] - h[0] <= 65]
            if H[-1][1] is None: free(); rm.die("After Effects закрылся посреди работы. Попроси человека открыть его и проект, потом повтори команду")
            if H[-1][0] - H[0][0] >= 55 and H[-1][1] - H[0][1] < 0.45 * (H[-1][0] - H[0][0]): rm.die(STUCK)   # очередь остаётся занятой: команда в After Effects не закончена
    if not done():
        if "ERR" in msg: free()
        return {"ok": False, "error": "After Effects не ответил (%s). Обычно там открыто окно с вопросом: попроси человека закрыть его и повтори" % (msg or "тишина")}
    time.sleep(0.05); r = json.load(open(out, encoding="utf-8")); free()
    for f in (src, out, wrap):
        try: os.remove(f)
        except OSError: pass
    return r


def need(r):
    L = []
    for x in r.get("log") or []:
        x = " ".join(str(x).split(": ", 1)[-1].replace("After Effects warning:", "").replace("After Effects error:", "").split())
        if x and x not in L: L.append(x)
    for x in L[:6]: print("After Effects предупреждает: " + x, flush=True)
    if not r.get("ok"):
        if "estart After Effects" in str(r.get("error")): rm.die(TIRED % "не смог отрендерить")
        e = str(r.get("error")); own = e.startswith("Error: ") and "After Effects error" not in e      # наше понятное сообщение: номер строки не нужен
        rm.die("After Effects: " + (e[7:] if own else e + (" (строка %s)" % r["line"] if r.get("line") else "")))
    return r.get("result")
def js(code, **k): return need(run_code(code, **k))


LIB = " ".join("$.evalFile(new File(%s));" % jstr(os.path.join(rm.ROOT, "ae", f)) for f in ("core.jsx", "effects.jsx", "vary.jsx", "plan.jsx"))
FIND = """function __comp(n){ var i, it, a = app.project.activeItem; if (n === null) { if (a instanceof CompItem) return a; throw new Error("в нём не открыта ни одна композиция. Открой двойным щелчком ту, где лежит ролик. Проекта ещё нет, есть только видео — python3 tools/new.py имя --style calm --video файл.mp4"); }
  for (i = 1; i <= app.project.numItems; i++) { it = app.project.item(i); if (it instanceof CompItem && (it.name === n || String(it.id) === String(n))) return it; } throw new Error("нет композиции «" + n + "»"); }
"""


TIRED = "After Effects %s, хотя слои на месте. Так бывает, когда он долго работает. Сохрани проект, закрой и открой After Effects, потом повтори команду"


def blank(p):
    """на картинке один ровный фон, ни одной буквы"""
    import numpy as np
    from PIL import Image
    m = np.asarray(Image.open(p).convert("RGB").resize((216, 384))).astype(int); return float((abs(m - np.median(m.reshape(-1, 3), 0)).max(2) > 24).mean()) < 0.001


def alive(soft=False):
    """рисует ли After Effects текст: изредка после рендера он отдаёт пустой фон или ничего. Проверяем на крошечной композиции и убираем её. soft — не останавливаться, а ответить да или нет"""
    p = os.path.join(TMP, "alive-%s.png" % uuid.uuid4().hex[:8]); n = "UR · проверка кадра"
    js("""(function(){ app.beginUndoGroup("Umar_ReelsPro_lite"); var c = app.project.items.addComp(%s, 270, 480, 1, 1, 30), l = c.layers.addText("ABC"), D = l.property("ADBE Text Properties").property("ADBE Text Document"), d = D.value;
      c.bgColor = [0, 0, 0]; d.fontSize = 90; d.applyFill = true; d.fillColor = [1, 1, 1]; D.setValue(d); l.property("ADBE Transform Group").property("ADBE Position").setValue([40, 240]); l.property("ADBE Effect Parade").addProperty("ADBE Gaussian Blur 2"); app.endUndoGroup(); return 1; })();""" % jstr(n))
    try: shots(n, [(0.5, p)], plain=True); return True
    except SystemExit:
        if not soft: raise
        return False
    finally: js("""(function(){ var i, it; app.beginUndoGroup("Umar_ReelsPro_lite"); for (i = app.project.numItems; i >= 1; i--) { it = app.project.item(i); if (it instanceof CompItem && it.name === %s) it.remove(); } app.endUndoGroup(); return 1; })();""" % jstr(n)); os.path.exists(p) and os.remove(p)


def idle(pid, H):
    """20 секунд почти не трогает процессор: кадр он не рисует и уже не нарисует (Mac)"""
    H.append((time.time(), cpu(pid) or 0)); H[:] = [h for h in H if H[-1][0] - h[0] <= 30]
    return H[-1][0] - H[0][0] >= 20 and H[-1][1] - H[0][1] < 0.45 * (H[-1][0] - H[0][0])


def whole(p):
    """дописан ли PNG до конца: у целого файла в хвосте стоит IEND"""
    try:
        with open(p, "rb") as f: f.seek(-12, 2); return b"IEND" in f.read()
    except (OSError, ValueError): return False


def shots(comp, pairs, res=1, plain=False):
    """кадры композиции: pairs = [(секунда, путь.png)]; plain — фон ровный, на последнем кадре обязаны быть буквы"""
    for t, p in pairs:
        os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
        if os.path.exists(p): os.remove(p)
    code = FIND + "(function(){ var c = __comp(%s), k = c.resolutionFactor; c.resolutionFactor = [%d, %d];" % (jstr(comp), res, res)
    for t, p in pairs: code += " c.saveFrameToPng(%.5f, new File(%s));" % (t, jstr(os.path.abspath(p)))
    js(code + " c.resolutionFactor = k; return 1; })();", hold=True); t0, pid = time.time(), None if rm.WIN else target()
    for n, (t, p) in enumerate(pairs):                                                # AE дописывает файл позже: ждём, пока перестанет расти
        last, H = -1, []
        if time.time() - t0 > 25: t0 = time.time(); print("  снимаю кадры: %d из %d" % (n, len(pairs)), flush=True)
        for _ in range(1500):
            s = os.path.getsize(p) if os.path.exists(p) else 0
            if s and s == last and whole(p): break
            if pid and not s and (not H or time.time() - H[-1][0] > 4) and idle(pid, H): break
            last = s; time.sleep(0.12)
        if not os.path.exists(p): rm.die(TIRED % ("не отдал кадр %.2f с" % t))
    if plain and blank(pairs[-1][1]):
        if plain >= 4: rm.die(TIRED % "отдаёт пустые кадры")
        js("app.purge(PurgeTarget.IMAGE_CACHES); 1"); time.sleep(3 * int(plain)); return shots(comp, pairs, res, int(plain) + 1)   # пустой кадр запоминается в кэше: без очистки повтор вернёт его же
    js("1"); return [p for t, p in pairs]                                                # забрать сообщения, которые пришли, пока кадры рисовались


def rest():
    """увести After Effects с тяжёлой композиции: иначе он в простое забивает диск кэшем"""
    run_code("(function(){ var i, c = null; for (i = 1; i <= app.project.numItems; i++) if (app.project.item(i).name === 'UR · пауза') c = app.project.item(i); if (!c) c = app.project.items.addComp('UR · пауза', 16, 16, 1, 0.1, 10); var v = c.openInViewer(); try { v.setActive(); } catch (e) {} return 1; })();")


def main(a):
    if not a or a[0] in ("-h", "--help", "help"): print(__doc__); return
    cmd = a[0]
    if cmd == "ping":
        print(json.dumps(js("""({ae: app.version, project: app.project.file ? app.project.file.fsName : null, unsaved: app.project.dirty, active: app.project.activeItem ? app.project.activeItem.name : null,
            canWrite: app.preferences.getPrefAsLong("Main Pref Section","Pref_SCRIPTING_FILE_NETWORK_SECURITY") == 1})"""), ensure_ascii=False, indent=1))
    elif cmd in ("run", "eval"):
        r = run_code(open(a[1], encoding="utf-8-sig").read() if cmd == "run" else a[1]); print(json.dumps(r, ensure_ascii=False, indent=1 if cmd == "run" else None))
        if not r.get("ok"): sys.exit(1)
    elif cmd == "comps":
        for r in js("(function(){ var o=[],i,c; for(i=1;i<=app.project.numItems;i++){ c=app.project.item(i); if(c instanceof CompItem) o.push([c.name,c.width+'x'+c.height,Math.round(c.frameRate*100)/100+' к/с',Math.round(c.duration*100)/100+' с',c.numLayers+' слоёв']); } return o; })();"): print(" · ".join(map(str, r)))
    elif cmd == "frame": print(shots(a[1], [(float(a[2]), a[3])])[0])
    elif cmd == "frames": print("\n".join(shots(a[1], [(float(t), os.path.join(a[2], "f_%07.2f.png" % float(t))) for t in a[3:]])))
    elif cmd == "save":
        print(js("app.project.save(new File(%s)); app.project.file.fsName;" % jstr(os.path.abspath(a[1])) if len(a) > 1 else "if (!app.project.file) throw new Error('проект ещё ни разу не сохраняли: попроси человека нажать Cmd+S'); app.project.save(); app.project.file.fsName;"))
    elif cmd == "render":
        out = os.path.abspath(a[2])
        if os.path.exists(out): rm.die("файл уже есть, не перезаписываю: " + out)
        last = [0]
        def tick(w):
            if w - last[0] >= 20: last[0] = w; print("  рендер идёт %d с, в файле %.0f МБ" % (w, os.path.getsize(out) / 1e6 if os.path.exists(out) else 0), flush=True)
        print(js(FIND + """(function(){ var c = __comp(%s), q = app.project.renderQueue, i, it, om, n, w, used = "как настроено", want = ["H.264 - Match Render Settings - 40 Mbps", "H.264 - Match Render Settings - 15 Mbps", "H.264"], off = [];
          for (i = 1; i <= q.numItems; i++) if (q.item(i).status === RQItemStatus.QUEUED) { q.item(i).render = false; off.push(i); }
          it = q.items.add(c); om = it.outputModule(1); search: for (w = 0; w < want.length; w++) for (n = 0; n < om.templates.length; n++) if (om.templates[n].indexOf(want[w]) === 0) { om.applyTemplate(om.templates[n]); used = om.templates[n]; break search; }
          om.file = new File(%s); q.render(); for (i = 0; i < off.length; i++) q.item(off[i]).render = true; return [used, om.file.fsName]; })();""" % (jstr(a[1]), jstr(out)), timeout=14400, tick=tick))
    else: rm.die("нет команды " + cmd + "\n" + __doc__)


if __name__ == "__main__": main(sys.argv[1:])
