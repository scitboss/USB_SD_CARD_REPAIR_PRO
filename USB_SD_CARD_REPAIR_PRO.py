"""
USB & SD CARD REPAIR PRO  v2.3  — Auto-Administrator edition
Professional Storage Device Repair & Recovery Toolkit

DEVELOPED BY: SHAWN CHOWDHURY
WWW.SOFTKEYBAZAR.COM | WWW.SCITBOSS.COM | WWW.CRACKYBAY.COM
"""

import os
import sys
import re
import json
import time
import shutil
import ctypes
import threading
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
from datetime import datetime

APP_NAME = "USB & SD CARD REPAIR PRO"
APP_VERSION = "2.3.0"
DEVELOPER = "SHAWN CHOWDHURY"
WEBSITES = ["WWW.SOFTKEYBAZAR.COM", "WWW.SCITBOSS.COM", "WWW.CRACKYBAY.COM"]

# ===========================================================================
# AUTO-ADMINISTRATOR — relaunch as admin if not already elevated
# ===========================================================================
def _is_admin_now():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


def _relaunch_as_admin():
    """Relaunch this script/EXE with UAC elevation. Returns True if we handed off."""
    try:
        if getattr(sys, "frozen", False):
            # Running as PyInstaller EXE — relaunch the EXE itself
            exe = sys.executable
            params = " ".join(f'"{a}"' for a in sys.argv[1:])
        else:
            # Running as .py — relaunch pythonw.exe with this script
            exe = sys.executable
            script = os.path.abspath(__file__)
            params = " ".join(f'"{a}"' for a in [script] + sys.argv[1:])

        rc = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", exe, params, None, 1
        )
        # ShellExecuteW returns >32 on success
        return rc > 32
    except Exception:
        return False


# Elevate BEFORE creating the Tk root window (avoids Tk weirdness on relaunch)
if not _is_admin_now() and not os.environ.get("_USB_REPAIR_ELEVATED"):
    ok = _relaunch_as_admin()
    if ok:
        # This process must exit so the elevated copy can take over
        sys.exit(0)
    # If user denied UAC, we fall through and run without admin,
    # but show a warning after the UI opens.

# ...the rest of the file is byte-for-byte identical to v2.2...


C = {
    "bg":          "#0b0f17",
    "sidebar":     "#111827",
    "card":        "#161e2e",
    "card_2":      "#1c2437",
    "card_hi":     "#222c42",
    "card_shadow": "#050810",
    "input":       "#1a2332",
    "input_hi":    "#232f47",
    "border":      "#243046",
    "border_hi":   "#33425f",
    "accent":      "#00e6b8",
    "accent_2":    "#00b894",
    "accent_glow": "#00ffd0",
    "text":        "#e8ecf4",
    "text_dim":    "#8b96ad",
    "text_mute":   "#5a6478",
    "danger":      "#ff5566",
    "danger_2":    "#d63a4b",
    "warning":     "#ffb02e",
    "warning_2":   "#d68f1a",
    "success":     "#25d366",
    "info":        "#4d9fff",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def is_admin():
    return _is_admin_now()


def request_elevation():
    """Manual elevate button fallback."""
    _relaunch_as_admin()


try:
    _HIDE = subprocess.STARTUPINFO()
    _HIDE.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    _HIDE.wShowWindow = subprocess.SW_HIDE
except Exception:
    _HIDE = None


def run_cmd(args, timeout=120):
    try:
        kwargs = dict(capture_output=True, timeout=timeout,
                      encoding="utf-8", errors="replace")
        if _HIDE is not None:
            kwargs["startupinfo"] = _HIDE
        p = subprocess.run(args, **kwargs)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out"
    except FileNotFoundError:
        return -1, "", f"Command not found: {args[0]}"
    except Exception as e:
        return -1, "", str(e)


def run_ps(script, timeout=45):
    args = ["powershell.exe", "-NoProfile", "-NonInteractive",
            "-ExecutionPolicy", "Bypass", "-Command",
            "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;" + script]
    return run_cmd(args, timeout=timeout)


def valid_letter(l):
    if not l:
        return None
    l = str(l).strip().upper().rstrip(":\\/")
    return l + ":" if re.fullmatch(r"[A-Z]", l) else None


def system_drive():
    return os.environ.get("SystemDrive", "C:").upper()


def is_system(l):
    l = valid_letter(l)
    if not l:
        return True
    if l == system_drive():
        return True
    try:
        if os.path.isdir(l + "\\Windows"):
            return True
    except Exception:
        pass
    return False


def hsize(n):
    try:
        n = float(n)
    except Exception:
        return "0 B"
    for u in ["B", "KB", "MB", "GB", "TB"]:
        if abs(n) < 1024:
            return f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} PB"


def blend(c1, c2, t):
    def hx(c):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    a, b = hx(c1), hx(c2)
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def round_pts(x1, y1, x2, y2, r):
    return [x1+r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y2-r, x2, y2,
            x2-r, y2, x1+r, y2, x1, y2, x1, y2-r, x1, y1+r, x1, y1]


# ---------------------------------------------------------------------------
# 3D Button factories (identical to v2.2 — proven stable)
# ---------------------------------------------------------------------------
def make_button(parent, text, command=None, icon="", color="accent",
                width=200, height=52, font=("Segoe UI Semibold", 10)):
    palette = {
        "accent":   (C["accent"], C["accent_2"], C["accent_glow"], "#001a14"),
        "danger":   (C["danger"], C["danger_2"], "#ff8899", "#ffffff"),
        "warning":  (C["warning"], C["warning_2"], "#ffd57a", "#1a1000"),
        "info":     (C["info"], "#2a6ed6", "#7fbfff", "#ffffff"),
        "neutral":  (C["card_2"], C["card"], C["card_hi"], C["text"]),
    }
    base, _dark, glow, fg = palette.get(color, palette["accent"])

    frame = tk.Frame(parent, bg=parent["bg"], width=width, height=height + 8,
                     highlightthickness=0, bd=0)
    frame.pack_propagate(False)
    cv = tk.Canvas(frame, width=width, height=height + 8,
                   bg=parent["bg"], highlightthickness=0, bd=0)
    cv.pack(fill="both", expand=True)

    state = {"hover": 0.0, "press": 0.0, "th": 0.0, "tp": 0.0,
             "aid": None, "alive": True, "enabled": True}

    def draw():
        if not state["alive"]:
            return
        try:
            cv.delete("all")
        except tk.TclError:
            return
        w, h = width, height
        lift = int(state["hover"] * 2)
        press_off = int(state["press"] * 2)
        y0 = 3 - lift + press_off
        b = base
        if state["hover"] > 0.01:
            b = blend(base, glow, state["hover"] * 0.25)
        try:
            for i in range(3):
                cv.create_polygon(round_pts(4 + i, y0 + 4 + i, w - 4 + i,
                                            h + y0 + i, 10),
                                  smooth=True, fill=C["card_shadow"], outline="")
            cv.create_polygon(round_pts(2, y0, w - 2, h + y0 - 2, 10),
                              smooth=True, fill=b, outline="")
            hl = blend(b, "#ffffff", 0.18 + state["hover"] * 0.12)
            cv.create_polygon(round_pts(4, y0 + 2, w - 4, y0 + 14, 6),
                              smooth=True, fill=hl, outline="")
            bd = blend(b, glow, 0.6 if state["hover"] > 0.5 else 0.25)
            cv.create_polygon(round_pts(2, y0, w - 2, h + y0 - 2, 10),
                              smooth=True, fill="", outline=bd, width=1)
            cx = 16
            if icon:
                cv.create_text(cx + 8, y0 + h // 2, text=icon, fill=fg,
                               font=("Segoe UI Symbol", 13))
                cx += 30
            cv.create_text(cx, y0 + h // 2, text=text, anchor="w",
                           fill=fg if state["enabled"] else C["text_mute"],
                           font=font)
        except tk.TclError:
            pass

    def animate():
        if not state["alive"]:
            return
        dh = state["th"] - state["hover"]
        dp = state["tp"] - state["press"]
        if abs(dh) < 0.02 and abs(dp) < 0.02:
            state["hover"] = state["th"]
            state["press"] = state["tp"]
            draw()
            return
        state["hover"] += dh * 0.35
        state["press"] += dp * 0.4
        draw()
        try:
            state["aid"] = frame.after(16, animate)
        except tk.TclError:
            pass

    def on_enter(_):
        if not state["enabled"]:
            return
        state["th"] = 1.0
        animate()

    def on_leave(_):
        if not state["enabled"]:
            return
        state["th"] = 0.0
        state["tp"] = 0.0
        animate()

    def on_press(_):
        if not state["enabled"]:
            return
        state["tp"] = 1.0
        animate()

    def on_release(_):
        if not state["enabled"]:
            return
        state["tp"] = 0.0
        animate()
        try:
            x, y = frame.winfo_pointerxy()
            cx0, cy0 = frame.winfo_rootx(), frame.winfo_rooty()
            if cx0 <= x <= cx0 + width and cy0 <= y <= cy0 + height + 8:
                if command:
                    command()
        except Exception:
            pass

    cv.bind("<Enter>", on_enter)
    cv.bind("<Leave>", on_leave)
    cv.bind("<ButtonPress-1>", on_press)
    cv.bind("<ButtonRelease-1>", on_release)
    cv.configure(cursor="hand2")

    def destroy_handler():
        state["alive"] = False
        try:
            if state["aid"]:
                frame.after_cancel(state["aid"])
        except Exception:
            pass

    frame.bind("<Destroy>", lambda e: destroy_handler())
    frame.after_idle(draw)
    return frame


