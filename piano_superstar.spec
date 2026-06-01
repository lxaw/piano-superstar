# -*- mode: python ; coding: utf-8 -*-
import os

block_cipher = None

# Path to chord assets (sibling piano/ directory)
CHORDS_SRC = os.path.join('..', 'piano', 'assets', 'chords')

a = Analysis(
    ['app.py'],
    pathex=[],
    binaries=[],
    datas=[
        (CHORDS_SRC, 'chords'),   # bundle all 84 chord folders
    ],
    hiddenimports=[
        'PIL._tkinter_finder',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter'],
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Piano Superstar',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,          # no terminal window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Piano Superstar',
)

app = BUNDLE(
    coll,
    name='Piano Superstar.app',
    icon=None,              # drop a .icns file here if you have one
    bundle_identifier='com.lxaw.piano-superstar',
    info_plist={
        'CFBundleName': 'Piano Superstar',
        'CFBundleDisplayName': 'Piano Superstar',
        'CFBundleShortVersionString': '1.0.0',
        'CFBundleVersion': '1',
        'NSHighResolutionCapable': True,
        'LSMinimumSystemVersion': '10.13.0',
        'NSRequiresAquaSystemAppearance': False,
    },
)
