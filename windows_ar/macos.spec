from pathlib import Path

source = Path(SPECPATH)
analysis = Analysis(
    [str(source / "main.py")],
    pathex=[str(source)],
    datas=[(str(source / "assets" / "marker.png"), "assets")],
)

program = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="BirdFamily-AR",
    console=False,
)

bundle = COLLECT(
    program,
    analysis.binaries,
    analysis.datas,
    name="BirdFamily-AR",
)

app = BUNDLE(
    bundle,
    name="Bird Family.app",
    bundle_identifier="io.github.shubanck2006.birdfamily",
    version="0.3.0",
    info_plist={
        "CFBundleDisplayName": "Bird Family",
        "LSMinimumSystemVersion": "14.0",
        "NSCameraUsageDescription": (
            "Bird Family uses the camera to track the printed marker and place the course."
        ),
    },
)