def make_nav(parent, text, icon, command, width=190, height=40):
    frame = tk.Frame(parent, bg=parent["bg"], width=width, height=height,
                     highlightthickness=0, bd=0)
    frame.pack_propagate(False)
    cv = tk.Canvas(frame, width=width, height=height,
                   bg=parent["bg"], highlightthickness=0, bd=0)
    cv.pack(fill="both", expand=True)
    state = {"hover": 0.0, "active": False, "target": 0.0,
             "aid": None, "alive": True}

    def draw():
        if not state["alive"]:
            return
        try:
            cv.delete("all")
        except tk.TclError:
            return
        w, h = width, height
        if state["active"]:
            bg = C["card_hi"]
        elif state["hover"] > 0.01:
            bg = blend(C["sidebar"], C["card_hi"], state["hover"])
        else:
            bg = C["sidebar"]
        try:
            pts = [8, 4, w-8, 4, w-2, 4, w-2, 10, w-2, h-4, w-2, h-2,
                   w-8, h-2, 8, h-2, 2, h-2, 2, h-10, 2, 10, 2, 4]
            cv.create_polygon(pts, smooth=True, fill=bg, outline="")
            if state["active"]:
                cv.create_rectangle(2, 8, 5, h-4, fill=C["accent"], outline="")
            fg = C["accent"] if state["active"] else (
                C["text"] if state["hover"] > 0.4 else C["text_dim"])
            cv.create_text(20, h//2, text=icon, anchor="w", fill=fg,
                           font=("Segoe UI Symbol", 11))
            cv.create_text(46, h//2, text=text, anchor="w", fill=fg,
                           font=("Segoe UI", 10))
        except tk.TclError:
            pass

    def animate():
        if not state["alive"]:
            return
        d = state["target"] - state["hover"]
        if abs(d) < 0.02:
            state["hover"] = state["target"]
            draw()
            return
        state["hover"] += d * 0.35
        draw()
        try:
            state["aid"] = frame.after(16, animate)
        except tk.TclError:
            pass

    cv.bind("<Enter>", lambda e: (state.__setitem__("target", 1.0), animate()))
    cv.bind("<Leave>", lambda e: (state.__setitem__("target", 0.0), animate()))
    cv.bind("<Button-1>", lambda e: command() if command else None)
    cv.configure(cursor="hand2")

    def set_active(v):
        state["active"] = v
        draw()

    def destroy_handler():
        state["alive"] = False
        try:
            if state["aid"]:
                frame.after_cancel(state["aid"])
        except Exception:
            pass

    frame.bind("<Destroy>", lambda e: destroy_handler())
    frame.set_active = set_active
    frame.after_idle(draw)
    return frame


def make_stat_card(parent, label, value, color, width=200, height=88):
    frame = tk.Frame(parent, bg=parent["bg"], width=width, height=height,
                     highlightthickness=0, bd=0)
    frame.pack_propagate(False)
    cv = tk.Canvas(frame, width=width, height=height,
                   bg=parent["bg"], highlightthickness=0, bd=0)
    cv.pack(fill="both", expand=True)

    def draw():
        try:
            cv.delete("all")
        except tk.TclError:
            return
        w, h = width, height
        try:
            cv.create_rectangle(4, 4, w, h, fill=C["card_shadow"], outline="")
            pts = [2, 2, w-2, 2, w-2, 2, w-2, h-2, w-2, h-2, 2, h-2, 2, h-2, 2, 2]
            cv.create_polygon(pts, smooth=True, fill=C["card"], outline=C["border"])
            cv.create_rectangle(2, 2, 6, h-2, fill=color, outline="")
            cv.create_text(18, 24, text=label, anchor="w",
                           fill=C["text_dim"], font=("Segoe UI", 9))
            cv.create_text(18, 58, text=str(value), anchor="w",
                           fill=color, font=("Segoe UI Black", 22))
        except tk.TclError:
            pass

    frame.after_idle(draw)
    return frame


# ---------------------------------------------------------------------------
# Device model / manager (unchanged)
# ---------------------------------------------------------------------------
class Device:
    def __init__(self, d): self.d = d
    @property
    def letter(self): return self.d.get("letter", "")
    @property
    def name(self): return self.d.get("name", "")
    @property
    def label(self): return self.d.get("label", "")
    @property
    def drive_type(self): return self.d.get("drive_type", "")
    @property
    def file_system(self): return self.d.get("file_system", "")
    @property
    def total_bytes(self): return self.d.get("total_bytes", 0) or 0
    @property
    def free_bytes(self): return self.d.get("free_bytes", 0) or 0
    @property
    def used_bytes(self): return max(0, self.total_bytes - self.free_bytes)
    @property
    def status(self): return self.d.get("status", "OK") or "OK"
    @property
    def disk_index(self): return self.d.get("disk_index")


