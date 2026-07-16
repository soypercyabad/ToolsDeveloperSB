# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files

babel_datas = collect_data_files('babel')

a = Analysis(
    ['src\\app.py'],
    pathex=[],
    binaries=[],
    datas=[('fursona.ico', '.'), ('.env', '.'), ('images', 'images'), ('fonts', 'fonts'), ('version.txt', '.'), ('CHANGELOG.md', '.'), ('config/servers.bin', 'config'), ('Secret_SB.MD', '.'), ('Secre_FFVV.MD', '.')] + babel_datas,
    hiddenimports=['boto3', 'botocore', 'jmespath', 's3transfer'],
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
    name='ToolsDeveloperSB',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='fursona.ico',
)
