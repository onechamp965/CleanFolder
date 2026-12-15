from pathlib import Path
import sys

from cleanfolder import __version__


project = Path(SPECPATH).parents[1]
sys.path.insert(0, str(project))
from scripts.bundle_policy import EXCLUDED_QT_MODULES
from scripts.macos_compatibility import MINIMUM_MACOS_VERSION

assets = project / "cleanfolder" / "assets"

analysis = Analysis(
    [str(project / "packaging" / "launcher.py")],
    pathex=[str(project)],
    datas=[(str(assets / name), "cleanfolder/assets") for name in ("app-icon.png", "checkmark.svg")],
    hookspath=[str(project / "packaging" / "hooks")],
    excludes=["PySide6." + module for module in EXCLUDED_QT_MODULES],
)
archive = PYZ(analysis.pure)
executable = EXE(
    archive,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="CleanFolder",
    console=False,
    strip=False,
    upx=False,
    argv_emulation=False,
)
collection = COLLECT(
    executable,
    analysis.binaries,
    analysis.datas,
    strip=False,
    upx=False,
    name="CleanFolder",
)
application = BUNDLE(
    collection,
    name="CleanFolder.app",
    icon=str(assets / "app-icon.icns"),
    bundle_identifier="com.onechamp965.cleanfolder",
    version=__version__,
    info_plist={
        "CFBundleDisplayName": "CleanFolder",
        "NSHighResolutionCapable": True,
        "LSApplicationCategoryType": "public.app-category.utilities",
        "LSMinimumSystemVersion": MINIMUM_MACOS_VERSION,
    },
)
