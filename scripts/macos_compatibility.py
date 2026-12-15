import plistlib
from pathlib import Path


MINIMUM_MACOS_VERSION = "14.2.1"


def verify_macos_compatibility(bundle: Path) -> None:
    """Reject any bundled macOS executable, library or plugin with a newer OS target."""
    from macholib.MachO import MachO
    from macholib.mach_o import LC_BUILD_VERSION, LC_VERSION_MIN_MACOSX, PLATFORM_MACOS
    from macholib.util import iter_platform_files

    info = plistlib.loads((bundle / "Contents/Info.plist").read_bytes())
    if info.get("LSMinimumSystemVersion") != MINIMUM_MACOS_VERSION:
        raise RuntimeError(f"Info.plist의 최소 macOS 버전은 {MINIMUM_MACOS_VERSION}이어야 합니다.")

    major, minor, patch = map(int, MINIMUM_MACOS_VERSION.split("."))
    supported = (major << 16) | (minor << 8) | patch
    for path in sorted(iter_platform_files(bundle)):
        for header in MachO(path).headers:
            for command, details, _ in header.commands:
                if command.cmd == LC_BUILD_VERSION and details.platform == PLATFORM_MACOS:
                    required = details.minos
                elif command.cmd == LC_VERSION_MIN_MACOSX:
                    required = details.version
                else:
                    continue
                if required > supported:
                    version = f"{required >> 16}.{(required >> 8) & 255}.{required & 255}"
                    name = Path(path).relative_to(bundle)
                    raise RuntimeError(f"{name}: macOS {version} 이상 필요 (설치본 최소 버전 {MINIMUM_MACOS_VERSION})")