class DeviceManager:
    def __init__(self):
        self.devices = []
        self._cache = {}
        self._cache_t = 0.0

    def _py_volumes(self):
        out = []
        try:
            mask = ctypes.windll.kernel32.GetLogicalDrives()
        except Exception:
            mask = 0
        sys_d = system_drive()
        for i in range(26):
            if not (mask >> i) & 1:
                continue
            letter = chr(65 + i) + ":"
            if letter == sys_d:
                continue
            root = letter + "\\"
            try:
                code = ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(root))
            except Exception:
                code = 0
            tmap = {0: "Unknown", 1: "NoRoot", 2: "Removable", 3: "Fixed",
                    4: "Network", 5: "CD-ROM", 6: "RAMDisk"}
            dtype = tmap.get(code, "Unknown")
            if dtype in ("Network", "CD-ROM", "NoRoot"):
                continue
            try:
                free, total, _ = shutil.disk_usage(root)
            except Exception:
                free, total = 0, 0
            label = fs = ""
            try:
                vb = ctypes.create_unicode_buffer(261)
                fb = ctypes.create_unicode_buffer(261)
                s = ctypes.c_ulong(); m = ctypes.c_ulong(); f = ctypes.c_ulong()
                if ctypes.windll.kernel32.GetVolumeInformationW(
                    ctypes.c_wchar_p(root), vb, 261, ctypes.byref(s),
                    ctypes.byref(m), ctypes.byref(f), fb, 261):
                    label, fs = vb.value, fb.value
            except Exception:
                pass
            out.append({
                "letter": letter, "drive_type": dtype, "label": label,
                "file_system": fs, "total_bytes": total, "free_bytes": free,
                "status": "OK" if total > 0 else "NoMedia",
            })
        return out

    def _enrich(self):
        if (time.time() - self._cache_t) < 20 and self._cache:
            return self._cache
        script = (
            "$v=Get-CimInstance Win32_LogicalDisk | Select DeviceID,VolumeName,FileSystem,Size,FreeSpace;"
            "$d=Get-CimInstance Win32_DiskDrive | Select Index,Model,InterfaceType,MediaType,Status,SerialNumber;"
            "$m=Get-CimInstance Win32_LogicalDiskToPartition | Select Antecedent,Dependent;"
            "$p=Get-CimInstance Win32_DiskDriveToDiskPartition | Select Antecedent,Dependent;"
            "[pscustomobject]@{v=$v;d=$d;m=$m;p=$p} | ConvertTo-Json -Depth 5 -Compress"
        )
        rc, out, err = run_ps(script, timeout=25)
        data = {}
        if rc == 0 and out.strip():
            try:
                data = json.loads(out)
            except Exception:
                data = {}
        self._cache = data
        self._cache_t = time.time()
        return data

    def scan(self):
        vols = self._py_volumes()
        try:
            extra = self._enrich()
        except Exception:
            extra = {}
        wmi_v = {}
        for v in (extra.get("v") or []):
            if isinstance(v, dict) and v.get("DeviceID"):
                wmi_v[v["DeviceID"].upper()] = v
        disks = extra.get("d") or []
        if isinstance(disks, dict):
            disks = [disks]
        disk_by_idx = {}
        for d in disks:
            if isinstance(d, dict):
                try:
                    disk_by_idx[int(d.get("Index", -1))] = d
                except Exception:
                    pass
        part_to_disk = {}
        for item in (extra.get("p") or []):
            if not isinstance(item, dict):
                continue
            dep = (item.get("Dependent") or {}).get("DeviceID", "") or ""
            ant = (item.get("Antecedent") or {}).get("DeviceID", "") or ""
            m = re.search(r"PHYSICALDRIVE(\d+)", str(ant).upper())
            if m and dep:
                part_to_disk[str(dep).upper()] = int(m.group(1))
        vol_to_disk = {}
        for item in (extra.get("m") or []):
            if not isinstance(item, dict):
                continue
            dep = (item.get("Dependent") or {}).get("DeviceID", "") or ""
            ant = (item.get("Antecedent") or {}).get("DeviceID", "") or ""
            m = re.search(r"([A-Z]):", str(dep).upper())
            if m and str(ant).upper() in part_to_disk:
                vol_to_disk[m.group(1) + ":"] = part_to_disk[str(ant).upper()]
        result = []
        for v in vols:
            letter = v["letter"]
            d_idx = vol_to_disk.get(letter)
            d_info = disk_by_idx.get(d_idx, {}) if d_idx is not None else {}
            wmi = wmi_v.get(letter, {})
            iface = (d_info.get("InterfaceType") or "").upper()
            if v["drive_type"] == "Fixed" and iface == "USB":
                v["drive_type"] = "External USB"
            try:
                total = int(wmi.get("Size") or v["total_bytes"])
            except Exception:
                total = v["total_bytes"]
            try:
                free = int(wmi.get("FreeSpace") or v["free_bytes"])
            except Exception:
                free = v["free_bytes"]
            result.append({
                **v,
                "name": (d_info.get("Model") or v.get("label") or letter).strip(),
                "file_system": wmi.get("FileSystem") or v.get("file_system", ""),
                "total_bytes": total,
                "free_bytes": free,
                "status": d_info.get("Status") or v.get("status", "OK"),
                "interface": d_info.get("InterfaceType", ""),
                "serial": (d_info.get("SerialNumber") or "").strip(),
                "media_type": d_info.get("MediaType", ""),
                "disk_index": d_idx,
            })
        self.devices = [Device(x) for x in result]
        return self.devices


# ---------------------------------------------------------------------------
# Engines (identical to v2.2)
# ---------------------------------------------------------------------------
class Diagnostics:
    def __init__(self, dev): self.dev = dev; self.results = []
    def _add(self, sev, title, detail): self.results.append({"severity": sev, "title": title, "detail": detail})
    def run_all(self, log_cb=None):
        self.results = []
        letter = valid_letter(self.dev.letter)
        if not letter:
            self._add("critical", "Invalid drive", ""); return self.results
        if is_system(letter):
            self._add("critical", "System drive", "Refusing system volume."); return self.results
        root = letter + "\\"
        try: ok = os.path.isdir(root)
        except Exception: ok = False
        if not ok:
            self._add("error", "Volume not accessible", "RAW, unmounted or disconnected."); return self.results
        self._add("ok", "Volume accessible", root)
        fs = (self.dev.file_system or "").upper()
        if not fs: self._add("warning", "File system unknown", "Possible RAW.")
        elif fs == "RAW": self._add("error", "RAW file system", "File system damaged; run chkdsk /f after backup.")
        elif fs in ("FAT32", "FAT", "FAT16", "EXFAT", "NTFS"): self._add("ok", "File system", fs)
        else: self._add("warning", "Unusual file system", fs)
        try:
            entries = os.listdir(root); self._add("ok", "Root directory readable", f"{len(entries)} entries")
        except PermissionError: self._add("warning", "Permission denied", "Run as admin.")
        except OSError as e: self._add("error", "Root error", str(e))
        if log_cb: log_cb("Running chkdsk /scan ...")
        rc, out, err = run_cmd(["chkdsk", letter, "/scan"], timeout=600)
        txt = (out or "") + "\n" + (err or "")
        if rc == 0: self._add("ok", "CHKDSK /scan", "No errors")
        else:
            if "denied" in txt.lower(): self._add("warning", "Needs admin", "Run as administrator.")
            else:
                issues = [l.strip() for l in txt.splitlines() if re.search(r"error|corrupt|bad|dirty|invalid|index", l, re.I)]
                if issues: self._add("error", "CHKDSK issues", "\n".join(issues[:8]))
                else: self._add("warning", "CHKDSK warning", txt.strip()[:240])
        rc, out, err = run_cmd(["fsutil", "dirty", "query", letter], timeout=15)
        t = (out or "") + (err or "")
        if "not dirty" in t.lower(): self._add("ok", "Dirty bit", "Clean")
        elif "is dirty" in t.lower(): self._add("warning", "Dirty volume", "Run chkdsk")
        try:
            probe = os.path.join(root, ".probe")
            with open(probe, "wb") as f: f.write(b"\x00")
            os.remove(probe)
            self._add("ok", "Writable", "Accepts writes")
        except PermissionError: self._add("warning", "Write-protected", "Read-only or locked")
        except Exception as e: self._add("warning", "Write test failed", str(e))
        try:
            free, total, _ = shutil.disk_usage(root)
            if total and free / total < 0.02: self._add("warning", "Low free space", hsize(free))
        except Exception: pass
        return self.results


class Repair:
    def __init__(self, dev): self.dev = dev
    def _validate(self):
        l = valid_letter(self.dev.letter)
        if not l: return None, "Invalid drive"
        if is_system(l): return None, "Refusing system drive"
        fs = (self.dev.file_system or "").upper()
        if fs and fs not in ("FAT32", "FAT", "FAT16", "EXFAT", "NTFS", "RAW"):
            return None, f"Unsupported: {fs}"
        return l, None
    def chkdsk(self, fix=False, log_cb=None):
        l, err = self._validate()
        if err:
            if log_cb: log_cb("REFUSED: " + err)
            return {"ok": False, "error": err}
        args = ["chkdsk", l, "/f" if fix else "/scan"]
        if log_cb: log_cb("> " + " ".join(args))
        rc, out, err = run_cmd(args, timeout=3600)
        for line in ((out or "") + (err or "")).splitlines():
            if line.strip() and log_cb: log_cb(line.rstrip())
        if log_cb: log_cb(f"exit code: {rc}")
        return {"ok": rc in (0, 1), "rc": rc}


