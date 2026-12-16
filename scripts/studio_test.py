"""Dependency-free validation of generated public assets."""
from pathlib import Path
import json
import re
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
readme=(ROOT/"README.md").read_text(encoding="utf-8")
for path in re.findall(r'src="(assets/studio/[^"]+)"',readme):
    f=ROOT/path
    assert f.is_file(),path
    if f.suffix.lower() == ".gif":
        from PIL import Image
        with Image.open(f) as im:
            assert im.is_animated and im.n_frames > 60, path
            assert im.width == 800 and im.height == 400, path
        continue
    root=ET.parse(f).getroot()
    assert root.tag.endswith("svg"),path
    assert root.get("viewBox"),path
    assert not any(e.tag.endswith("script") for e in root.iter()),path
d=json.loads((ROOT/"docs/data.json").read_text(encoding="utf-8"))
assert isinstance(d["recent"],list)
for cal in [d.get("calendar"),*d.get("calendars",{}).values()]:
    if cal is not None:
        assert all(isinstance(n,int) and n>=0 for _,n in cal["days"])
        assert len({date for date,_ in cal["days"]})==len(cal["days"])
assert "nexus" not in readme.lower()
assert (ROOT/"docs/index.html").exists()
print("SVG, README, data and site source validated.")
