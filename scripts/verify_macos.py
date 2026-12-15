import argparse
import hashlib
import os
import platform
import plistlib
import subprocess
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

from ds_store import DSStore

from cleanfolder import __version__
from cleanfolder.core.settings import Settings, SettingsStore
from scripts.macos_compatibility import verify_macos_compatibility


def verify_startup(executable, directory, environment):
    with subprocess.Popen([str(executable)], cwd=directory, env=environment,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
        try:
            _, stderr = process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            process.terminate()
            try:
                _, stderr = process.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()
                raise RuntimeError(f"검증 후 앱을 종료하지 못했습니다: {executable}")
            assert b"Traceback" not in stderr and b"Symbol not found" not in stderr, stderr
        else:
            raise RuntimeError(f"앱이 초기화 중 종료되었습니다: {process.returncode}: {stderr!r}")


def verify(native_gui=False):
    if sys.platform != "darwin":
        raise SystemExit("macOS에서 검증해 주세요.")
    project = Path(__file__).resolve().parents[1]
    distribution = project / "dist/macos"
    architecture = "AppleSilicon" if platform.machine() == "arm64" else "Intel"
    name = f"CleanFolder-{__version__}-macOS-{architecture}"
    archive, image = distribution / f"{name}.zip", distribution / f"{name}.dmg"
    entries = (distribution / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
    checksums = {filename: digest for digest, filename in (line.split("  ", 1) for line in entries)}
    if len(entries) != 2 or checksums.keys() != {archive.name, image.name}:
        raise RuntimeError("SHA256SUMS.txt에 현재 DMG와 ZIP의 체크섬이 각각 하나씩 있어야 합니다.")
    for artifact in (archive, image):
        with artifact.open("rb") as stream:
            digest = hashlib.sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        actual = digest.hexdigest()
        if actual != checksums[artifact.name]:
            raise RuntimeError(f"체크섬이 일치하지 않습니다: {artifact.name}")
    environment = os.environ.copy()
    environment["PATH"] = "/usr/bin:/bin:/usr/sbin:/sbin"
    environment["QT_QPA_PLATFORM"] = "offscreen"
    for key in ("VIRTUAL_ENV", "CONDA_PREFIX", "PYTHONPATH", "PYTHONHOME", "QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH"):
        environment.pop(key, None)
    with tempfile.TemporaryDirectory(prefix="cleanfolder-verify-") as temporary:
        directory = Path(temporary).resolve()
        home = directory / "home"
        home.mkdir()
        environment["HOME"] = str(home)
        settings = Settings()
        SettingsStore(home / "Library/Application Support/CleanFolder").save(replace(
            settings, theme="dark", folder_names=dict(settings.folder_names, PDF="Documents"),
        ))
        subprocess.run(["/usr/bin/ditto", "-x", "-k", str(archive), str(directory)], check=True)
        bundle = directory / "CleanFolder.app"
        verify_macos_compatibility(bundle)
        information = plistlib.loads((bundle / "Contents/Info.plist").read_bytes())
        assert information["CFBundleIdentifier"] == "com.onechamp965.cleanfolder"
        assert information["CFBundleShortVersionString"] == __version__
        assert list(bundle.rglob("libqcocoa.dylib"))
        assert list(bundle.rglob("libqoffscreen.dylib"))
        for name in ("QtPdf.framework", "QtQml.framework", "QtQuick.framework", "QtVirtualKeyboard.framework"):
            assert not list(bundle.rglob(name)), name
        for name in ("app-icon.png", "checkmark.svg"):
            assert (bundle / "Contents/Resources/cleanfolder/assets" / name).is_file()
        for path in bundle.rglob("*"):
            if path.is_symlink():
                assert path.resolve().is_relative_to(bundle.resolve()), str(path)
        subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(bundle)], check=True)
        folder = directory / "Downloads"
        folder.mkdir()
        (folder / "보고서.pdf").write_text("document", encoding="utf-8")
        (folder / "회의록.hwp").write_text("hangul", encoding="utf-8")
        (folder / "기획서.hwpx").write_text("hangul xml", encoding="utf-8")
        executable = bundle / "Contents/MacOS/CleanFolder"
        preview = subprocess.run([str(executable), "--preview", str(folder)], cwd=directory,
                                 env=environment, capture_output=True, timeout=30)
        assert preview.returncode == 0, preview.stderr
        assert "Documents/보고서.pdf" in preview.stdout.decode("utf-8"), preview.stdout
        assert "Hangul/회의록.hwp" in preview.stdout.decode("utf-8"), preview.stdout
        assert "Hangul/기획서.hwpx" in preview.stdout.decode("utf-8"), preview.stdout
        assert (folder / "보고서.pdf").read_text(encoding="utf-8") == "document"
        assert (folder / "회의록.hwp").read_text(encoding="utf-8") == "hangul"
        assert (folder / "기획서.hwpx").read_text(encoding="utf-8") == "hangul xml"
        verify_startup(executable, directory, environment)
        subprocess.run(["/usr/bin/hdiutil", "verify", str(image)], check=True, stdout=subprocess.DEVNULL)
        mount = directory / "mounted"
        mount.mkdir()
        subprocess.run(["/usr/bin/hdiutil", "attach", "-readonly", "-nobrowse", "-mountpoint", str(mount), str(image)],
                       check=True, stdout=subprocess.DEVNULL)
        installed = directory / "Installed" / "CleanFolder.app"
        installed.parent.mkdir()
        try:
            assert (mount / "Applications").is_symlink()
            assert os.readlink(mount / "Applications") == "/Applications"
            assert (mount / ".background.tiff").is_file()
            subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(mount / "CleanFolder.app")], check=True)
            subprocess.run(["/usr/bin/ditto", str(mount / "CleanFolder.app"), str(installed)], check=True)
            with DSStore.open(str(mount / ".DS_Store"), "r") as store:
                assert store["CleanFolder.app"]["Iloc"] == (190, 220)
                assert store["Applications"]["Iloc"] == (490, 220)
        finally:
            subprocess.run(["/usr/bin/hdiutil", "detach", str(mount)], check=True, stdout=subprocess.DEVNULL)
        verify_macos_compatibility(installed)
        if native_gui:
            environment["QT_QPA_PLATFORM"] = "cocoa"
        verify_startup(installed / "Contents/MacOS/CleanFolder", directory, environment)
    print("검증 완료: 최소 macOS 버전, 체크섬, 앱 서명, 한글 파일 미리보기, ZIP·DMG에서 복사한 앱 실행")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CleanFolder macOS 설치본 검증")
    parser.add_argument("--native-gui", action="store_true", help="DMG에서 복사한 앱을 Cocoa 화면으로 실행")
    verify(native_gui=parser.parse_args().native_gui)