class BadSectorScan:
    def __init__(self, dev, chunk=256 * 1024):
        self.dev = dev; self.chunk = chunk
        self._stop = threading.Event()
        self.errors = []; self.scanned = 0; self.total = 0
        self.start_t = None; self.end_t = None
    def stop(self): self._stop.set()
    def run(self, progress=None, log_cb=None):
        self._stop.clear(); self.errors = []; self.scanned = 0
        self.start_t = datetime.now(); self.end_t = None
        l = valid_letter(self.dev.letter)
        if not l or is_system(l):
            if log_cb: log_cb("Refusing system/invalid drive")
            return self._result()
        root = l + "\\"
        try:
            _, total, _ = shutil.disk_usage(root); self.total = total
        except Exception as e:
            if log_cb: log_cb(f"Cannot get size: {e}")
            return self._result()
        files = []
        for dp, _, fn in os.walk(root, onerror=lambda e: None):
            if self._stop.is_set(): break
            for f in fn: files.append(os.path.join(dp, f))
        if not files:
            if log_cb: log_cb("No files to scan.")
            self.end_t = datetime.now(); return self._result()
        buf = bytearray(self.chunk)
        for path in files:
            if self._stop.is_set(): break
            try:
                with open(path, "rb", buffering=0) as f:
                    while True:
                        if self._stop.is_set(): break
                        try: n = f.readinto(buf)
                        except OSError as e:
                            self.errors.append({"file": path, "error": str(e)})
                            if log_cb: log_cb(f"READ ERR: {path}")
                            break
                        if not n: break
                        self.scanned += n
                        if progress and self.total:
                            progress(min(100.0, self.scanned / self.total * 100.0))
            except Exception as e:
                self.errors.append({"file": path, "error": str(e)})
                if log_cb: log_cb(f"OPEN ERR: {path}")
        self.end_t = datetime.now()
        return self._result()
    def _result(self):
        return {"scanned": self.scanned, "total": self.total,
                "errors": list(self.errors),
                "duration": (self.end_t - self.start_t).total_seconds() if self.end_t else 0,
                "started": self.start_t, "finished": self.end_t}


class Backup:
    def __init__(self, dev, dest):
        self.dev = dev; self.dest = dest
        self._stop = threading.Event()
    def stop(self): self._stop.set()
    def run(self, progress=None, log_cb=None):
        l = valid_letter(self.dev.letter)
        if not l: raise ValueError("Invalid drive")
        if is_system(l): raise ValueError("Refusing system drive")
        src = l + "\\"
        dst = os.path.abspath(self.dest)
        if os.path.abspath(src).lower().startswith(dst.lower()):
            raise ValueError("Destination must not be on the source drive")
        os.makedirs(dst, exist_ok=True)
        files = []
        for dp, _, fn in os.walk(src, onerror=lambda e: None):
            if self._stop.is_set(): break
            for f in fn: files.append(os.path.join(dp, f))
        total = len(files); copied = 0; failed = []
        for i, path in enumerate(files):
            if self._stop.is_set(): break
            rel = os.path.relpath(path, src)
            tgt = os.path.join(dst, rel)
            try:
                os.makedirs(os.path.dirname(tgt), exist_ok=True)
                shutil.copy2(path, tgt); copied += 1
            except Exception as e:
                failed.append({"file": path, "error": str(e)})
                if log_cb: log_cb(f"SKIP: {path}: {e}")
            if progress and total: progress((i + 1) / total * 100.0)
        return {"copied": copied, "failed": failed, "total": total}


class Formatter:
    def __init__(self, dev): self.dev = dev
    def validate(self):
        l = valid_letter(self.dev.letter)
        if not l: return "Invalid drive"
        if is_system(l): return "Refusing system drive"
        return None
    def format(self, fs="exFAT", label="", quick=True, log_cb=None):
        err = self.validate()
        if err:
            if log_cb: log_cb("REFUSED: " + err)
            return {"ok": False}
        l = valid_letter(self.dev.letter)
        args = ["format", l, "/FS:" + fs, "/Y"]
        if quick: args.append("/Q")
        if label: args += ["/V:" + label]
        if log_cb: log_cb("> " + " ".join(args))
        rc, out, err = run_cmd(args, timeout=1800)
        if log_cb:
            for line in ((out or "") + "\n" + (err or "")).splitlines():
                if line.strip(): log_cb(line.rstrip())
        return {"ok": rc == 0}


