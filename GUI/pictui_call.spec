# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

root = Path(SPECPATH).resolve().parent
a = Analysis(
    [str(root / "GUI" / "pictui_call.py")],
    pathex=[str(root)],
    datas=[(str(root / "resources" / filename), "resources")
           for filename in ("maru25.png", "batsu25.png")],
    hiddenimports=["cv2"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [],
          name="PyLifegameGUI", console=False)
