# -*- mode: python ; coding: utf-8 -*-
a = Analysis(["main.py"], pathex=["."], binaries=[], datas=[("assets/studio.ico","assets")], hiddenimports=[],
             hookspath=[], hooksconfig={"matplotlib":{"backends":["QtAgg"]}},
             excludes=["tkinter","IPython","pytest","PyQt5","PyQt6","PySide2"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="StegoVision",
          debug=False, strip=False, upx=False, console=False, icon="assets/studio.ico")