def build_report(dev=None, diag=None, hist=None):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    parts = [f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<title>{APP_NAME}</title><style>
body{{font-family:'Segoe UI',Arial;background:#0b0f17;color:#e8ecf4;margin:22px}}
h1{{color:#00e6b8}} h2{{color:#00e6b8;border-bottom:1px solid #243046;padding-bottom:4px;margin-top:20px}}
table{{border-collapse:collapse;width:100%;margin:6px 0}}
td,th{{border:1px solid #243046;padding:6px 10px;font-size:13px;text-align:left}}
th{{background:#161e2e;color:#00e6b8}} pre{{background:#161e2e;padding:10px;border-radius:6px;font-size:12px}}
.ok{{color:#25d366}} .warn{{color:#ffb02e}} .err{{color:#ff5566}}
</style></head><body><h1>{APP_NAME}</h1>
<p>Version {APP_VERSION} &middot; {now}</p>"""]
    if dev:
        parts.append("<h2>Device</h2><table>")
        for k, v in dev.items(): parts.append(f"<tr><td><b>{k}</b></td><td>{v}</td></tr>")
        parts.append("</table>")
    if diag:
        parts.append("<h2>Diagnostics</h2><table><tr><th>Severity</th><th>Title</th><th>Detail</th></tr>")
        for r in diag:
            cls = {"ok": "ok", "warning": "warn", "error": "err", "critical": "err"}.get(r["severity"], "")
            parts.append(f"<tr><td class='{cls}'>{r['severity']}</td><td>{r['title']}</td><td><pre>{r['detail']}</pre></td></tr>")
        parts.append("</table>")
    if hist:
        parts.append("<h2>History</h2><pre>")
        for l in hist: parts.append(l.replace("<", "&lt;").replace(">", "&gt;") + "\n")
        parts.append("</pre>")
    parts.append(f"""<hr><p style="color:#8b96ad;font-size:12px">
<b>DEVELOPED BY:</b> {DEVELOPER}<br>{' · '.join(WEBSITES)}</p></body></html>""")
    return "".join(parts)


# ---------------------------------------------------------------------------
# Main App
# ---------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME}  v{APP_VERSION}")
        self.geometry("1100x700")
        self.minsize(980, 620)
        self.configure(bg=C["bg"])
        self.dm = DeviceManager()
        self.selected = None
        self.history = []
        self._nav_widgets = {}
        self._build()
        self.after(300, self._refresh)

    def _build(self):
        self.side = tk.Frame(self, bg=C["sidebar"], width=200)
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)
        logo = tk.Frame(self.side, bg=C["sidebar"])
        logo.pack(fill="x", pady=(16, 6), padx=10)
        tk.Label(logo, text="◈", bg=C["sidebar"], fg=C["accent"],
                 font=("Segoe UI Symbol", 20)).pack(side="left", padx=(4, 6))
        lb = tk.Frame(logo, bg=C["sidebar"]); lb.pack(side="left")
        tk.Label(lb, text="USB & SD", bg=C["sidebar"], fg=C["accent"],
                 font=("Segoe UI Black", 11)).pack(anchor="w")
        tk.Label(lb, text="REPAIR PRO", bg=C["sidebar"], fg=C["text_dim"],
                 font=("Segoe UI Semibold", 8)).pack(anchor="w")
        tk.Frame(self.side, bg=C["border"], height=1).pack(fill="x", padx=10, pady=(8, 8))

        nav_host = tk.Frame(self.side, bg=C["sidebar"])
        nav_host.pack(fill="both", expand=True)
        nav_canvas = tk.Canvas(nav_host, bg=C["sidebar"], highlightthickness=0, bd=0)
        nav_scroll = ttk.Scrollbar(nav_host, orient="vertical", command=nav_canvas.yview)
        inner = tk.Frame(nav_canvas, bg=C["sidebar"])
        inner_id = nav_canvas.create_window((0, 0), window=inner, anchor="nw", width=196)
        nav_canvas.configure(yscrollcommand=nav_scroll.set)
        nav_canvas.pack(side="left", fill="both", expand=True, padx=2)
        nav_scroll.pack(side="right", fill="y")
        inner.bind("<Configure>", lambda e: nav_canvas.configure(scrollregion=nav_canvas.bbox("all")))
        nav_canvas.bind("<Configure>", lambda e: nav_canvas.itemconfigure(inner_id, width=e.width))

        nav_items = [
            ("dashboard", "Dashboard", "◈"), ("devices", "Storage Devices", "▤"),
            ("repair", "Repair Center", "⚒"), ("badsec", "Bad Sector Scanner", "◌"),
            ("oneclick", "One-Click Repair", "⚡"), ("backup", "Data Backup", "⤓"),
            ("format", "Format Center", "⌫"), ("partition", "Partition Info", "▦"),
            ("health", "Storage Health", "❤"), ("history", "Repair History", "☰"),
            ("reports", "Reports", "◱"), ("settings", "Settings", "⚙"),
            ("about", "About", "ⓘ"),
        ]
        for key, label, icon in nav_items:
            btn = make_nav(inner, label, icon, lambda k=key, l=label: self._go(k, l))
            btn.pack(fill="x", pady=1, padx=4)
            self._nav_widgets[key] = btn

        foot = tk.Frame(self.side, bg=C["sidebar"])
        foot.pack(fill="x", side="bottom", pady=(4, 10), padx=10)
        tk.Frame(foot, bg=C["border"], height=1).pack(fill="x", pady=(0, 6))
        badge_col = C["success"] if is_admin() else C["warning"]
        badge_txt = "● Administrator" if is_admin() else "● Standard User"
        tk.Label(foot, text=badge_txt, bg=C["sidebar"], fg=badge_col,
                 font=("Segoe UI", 8)).pack(anchor="w")
        if not is_admin():
            tk.Button(foot, text="Elevate", bg=C["warning"], fg="#1a1000", bd=0,
                      font=("Segoe UI Semibold", 8), activebackground=C["warning_2"],
                      cursor="hand2", command=request_elevation
                      ).pack(anchor="w", pady=(4, 0), ipadx=8, ipady=2)

        self.main = tk.Frame(self, bg=C["bg"])
        self.main.pack(side="left", fill="both", expand=True)
        top = tk.Frame(self.main, bg=C["bg"])
        top.pack(fill="x", padx=14, pady=(10, 4))
        self.title_lbl = tk.Label(top, text="Dashboard", bg=C["bg"], fg=C["accent"],
                                  font=("Segoe UI Semibold", 16))
        self.title_lbl.pack(side="left")
        self.sel_lbl = tk.Label(top, text="No device selected", bg=C["bg"],
                                fg=C["text_dim"], font=("Segoe UI", 9))
        self.sel_lbl.pack(side="right")
        self.content = tk.Frame(self.main, bg=C["bg"])
        self.content.pack(fill="both", expand=True, padx=14, pady=(0, 6))
        status = tk.Frame(self.main, bg=C["sidebar"], height=22)
        status.pack(fill="x", side="bottom")
        self.status_lbl = tk.Label(status, text="Ready", bg=C["sidebar"],
                                    fg=C["text_mute"], font=("Segoe UI", 8), anchor="w")
        self.status_lbl.pack(side="left", padx=10)
        tk.Label(status, text=f"Developed by {DEVELOPER}",
                 bg=C["sidebar"], fg=C["text_mute"], font=("Segoe UI", 8)
                 ).pack(side="right", padx=10)
        self._go("dashboard", "Dashboard")

    def _go(self, key, label):
        for k, w in self._nav_widgets.items():
            try:
                if hasattr(w, "set_active"):
                    w.set_active(k == key)
            except Exception: pass
        self.title_lbl.configure(text=label)
        for w in self.content.winfo_children():
            w.destroy()
        handler = getattr(self, f"_page_{key}", None)
        if handler:
            try: handler()
            except Exception as e:
                import traceback; traceback.print_exc()
                try: tk.Label(self.content, text=f"Page error: {e}",
                              bg=C["bg"], fg=C["danger"]).pack(pady=20)
                except Exception: pass

    def _status(self, msg):
        try: self.status_lbl.configure(text=msg)
        except Exception: pass

    def _select(self, dev):
        self.selected = dev
        try:
            if dev: self.sel_lbl.configure(text=f"Selected: {dev.letter}  {dev.label or dev.name}")
            else: self.sel_lbl.configure(text="No device selected")
        except Exception: pass

    def _refresh(self, then=None):
        def work():
            try:
                self.dm.scan()
                self.after(0, lambda: self._status(
                    f"Detected {len(self.dm.devices)} device(s) · {datetime.now().strftime('%H:%M:%S')}"))
            except Exception as e:
                self.after(0, lambda: self._status(f"Scan error: {e}"))
            if then: self.after(0, then)
        threading.Thread(target=work, daemon=True).start()

    def _picker(self, parent, on_pick=None):
        wrap = tk.Frame(parent, bg=C["bg"]); wrap.pack(fill="x", pady=(0, 6))
        lbl_row = tk.Frame(wrap, bg=C["bg"]); lbl_row.pack(fill="x")
        tk.Label(lbl_row, text="DEVICE", bg=C["bg"], fg=C["text_dim"],
                 font=("Segoe UI", 8)).pack(side="left")
        lb_wrap = tk.Frame(wrap, bg=C["card"], highlightbackground=C["border"], highlightthickness=1)
        lb_wrap.pack(fill="x", pady=4)
        lb = tk.Listbox(lb_wrap, height=5, bg=C["input"], fg=C["text"],
                        selectbackground=C["accent_2"], selectforeground="#001a14",
                        bd=0, highlightthickness=0, font=("Consolas", 9), activestyle="none")
        lb.pack(side="left", fill="both", expand=True, padx=(2, 0), pady=2)
        sb = ttk.Scrollbar(lb_wrap, orient="vertical", command=lb.yview)
        sb.pack(side="right", fill="y")
        lb.configure(yscrollcommand=sb.set)

        def populate():
            try:
                lb.delete(0, tk.END)
                for d in self.dm.devices:
                    lb.insert(tk.END,
                              f" {d.letter}  {(d.label or d.name)[:24]:<24} "
                              f"{d.drive_type[:12]:<12} "
                              f"{(d.file_system or 'RAW')[:7]:<8} "
                              f"{hsize(d.total_bytes):>9}")
            except Exception: pass
        populate()

        def on_sel(_=None):
            try:
                sel = lb.curselection()
                if not sel: return
                idx = sel[0]
                if idx < len(self.dm.devices):
                    dev = self.dm.devices[idx]; self._select(dev)
                    if on_pick: on_pick(dev)
            except Exception: pass
        lb.bind("<<ListboxSelect>>", on_sel)

        btn_row = tk.Frame(wrap, bg=C["bg"]); btn_row.pack(fill="x", pady=(2, 0))
        make_button(btn_row, "Refresh", icon="⟳", color="neutral", width=110,
                    height=34, command=lambda: self._refresh(populate)).pack(side="left")
        return wrap, populate

    # ----- PAGES (identical to v2.2) -----
    def _page_dashboard(self):
        row = tk.Frame(self.content, bg=C["bg"]); row.pack(fill="x")
        total = len(self.dm.devices)
        healthy = sum(1 for d in self.dm.devices if (d.status or "").lower() in ("ok", "healthy", ""))
        attention = total - healthy
        errs = sum(1 for d in self.dm.devices if (d.file_system or "").upper() in ("RAW", ""))
        make_stat_card(row, "TOTAL DEVICES", total, C["info"]).pack(side="left", padx=(0, 6))
        make_stat_card(row, "HEALTHY", healthy, C["success"]).pack(side="left", padx=6)
        make_stat_card(row, "NEEDS ATTENTION", attention, C["warning"]).pack(side="left", padx=6)
        make_stat_card(row, "FILE SYSTEM ERRORS", errs, C["danger"]).pack(side="left", padx=6)
        act_row = tk.Frame(self.content, bg=C["bg"]); act_row.pack(fill="x", pady=(14, 0))
        for icon, label, color, cmd in [
            ("⟳", "Refresh Devices", "neutral", self._refresh),
            ("⚒", "Repair Center", "accent", lambda: self._go("repair", "Repair Center")),
            ("⚡", "One-Click Repair", "warning", lambda: self._go("oneclick", "One-Click Repair")),
            ("⤓", "Backup", "info", lambda: self._go("backup", "Data Backup")),
        ]:
            make_button(act_row, label, icon=icon, color=color, width=200, height=50,
                        command=cmd).pack(side="left", padx=(0, 8))
        recent = tk.Frame(self.content, bg=C["card"], highlightbackground=C["border"], highlightthickness=1)
        recent.pack(fill="both", expand=True, pady=(14, 0))
        tk.Label(recent, text="RECENT ACTIVITY", bg=C["card"], fg=C["accent"],
                 font=("Segoe UI Semibold", 9)).pack(anchor="w", padx=12, pady=(10, 4))
        txt = scrolledtext.ScrolledText(recent, bg=C["card"], fg=C["text_dim"], bd=0,
                                        height=8, font=("Consolas", 9), insertbackground=C["text"])
        txt.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        if not self.history: txt.insert(tk.END, "No repairs performed yet.")
        else:
            for h in reversed(self.history[-20:]): txt.insert(tk.END, h + "\n")
        txt.configure(state="disabled")

    def _page_devices(self):
        hdr = tk.Frame(self.content, bg=C["bg"]); hdr.pack(fill="x")
        make_button(hdr, "Refresh", icon="⟳", color="accent", width=130, height=36,
                    command=lambda: self._refresh(populate)).pack(side="right")
        cols = ("letter", "label", "name", "type", "fs", "total", "used", "free", "status")
        frame = tk.Frame(self.content, bg=C["card"], highlightbackground=C["border"], highlightthickness=1)
        frame.pack(fill="both", expand=True, pady=(8, 0))
        tree = ttk.Treeview(frame, columns=cols, show="headings")
        heads = {"letter": "Drive", "label": "Label", "name": "Device", "type": "Type",
                 "fs": "FS", "total": "Total", "used": "Used", "free": "Free", "status": "Status"}
        widths = {"letter": 55, "label": 110, "name": 180, "type": 100, "fs": 60,
                  "total": 80, "used": 80, "free": 80, "status": 100}
        for c in cols:
            tree.heading(c, text=heads[c]); tree.column(c, width=widths[c], anchor="w")
        tree.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        sb.pack(side="right", fill="y"); tree.configure(yscrollcommand=sb.set)
        def populate():
            try:
                tree.delete(*tree.get_children())
                for d in self.dm.devices:
                    tree.insert("", "end", values=(d.letter, d.label or "—", d.name, d.drive_type,
                                                   d.file_system or "RAW", hsize(d.total_bytes),
                                                   hsize(d.used_bytes), hsize(d.free_bytes), d.status))
            except Exception: pass
        populate()
        tree.bind("<Double-1>", lambda e: self._pick_from_tree(tree))
        make_button(self.content, "Use Selected", icon="✓", color="accent", width=160,
                    height=40, command=lambda: self._pick_from_tree(tree)).pack(anchor="w", pady=(10, 0))

    def _pick_from_tree(self, tree):
        try:
            sel = tree.selection()
            if not sel: return messagebox.showinfo(APP_NAME, "Select a device first.")
            idx = tree.index(sel[0]); self._select(self.dm.devices[idx])
            self._status(f"Selected {self.selected.letter}")
        except Exception: pass

    def _page_repair(self):
        tk.Label(self.content, text="⚠  Back up important data before any repair.",
                 bg=C["bg"], fg=C["warning"], font=("Segoe UI Semibold", 9)).pack(anchor="w", pady=(0, 8))
        self._picker(self.content)
        out = scrolledtext.ScrolledText(self.content, bg=C["card"], fg=C["text"], bd=0,
                                        height=10, font=("Consolas", 9))
        out.pack(fill="both", expand=True, pady=(8, 8))
        def log(m):
            try: out.insert(tk.END, m + "\n"); out.see(tk.END)
            except Exception: pass
        def diag():
            d = self.selected
            if not d: return messagebox.showinfo(APP_NAME, "Select a device first.")
            out.delete("1.0", tk.END); log(f"Diagnosing {d.letter} ...")
            def w():
                res = Diagnostics(d).run_all(log_cb=lambda m: self.after(0, lambda: log(m)))
                self.after(0, lambda: show_diag(res))
            threading.Thread(target=w, daemon=True).start()
        def scan():
            d = self.selected
            if not d: return messagebox.showinfo(APP_NAME, "Select a device first.")
            out.delete("1.0", tk.END)
            threading.Thread(target=lambda: Repair(d).chkdsk(False, log_cb=lambda m: self.after(0, lambda: log(m))),
                             daemon=True).start()
        def fix():
            d = self.selected
            if not d: return messagebox.showinfo(APP_NAME, "Select a device first.")
            if not messagebox.askyesno(APP_NAME, f"Run CHKDSK /F on {d.letter}?\n\nThis may modify the file system.\nBack up first."):
                return
            out.delete("1.0", tk.END)
            def w():
                r = Repair(d).chkdsk(True, log_cb=lambda m: self.after(0, lambda: log(m)))
                self.after(0, lambda: self.history.append(
                    f"{datetime.now().strftime('%Y-%m-%d %H:%M')}  CHKDSK /F {d.letter} → {'OK' if r['ok'] else 'FAIL'}"))
            threading.Thread(target=w, daemon=True).start()
        row = tk.Frame(self.content, bg=C["bg"]); row.pack(fill="x")
        make_button(row, "Diagnose (read-only)", icon="🔍", color="accent", width=200,
                    height=44, command=diag).pack(side="left", padx=(0, 8))
        make_button(row, "CHKDSK /scan", icon="▤", color="info", width=170,
                    height=44, command=scan).pack(side="left", padx=8)
        make_button(row, "Run CHKDSK /F", icon="⚒", color="danger", width=170,
                    height=44, command=fix).pack(side="left", padx=8)
        def show_diag(results):
            win = tk.Toplevel(self); win.title("Diagnostics"); win.configure(bg=C["bg"]); win.geometry("620x460")
            t = scrolledtext.ScrolledText(win, bg=C["card"], fg=C["text"], bd=0, font=("Consolas", 9))
            t.pack(fill="both", expand=True, padx=10, pady=10)
            for r in results:
                tag = r["severity"].upper()
                color = {"OK": C["success"], "WARNING": C["warning"], "ERROR": C["danger"], "CRITICAL": C["danger"]}.get(tag, C["text"])
                t.insert(tk.END, f"[{tag}] {r['title']}\n", tag)
                t.insert(tk.END, f"    {r['detail']}\n\n")
                t.tag_config(tag, foreground=color, font=("Consolas", 9, "bold"))
            t.configure(state="disabled")

    def _page_badsec(self):
        tk.Label(self.content, text="Non-destructive read-only scan. Physical NAND damage cannot be repaired.",
                 bg=C["bg"], fg=C["text_dim"], font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 8))
        self._picker(self.content)
        prog = ttk.Progressbar(self.content, mode="determinate", maximum=100); prog.pack(fill="x", pady=6)
        info = tk.Label(self.content, text="Idle", bg=C["bg"], fg=C["text_dim"], font=("Segoe UI", 9))
        info.pack(anchor="w")
        out = scrolledtext.ScrolledText(self.content, bg=C["card"], fg=C["text"], bd=0, height=8, font=("Consolas", 9))
        out.pack(fill="both", expand=True, pady=6)
        st = {"scanner": None, "thread": None}
        def log(m):
            try: out.insert(tk.END, m + "\n"); out.see(tk.END)
            except Exception: pass
        def start():
            d = self.selected
            if not d: return messagebox.showinfo(APP_NAME, "Select a device first.")
            if st["thread"] and st["thread"].is_alive(): return
            s = BadSectorScan(d); st["scanner"] = s
            out.delete("1.0", tk.END); prog["value"] = 0
            def w():
                def p(pct):
                    self.after(0, lambda: (prog.configure(value=pct), info.configure(text=f"Scanning: {pct:.1f}%")))
                r = s.run(progress=p, log_cb=lambda m: self.after(0, lambda: log(m)))
                self.after(0, lambda: (info.configure(
                    text=f"Done · {hsize(r['scanned'])} · {r['duration']:.1f}s · {len(r['errors'])} read error(s)"),
                    prog.configure(value=100)))
            st["thread"] = threading.Thread(target=w, daemon=True); st["thread"].start()
        def stop():
            if st["scanner"]: st["scanner"].stop(); info.configure(text="Stopping…")
        row = tk.Frame(self.content, bg=C["bg"]); row.pack(fill="x")
        make_button(row, "Start Scan", icon="▶", color="accent", width=150, height=42, command=start).pack(side="left", padx=(0, 8))
        make_button(row, "Stop", icon="■", color="danger", width=120, height=42, command=stop).pack(side="left")

    def _page_oneclick(self):
        tk.Label(self.content, text="Safe sequential repair: diagnose → confirm → CHKDSK /F → verify.",
                 bg=C["bg"], fg=C["text_dim"], font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 8))
        self._picker(self.content)
        out = scrolledtext.ScrolledText(self.content, bg=C["card"], fg=C["text"], bd=0, height=12, font=("Consolas", 9))
        out.pack(fill="both", expand=True, pady=8)
        def log(m):
            try: out.insert(tk.END, m + "\n"); out.see(tk.END)
            except Exception: pass
        def run():
            d = self.selected
            if not d: return messagebox.showinfo(APP_NAME, "Select a device first.")
            out.delete("1.0", tk.END); log(f"=== One-Click Repair · {d.letter} ===")
            def w():
                res = Diagnostics(d).run_all(log_cb=lambda m: self.after(0, lambda: log(m)))
                self.after(0, lambda: log("\n--- Diagnostics ---"))
                for r in res:
                    self.after(0, lambda r=r: log(f"[{r['severity'].upper()}] {r['title']}: {r['detail']}"))
                needs = any(r["severity"] in ("warning", "error", "critical") for r in res)
                if not needs: return self.after(0, lambda: log("\n✓ No repairable issues."))
                if not messagebox.askyesno(APP_NAME, f"Repairable issues on {d.letter}.\nRun CHKDSK /F?\n\nBack up first."):
                    return self.after(0, lambda: log("Cancelled."))
                r = Repair(d).chkdsk(True, log_cb=lambda m: self.after(0, lambda: log(m)))
                self.after(0, lambda: log("\n=== Verification ==="))
                Repair(d).chkdsk(False, log_cb=lambda m: self.after(0, lambda: log(m)))
                self.after(0, lambda: self.history.append(
                    f"{datetime.now().strftime('%Y-%m-%d %H:%M')}  One-Click {d.letter} → {'OK' if r['ok'] else 'FAIL'}"))
            threading.Thread(target=w, daemon=True).start()
        make_button(self.content, "Run One-Click Repair", icon="⚡", color="warning", width=250, height=48, command=run).pack(anchor="w")

    def _page_backup(self):
        tk.Label(self.content, text="Copy files to a different drive. Destination must be on a safe volume.",
                 bg=C["bg"], fg=C["text_dim"], font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 8))
        self._picker(self.content)
        dest_var = tk.StringVar()
        row = tk.Frame(self.content, bg=C["bg"]); row.pack(fill="x", pady=4)
        tk.Label(row, text="Destination:", bg=C["bg"], fg=C["text_dim"]).pack(side="left")
        tk.Entry(row, textvariable=dest_var, bg=C["input"], fg=C["text"], insertbackground=C["text"],
                 relief="flat", font=("Segoe UI", 10)).pack(side="left", fill="x", expand=True, ipady=5, padx=6)
        def browse():
            p = filedialog.askdirectory()
            if p: dest_var.set(p)
        make_button(row, "Browse…", icon="⋯", color="neutral", width=110, height=34, command=browse).pack(side="left")
        prog = ttk.Progressbar(self.content, mode="determinate", maximum=100); prog.pack(fill="x", pady=6)
        info = tk.Label(self.content, text="Idle", bg=C["bg"], fg=C["text_dim"], font=("Segoe UI", 9))
        info.pack(anchor="w")
        out = scrolledtext.ScrolledText(self.content, bg=C["card"], fg=C["text"], bd=0, height=6, font=("Consolas", 9))
        out.pack(fill="both", expand=True, pady=6)
        def log(m):
            try: out.insert(tk.END, m + "\n"); out.see(tk.END)
            except Exception: pass
        def start():
            d = self.selected
            if not d: return messagebox.showinfo(APP_NAME, "Select a device first.")
            if not dest_var.get().strip(): return messagebox.showinfo(APP_NAME, "Choose a destination folder.")
            def w():
                try:
                    r = Backup(d, dest_var.get()).run(
                        progress=lambda p: self.after(0, lambda: (prog.configure(value=p),
                                                                   info.configure(text=f"Copying… {p:.1f}%"))),
                        log_cb=lambda m: self.after(0, lambda: log(m)))
                    self.after(0, lambda: info.configure(
                        text=f"Done · {r['copied']} copied · {len(r['failed'])} failed of {r['total']}"))
                except Exception as e: self.after(0, lambda: log(f"ERROR: {e}"))
            threading.Thread(target=w, daemon=True).start()
        make_button(self.content, "Start Backup", icon="⤓", color="accent", width=180, height=44, command=start).pack(anchor="w", pady=4)

    def _page_format(self):
        tk.Label(self.content, text="⚠  FORMATTING DESTROYS ALL DATA. No drive is selected by default.",
                 bg=C["bg"], fg=C["danger"], font=("Segoe UI Semibold", 10)).pack(anchor="w", pady=(0, 8))
        self._picker(self.content)
        card = tk.Frame(self.content, bg=C["card"], highlightbackground=C["border"], highlightthickness=1)
        card.pack(fill="x", pady=8)
        inner = tk.Frame(card, bg=C["card"]); inner.pack(fill="x", padx=14, pady=12)
        fs_var = tk.StringVar(value="exFAT"); label_var = tk.StringVar(); quick_var = tk.BooleanVar(value=True)
        r1 = tk.Frame(inner, bg=C["card"]); r1.pack(fill="x", pady=3)
        tk.Label(r1, text="File system:", bg=C["card"], fg=C["text_dim"], width=14, anchor="w").pack(side="left")
        for fs in ("FAT32", "exFAT", "NTFS"):
            tk.Radiobutton(r1, text=fs, variable=fs_var, value=fs, bg=C["card"], fg=C["text"],
                           selectcolor=C["input"], activebackground=C["card"]).pack(side="left", padx=6)
        r2 = tk.Frame(inner, bg=C["card"]); r2.pack(fill="x", pady=3)
        tk.Label(r2, text="Volume label:", bg=C["card"], fg=C["text_dim"], width=14, anchor="w").pack(side="left")
        tk.Entry(r2, textvariable=label_var, bg=C["input"], fg=C["text"], insertbackground=C["text"],
                 relief="flat", font=("Segoe UI", 10)).pack(side="left", ipady=4, fill="x", expand=True)
        r3 = tk.Frame(inner, bg=C["card"]); r3.pack(fill="x", pady=3)
        tk.Checkbutton(r3, text="Quick format", variable=quick_var, bg=C["card"], fg=C["text"],
                       selectcolor=C["input"], activebackground=C["card"]).pack(anchor="w")
        out = scrolledtext.ScrolledText(self.content, bg=C["card"], fg=C["text"], bd=0, height=6, font=("Consolas", 9))
        out.pack(fill="both", expand=True, pady=6)
        def log(m):
            try: out.insert(tk.END, m + "\n"); out.see(tk.END)
            except Exception: pass
        def go():
            d = self.selected
            if not d: return messagebox.showinfo(APP_NAME, "Select a device first.")
            if not messagebox.askyesno(APP_NAME,
                    f"⚠ FORMAT {d.letter} ({d.label or d.name}) as {fs_var.get()}?\n\nALL DATA WILL BE ERASED.",
                    icon="warning"): return
            if not messagebox.askyesno(APP_NAME, f"FINAL: Format {d.letter}?"):
                return log("Cancelled.")
            def w():
                Formatter(d).format(fs=fs_var.get(), label=label_var.get(), quick=quick_var.get(),
                                    log_cb=lambda m: self.after(0, lambda: log(m)))
                self.after(0, lambda: self._refresh())
            threading.Thread(target=w, daemon=True).start()
        make_button(self.content, "Format (Destructive)", icon="⌫", color="danger", width=210, height=46, command=go).pack(anchor="w", pady=4)

    def _page_partition(self):
        out = scrolledtext.ScrolledText(self.content, bg=C["card"], fg=C["text"], bd=0, font=("Consolas", 9))
        out.pack(fill="both", expand=True, pady=(0, 8))
        def load():
            out.delete("1.0", tk.END); out.insert(tk.END, "Loading…\n")
            def w():
                rc, o, e = run_ps("$v=Get-CimInstance Win32_LogicalDisk | Select DeviceID,VolumeName,FileSystem,Size,FreeSpace;"
                                  "$d=Get-CimInstance Win32_DiskDrive | Select Index,Model,InterfaceType,MediaType,Size,Status;"
                                  "[pscustomobject]@{v=$v;d=$d} | ConvertTo-Json -Depth 4 -Compress")
                def render():
                    out.delete("1.0", tk.END)
                    if rc != 0: return out.insert(tk.END, e)
                    try: data = json.loads(o)
                    except Exception as ex: return out.insert(tk.END, f"Parse error: {ex}")
                    out.insert(tk.END, "=== Volumes ===\n")
                    for v in (data.get("v") or []):
                        out.insert(tk.END,
                                   f"{str(v.get('DeviceID', '')):4}  {str(v.get('VolumeName') or '—'):<20} "
                                   f"{str(v.get('FileSystem')):<8} {hsize(int(v.get('Size') or 0)):<10} "
                                   f"free {hsize(int(v.get('FreeSpace') or 0))}\n")
                    out.insert(tk.END, "\n=== Physical Disks ===\n")
                    for d in (data.get("d") or []):
                        out.insert(tk.END,
                                   f"[{d.get('Index', '?')}] {d.get('Model', '?')}\n"
                                   f"    {d.get('InterfaceType', '?')}  {d.get('MediaType', '?')}  "
                                   f"{hsize(int(d.get('Size') or 0))}  {d.get('Status', '?')}\n")
                self.after(0, render)
            threading.Thread(target=w, daemon=True).start()
        load()
        row = tk.Frame(self.content, bg=C["bg"]); row.pack(fill="x")
        make_button(row, "Reload", icon="⟳", color="neutral", width=120, height=40, command=load).pack(side="left", padx=(0, 8))
        make_button(row, "Disk Management", icon="▦", color="accent", width=180, height=40,
                    command=lambda: run_cmd(["diskmgmt.msc"])).pack(side="left", padx=8)
        make_button(row, "Device Manager", icon="⚙", color="info", width=170, height=40,
                    command=lambda: run_cmd(["devmgmt.msc"])).pack(side="left", padx=8)

    def _page_health(self):
        self._picker(self.content)
        out = scrolledtext.ScrolledText(self.content, bg=C["card"], fg=C["text"], bd=0, font=("Consolas", 9))
        out.pack(fill="both", expand=True, pady=8)
        def load():
            d = self.selected
            if not d:
                out.delete("1.0", tk.END); return out.insert(tk.END, "Select a device first.")
            out.delete("1.0", tk.END); out.insert(tk.END, f"Loading {d.letter} …\n")
            def w():
                txt = "\n".join(f"{k:>14} : {v}" for k, v in d.d.items())
                txt += "\n\n=== SMART ===\nUnavailable (USB/SD controllers typically do not expose SMART)."
                self.after(0, lambda: (out.delete("1.0", tk.END), out.insert(tk.END, txt)))
            threading.Thread(target=w, daemon=True).start()
        make_button(self.content, "Load Health Info", icon="❤", color="accent", width=200, height=44, command=load).pack(anchor="w", pady=4)

    def _page_history(self):
        out = scrolledtext.ScrolledText(self.content, bg=C["card"], fg=C["text"], bd=0, font=("Consolas", 9))
        out.pack(fill="both", expand=True)
        if not self.history: out.insert(tk.END, "No repairs performed yet.")
        else:
            for h in reversed(self.history): out.insert(tk.END, h + "\n")
        out.configure(state="disabled")

    def _page_reports(self):
        self._picker(self.content)
        info = tk.Label(self.content, text="Generate a report for the selected device.",
                        bg=C["bg"], fg=C["text_dim"], font=("Segoe UI", 9))
        info.pack(anchor="w", pady=(4, 0))
        out = scrolledtext.ScrolledText(self.content, bg=C["card"], fg=C["text"], bd=0, height=8, font=("Consolas", 9))
        out.pack(fill="both", expand=True, pady=6)
        last = {"html": None}
        def gen():
            d = self.selected
            if not d: return messagebox.showinfo(APP_NAME, "Select a device first.")
            def w():
                diag = Diagnostics(d).run_all()
                d_info = {"Drive": d.letter, "Label": d.label or "—", "Name": d.name,
                          "Type": d.drive_type, "File system": d.file_system or "RAW",
                          "Total": hsize(d.total_bytes), "Used": hsize(d.used_bytes),
                          "Free": hsize(d.free_bytes), "Status": d.status}
                html = build_report(d_info, diag, self.history[-20:])
                self.after(0, lambda: (last.update({"html": html}),
                                       out.delete("1.0", tk.END),
                                       out.insert(tk.END, html[:1600] + "\n…"),
                                       info.configure(text=f"Report generated ({len(diag)} findings).")))
            threading.Thread(target=w, daemon=True).start()
        def save():
            if not last["html"]: return messagebox.showinfo(APP_NAME, "Generate a report first.")
            p = filedialog.asksaveasfilename(defaultextension=".html",
                                             filetypes=[("HTML", "*.html"), ("Text", "*.txt")])
            if not p: return
            try:
                with open(p, "w", encoding="utf-8") as f:
                    if p.lower().endswith(".txt"): f.write(re.sub(r"<[^>]+>", "", last["html"]))
                    else: f.write(last["html"])
                info.configure(text=f"Saved: {p}")
                if messagebox.askyesno(APP_NAME, "Open now?"):
                    try: os.startfile(p)
                    except Exception: pass
            except Exception as e: messagebox.showerror(APP_NAME, str(e))
        row = tk.Frame(self.content, bg=C["bg"]); row.pack(fill="x")
        make_button(row, "Generate", icon="◱", color="accent", width=140, height=40, command=gen).pack(side="left", padx=(0, 8))
        make_button(row, "Save / Export", icon="💾", color="neutral", width=170, height=40, command=save).pack(side="left")

    def _page_settings(self):
        card = tk.Frame(self.content, bg=C["card"], highlightbackground=C["border"], highlightthickness=1)
        card.pack(fill="x", pady=8)
        inner = tk.Frame(card, bg=C["card"]); inner.pack(fill="x", padx=14, pady=12)
        tk.Label(inner, text="Logs directory:", bg=C["card"], fg=C["text_dim"]).pack(anchor="w")
        log_dir = os.path.join(os.path.expanduser("~"), "USB_SD_CARD_REPAIR_PRO", "logs")
        tk.Label(inner, text=log_dir, bg=C["card"], fg=C["text"]).pack(anchor="w")
        tk.Label(inner, text=f"Administrator: {'YES' if is_admin() else 'NO'}",
                 bg=C["card"], fg=C["success"] if is_admin() else C["warning"]).pack(anchor="w", pady=(8, 0))

    def _page_about(self):
        card = tk.Frame(self.content, bg=C["card"], highlightbackground=C["border"], highlightthickness=1)
        card.pack(fill="x", pady=8)
        inner = tk.Frame(card, bg=C["card"]); inner.pack(fill="x", padx=20, pady=16)
        tk.Label(inner, text=APP_NAME, bg=C["card"], fg=C["accent"], font=("Segoe UI Black", 16)).pack(anchor="w")
        tk.Label(inner, text=f"Version {APP_VERSION}", bg=C["card"], fg=C["text_dim"]).pack(anchor="w", pady=(0, 10))
        tk.Label(inner, text="Professional storage repair toolkit for USB / SD / external drives.",
                 bg=C["card"], fg=C["text"]).pack(anchor="w", pady=(0, 12))
        tk.Label(inner, text="DEVELOPED BY:", bg=C["card"], fg=C["text_dim"],
                 font=("Segoe UI", 8)).pack(anchor="w")
        tk.Label(inner, text=DEVELOPER, bg=C["card"], fg=C["text"],
                 font=("Segoe UI Semibold", 13)).pack(anchor="w", pady=(0, 6))
        for w in WEBSITES:
            tk.Label(inner, text=w, bg=C["card"], fg=C["info"], font=("Segoe UI", 10)).pack(anchor="w")
        tk.Label(inner, text=("\nSAFETY: This tool prioritizes data protection. "
                              "It will never format, overwrite partitions, or delete data automatically. "
                              "Physical hardware damage cannot be repaired by software."),
                 bg=C["card"], fg=C["warning"], wraplength=800, justify="left",
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(14, 0))


def main():
    try:
        app = App()
        # If user denied UAC, warn once the window is up
        if not _is_admin_now():
            app.after(500, lambda: messagebox.showwarning(
                APP_NAME,
                "Running WITHOUT administrator privileges.\n\n"
                "Repair / Format / CHKDSK /f operations require Administrator.\n"
                "Close and run again, or use the Elevate button."))
        app.mainloop()
    except Exception as e:
        import traceback; traceback.print_exc()
        try: messagebox.showerror(APP_NAME, f"Fatal: {e}")
        except Exception: pass
        sys.exit(1)


if __name__ == "__main__":
    main()
