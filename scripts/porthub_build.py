#!/usr/bin/env python3
"""PortHub's build of the Android APK: build_apk.py's, under its own package name, version code
and signing key, so it installs next to the original app and each release updates over the last.

Kept apart from build_apk.py so merging the original project's changes stays conflict-free.

Environment:
    PORTHUB_VERSION_CODE   the APK's version code (rising with every release)
    PORTHUB_KEYSTORE       a PKCS12 keystore with the key alias "porthub"
    PORTHUB_KEYSTORE_PASSWORD  its store and key password

Usage:
    python scripts/porthub_build.py   # -> build-android/torchlight-porthub.apk
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import android_sdk  # noqa: E402
import build_apk  # noqa: E402

PACKAGE = "io.github.greenswampdweller.rekindled.porthub"
LABEL = "Torchlight Rekindled (PortHub)"


def main() -> int:
    code = int(os.environ.get("PORTHUB_VERSION_CODE", "5"))
    android_sdk.PACKAGE = PACKAGE
    target = build_apk.TARGETS["game"]
    target["label"] = LABEL

    write_manifest = build_apk.write_manifest

    def with_version_code(t, out):
        manifest = write_manifest(t, out)
        text = re.sub(r'android:versionCode="\d+"', f'android:versionCode="{code}"',
                      manifest.read_text(encoding="utf-8"), count=1)
        manifest.write_text(text, encoding="utf-8")
        return manifest

    build_apk.write_manifest = with_version_code

    library = build_apk.build_library(target, clean=False)
    debug_signed = build_apk.package(target, library)

    final = debug_signed.with_name("torchlight-porthub.apk")
    keystore = os.environ.get("PORTHUB_KEYSTORE")
    if keystore:
        tools = android_sdk.build_tools()
        env = android_sdk.java_env()
        env["PORTHUB_PW"] = os.environ["PORTHUB_KEYSTORE_PASSWORD"]
        subprocess.run([str(tools / "apksigner.bat"), "sign", "--ks", keystore, "--ks-key-alias", "porthub",
                        "--ks-pass", "env:PORTHUB_PW", "--key-pass", "env:PORTHUB_PW",
                        "--out", str(final), str(debug_signed)], env=env, check=True)
        subprocess.run([str(tools / "apksigner.bat"), "verify", str(final)], env=env, check=True)
    else:
        shutil.copy2(debug_signed, final)
    print(f"{final} ({final.stat().st_size // 1024} KB), package {PACKAGE}, version code {code}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
