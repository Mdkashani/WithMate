#!/usr/bin/env python3
"""Enable Android's native blur-behind only while the overlay is full-screen.

The Flutter overlay itself remains a translucent scrim fallback on Android
versions/devices where system blur is unavailable.
"""
from pathlib import Path
import sys


def patch_source(source: str) -> str:
    start = source.find("private void resizeOverlay(")
    if start < 0:
        raise RuntimeError("Could not locate OverlayService.resizeOverlay()")
    end = source.find("\n    private ", start + 1)
    block_end = end if end >= 0 else len(source)
    block = source[start:block_end]

    if "setBlurBehindRadius" in block:
        return source

    needle = "windowManager.updateViewLayout(flutterView, params);"
    index = block.find(needle)
    if index < 0:
        raise RuntimeError("resizeOverlay() no longer contains the expected updateViewLayout call")

    blur = """
            // Blur the delivery app behind the expanded WithMate review panel.
            // Android 12+ supports this native window effect; the Flutter scrim
            // remains the fallback on older devices or when system blur is disabled.
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                if (height == -1999) {
                    params.flags |= WindowManager.LayoutParams.FLAG_BLUR_BEHIND;
                    params.setBlurBehindRadius(dpToPx(18));
                } else {
                    params.flags &= ~WindowManager.LayoutParams.FLAG_BLUR_BEHIND;
                    params.setBlurBehindRadius(0);
                }
            }
"""
    absolute = start + index
    return source[:absolute] + blur + source[absolute:]


def find_service() -> Path:
    roots = [
        Path.home() / ".pub-cache" / "hosted" / "pub.dev",
        Path.home() / ".pub-cache" / "hosted" / "pub.dartlang.org",
    ]
    matches = []
    for root in roots:
        if root.exists():
            matches.extend(root.glob("flutter_overlay_window-1.0.2/android/src/main/java/**/OverlayService.java"))
    if len(matches) != 1:
        raise RuntimeError(
            "Expected exactly one flutter_overlay_window 1.0.2 OverlayService.java; "
            f"found {len(matches)}. Keep the dependency pinned to 1.0.2."
        )
    return matches[0]


def main() -> None:
    service = find_service()
    original = service.read_text(encoding="utf-8")
    updated = patch_source(original)
    if updated != original:
        service.write_text(updated, encoding="utf-8")
        print(f"Enabled Android 12+ blur-behind in {service}")
    else:
        print(f"Android blur-behind patch already present in {service}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"::error::{exc}", file=sys.stderr)
        raise
