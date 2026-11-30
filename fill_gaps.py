#!/usr/bin/env python3
"""
fill_gaps.py - a magyar csatornák közül azoknak, amelyekhez nem jött műsor,
ad egy "Nincs műsorinformáció" blokkot, hogy az alkalmazás ne párosítson hozzájuk
másik csatorna műsorát.

Használat:  python3 fill_gaps.py guide.xml guide.xml.gz [playlist.m3u]
"""
import gzip
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

src, dst = sys.argv[1], sys.argv[2]
playlist = sys.argv[3] if len(sys.argv) > 3 else "playlist.m3u"

# 1) a lejátszólista magyar csatornái (tvg-id + név)
wanted = {}
with open(playlist, encoding="utf-8") as f:
    for line in f:
        if line.startswith("#EXTINF") and 'group-title="Hungary"' in line:
            m = re.search(r'tvg-id="([^"]*)"', line)
            if m and m.group(1):
                wanted[m.group(1)] = line.rstrip("\r\n").rsplit(",", 1)[-1].strip()

# 2) a guide beolvasása
tree = ET.parse(src)
root = tree.getroot()
have_channels = {c.get("id") for c in root.findall("channel")}
with_programmes = {p.get("channel") for p in root.findall("programme")}

missing = [(i, n) for i, n in wanted.items() if i not in with_programmes]
if not missing:
    print("Minden magyar csatornához van műsor.")
else:
    # 3) hiányzó csatornák + átmeneti blokkok (UTC, 3 nap, 6 órás darabokban)
    first_prog = next((k for k, e in enumerate(root) if e.tag == "programme"), len(root))
    start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
    fmt = "%Y%m%d%H%M%S +0000"
    pos = first_prog
    for cid, name in missing:
        if cid not in have_channels:
            ch = ET.Element("channel", id=cid)
            ET.SubElement(ch, "display-name").text = name
            root.insert(pos, ch)
            pos += 1
    for cid, name in missing:
        for k in range(16):  # 4 nap
            a = start + timedelta(hours=6 * k)
            b = a + timedelta(hours=6)
            p = ET.SubElement(root, "programme", start=a.strftime(fmt), stop=b.strftime(fmt), channel=cid)
            ET.SubElement(p, "title", lang="hu").text = "Nincs műsorinformáció"
            ET.SubElement(p, "desc", lang="hu").text = "Ehhez a csatornához nincs elérhető műsorújság."
    print("Átmeneti blokk került ide:", ", ".join(n for _, n in missing))

data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
with gzip.open(dst, "wb") as g:
    g.write(data)
print("Kész:", dst)
