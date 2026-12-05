"""Windows 上で対象パネルの提示 RGB を同じ描画の読取像と照合する。"""

import ctypes
import hashlib
from ctypes import wintypes

import numpy as np
from PySide6 import QtCore, QtGui


def _rgb(image):
    formatted = image.convertToFormat(QtGui.QImage.Format.Format_RGB888)
    height, width = formatted.height(), formatted.width()
    data = np.frombuffer(
        formatted.constBits(),
        np.uint8,
        count=height * formatted.bytesPerLine(),
    )
    return (
        data.reshape(height, -1)[:, : width * 3]
        .reshape(height, width, 3)
        .copy()
    )


def _unobscured(window, top, origin, width, height):
    # Win32 の物理座標で専用パネルを覆う別ウィンドウがないことを確認する。
    api = ctypes.WinDLL("user32", use_last_error=True)
    hwnd = wintypes.HWND
    api.GetAncestor.argtypes = (hwnd, wintypes.UINT)
    api.GetAncestor.restype = hwnd
    api.GetForegroundWindow.restype = hwnd
    api.WindowFromPoint.argtypes = (wintypes.POINT,)
    api.WindowFromPoint.restype = hwnd
    api.ClientToScreen.argtypes = (hwnd, ctypes.POINTER(wintypes.POINT))
    api.GetClientRect.argtypes = (hwnd, ctypes.POINTER(wintypes.RECT))
    api.GetWindow.argtypes = (hwnd, wintypes.UINT)
    api.GetWindow.restype = hwnd
    api.IsWindowVisible.argtypes = api.IsIconic.argtypes = (hwnd,)
    api.GetWindowRect.argtypes = (hwnd, ctypes.POINTER(wintypes.RECT))
    dwm = ctypes.WinDLL("dwmapi").DwmGetWindowAttribute
    dwm.argtypes = (hwnd, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD)

    outer, client = wintypes.POINT(), wintypes.RECT()
    if not api.ClientToScreen(
        window, ctypes.byref(outer)
    ) or not api.GetClientRect(window, ctypes.byref(client)):
        return False
    sx, sy = client.right / top.width(), client.bottom / top.height()
    left, upper = outer.x + round(origin.x() * sx), outer.y + round(
        origin.y() * sy
    )
    right, lower = left + round(width * sx), upper + round(height * sy)
    owner = api.GetAncestor(window, 2)  # GA_ROOT
    if not owner or api.GetForegroundWindow() != owner:
        return False
    for x in (left + 1, (left + right) // 2, right - 2):
        for y in (upper + 1, (upper + lower) // 2, lower - 2):
            visible = api.WindowFromPoint(wintypes.POINT(x, y))
            if not visible or api.GetAncestor(visible, 2) != owner:
                return False

    above = api.GetWindow(owner, 3)  # GW_HWNDPREV
    while above:
        if api.IsWindowVisible(above) and not api.IsIconic(above):
            rect, cloaked = wintypes.RECT(), wintypes.DWORD()
            if not api.GetWindowRect(above, ctypes.byref(rect)):
                return False
            if max(left, rect.left) < min(right, rect.right) and max(
                upper, rect.top
            ) < min(lower, rect.bottom):
                # DWM がクロークしているウィンドウは提示画面には現れない。
                if (
                    dwm(
                        above,
                        14,
                        ctypes.byref(cloaked),
                        ctypes.sizeof(cloaked),
                    )
                    or not cloaked.value
                ):
                    return False
        above = api.GetWindow(above, 3)
    return True


class PresentedPixels:
    """全表示の基準像で画面座標を校正し、以後同じ範囲の RGB を比較する。"""

    def __init__(self):
        self.reference = None
        self.offset = None
        self.size = None
        self.reference_hash = None
        self.source = None

    @staticmethod
    def read_rgb(path):
        """保存済み PNG の画素を上下反転せず RGB として取得する。"""
        image = QtGui.QImage(str(path))
        if image.isNull():
            raise OSError(f"Could not read image: {path}")
        return _rgb(image)

    def compare(self, screenshot, readback, calibrate=False):
        """基準と一意に一致する範囲を固定し、比較結果と提示領域を返す。"""
        height, width = readback.shape[:2]
        extra_y, extra_x = np.subtract(screenshot.shape[:2], (height, width))
        if min(extra_y, extra_x) < 0 or max(extra_y, extra_x) > 8:
            return {
                "status": "unobserved",
                "reason": "incompatible_dimensions",
            }, None
        if calibrate:
            offsets = [
                (y, x)
                for y in range(extra_y + 1)
                for x in range(extra_x + 1)
                if np.array_equal(
                    readback, screenshot[y : y + height, x : x + width]
                )
            ]
            if len(offsets) != 1:
                unobserved = {
                    "status": "unobserved",
                    "reason": "ambiguous_or_missing_reference",
                    "matching_offsets": len(offsets),
                    "readback_rgb_sha256": hashlib.sha256(
                        readback
                    ).hexdigest(),
                }
                if screenshot.shape == readback.shape:
                    unobserved["uncalibrated_rgb_sha256"] = hashlib.sha256(
                        screenshot
                    ).hexdigest()
                    unobserved["uncalibrated_different_rgb_pixels"] = int(
                        (screenshot != readback).any(axis=2).sum()
                    )
                return unobserved, None
            self.offset = offsets[0]
            self.size = screenshot.shape
            self.reference = readback.copy()
            self.reference_hash = hashlib.sha256(self.reference).hexdigest()
        if self.reference is None:
            return {
                "status": "unobserved",
                "reason": "missing_calibration",
            }, None
        if (
            screenshot.shape != self.size
            or readback.shape != self.reference.shape
        ):
            return {
                "status": "unobserved",
                "reason": "dimensions_changed",
            }, None
        y, x = self.offset
        crop = np.ascontiguousarray(screenshot[y : y + height, x : x + width])
        vs_readback = int((crop != readback).any(axis=2).sum())
        vs_reference = int((crop != self.reference).any(axis=2).sum())
        return (
            dict(
                status="compared",
                offset=[x, y],
                presented_rgb_sha256=hashlib.sha256(crop).hexdigest(),
                readback_rgb_sha256=hashlib.sha256(readback).hexdigest(),
                reference_rgb_sha256=self.reference_hash,
                matches_readback=vs_readback == 0,
                matches_reference=vs_reference == 0,
                different_from_readback_rgb_pixels=vs_readback,
                different_from_reference_rgb_pixels=vs_reference,
            ),
            crop,
        )

    def capture(self, bench, readback_path, expected_post, calibrate=False):
        """対象描画番号を守ってパネルだけを取得し、提示像に差があれば PNG を保存する。"""
        info = dict(
            panel=bench.panel, post_before=bench.posts, status="unobserved"
        )
        try:
            if bench.posts != expected_post:
                return dict(info, reason="target_redrawn")
            widget = bench.wrap(
                int(bench.view.widget()), bench.QtWidgets.QWidget
            )
            top = widget.window()
            if (
                not widget.isVisible()
                or top.isMinimized()
                or top.windowHandle() is None
            ):
                return dict(info, reason="window_not_visible")
            window = int(top.winId())
            origin = widget.mapTo(top, QtCore.QPoint(0, 0))
            width, height = widget.width(), widget.height()
            info["qt_size"] = [width, height]
            if not window or not _unobscured(
                window, top, origin, width, height
            ):
                return dict(info, reason="occluded_or_unavailable")
            # Maya のイベントを進めず、現在までの描画が DWM に提示されるのを待つ。
            if ctypes.WinDLL("dwmapi").DwmFlush():
                return dict(info, reason="presentation_sync_unavailable")
            screen = top.windowHandle().screen()
            global_pos = widget.mapToGlobal(QtCore.QPoint(0, 0))
            bounds = QtCore.QRect(global_pos, widget.size())
            if not screen.geometry().contains(bounds):
                return dict(info, reason="panel_outside_screen")
            local = global_pos - screen.geometry().topLeft()
            sources = {
                "desktop_panel": (0, local),
                "window_panel": (window, origin),
            }
            if not calibrate and self.source is None:
                return dict(info, reason="missing_calibration")
            rgb = self.read_rgb(readback_path)
            attempts = {}
            for source in (sources if calibrate else [self.source]):
                handle, point = sources[source]
                pixmap = screen.grabWindow(
                    handle, point.x(), point.y(), width, height
                )
                info.update(
                    post_after=bench.posts,
                    source=source,
                    grabbed_size=[pixmap.width(), pixmap.height()],
                )
                if bench.posts != expected_post:
                    return dict(info, reason="target_redrawn")
                if pixmap.isNull():
                    result, crop = (
                        dict(status="unobserved", reason="unavailable"),
                        None,
                    )
                else:
                    result, crop = self.compare(
                        _rgb(pixmap.toImage()), rgb, calibrate
                    )
                if result["status"] == "compared":
                    if calibrate:
                        self.source = source
                    break
                attempts[source] = result
            if calibrate and attempts:
                info["unobserved_sources"] = attempts
            info.update(result)
            if crop is not None and (
                not info["matches_readback"] or not info["matches_reference"]
            ):
                path = readback_path.with_name(
                    readback_path.stem + "_presented.png"
                )
                h, w = crop.shape[:2]
                rendered = QtGui.QImage(
                    crop.data,
                    w,
                    h,
                    crop.strides[0],
                    QtGui.QImage.Format.Format_RGB888,
                )
                temporary = path.with_suffix(".tmp.png")
                if not rendered.save(str(temporary)):
                    raise OSError(f"Could not save presented image: {path}")
                temporary.replace(path)
                info["image"] = path.name
            return info
        except Exception as error:
            return dict(
                info,
                status="unobserved",
                reason="capture_error",
                error=repr(error),
            )
