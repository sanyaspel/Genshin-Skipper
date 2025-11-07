# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['dialog_skipper_v3.py'],
    pathex=[],
    binaries=[],
    datas=[('genshin impact logo (pink diluc version).ico', '.'), ('Find_Done.mp3', '.'), ('find_kalib.mp3', '.'), ('first_Enabled.mp3', '.'), ('genshin_dialog_icons.png', '.'), ('two_disabled.mp3', '.'), ('1.png', '.'), ('2.png', '.'), ('3.png', '.'), ('4.png', '.'), ('5.png', '.'), ('6.png', '.'), ('ButtonNotSkipp.png', '.')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='GenshinSkipper',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    uac_admin=True,
    icon=['genshin impact logo (pink diluc version).ico'],
)
