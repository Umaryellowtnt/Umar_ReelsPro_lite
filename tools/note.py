#!/usr/bin/env python3
"""note.py — запомнить правку человека. Нейронка читает my-notes.md перед каждым роликом, чтобы не ошибаться дважды.

  python3 tools/note.py "мелкая строка налезает на лицо → ставить ниже, y 1180"
"""
import datetime, os, sys
import rm

if len(sys.argv) < 2: print(__doc__); sys.exit()
f = os.path.join(rm.ROOT, "my-notes.md"); new = not os.path.exists(f)
with open(f, "a", encoding="utf-8") as o:
    if new: o.write("# Мои правки\n\nЧитать перед каждым роликом. Они главнее всего остального.\n\n")
    o.write("- %s — %s\n" % (datetime.date.today().strftime("%d.%m.%Y"), " ".join(sys.argv[1:]).strip()))
print("записал в my-notes.md")
