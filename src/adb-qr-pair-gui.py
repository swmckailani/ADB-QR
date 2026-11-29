#!/usr/bin/env python3
"""GUI ADB Connect — klik tombol, QR tampil di jendela, HP tinggal scan."""

import json
import os
import queue
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

import qrcode
from PIL import Image, ImageTk


def app_dir():
    # Saat di-freeze PyInstaller, __file__ menunjuk folder temp ekstraksi.
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


# Config disimpan di %APPDATA% supaya tidak perlu diedit manual oleh user.
CONFIG_DIR = os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")), "ADB Connect"
)
CONFIG = os.path.join(CONFIG_DIR, "config.json")

SERVICE_RE = re.compile(
    r"^(?P<name>\S+)\s+_adb-tls-(?P<kind>pairing|connect)\._tcp\s+"
    r"(?P<host>\S+):(?P<port>\d+)\s*$"
)


def find_adb():
    # 1. adb.exe yang ikut dibundling di folder aplikasi (prioritas utama).
    bundled = os.path.join(app_dir(), "adb.exe")
    if os.path.isfile(bundled):
        return bundled
    env = os.environ.get("ADB")
    if env:
        return env
    found = shutil.which("adb")
    if found:
        return found
    local = os.path.join(
        os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk", "platform-tools", "adb.exe"
    )
    if os.path.isfile(local):
        return local
    return None


def run(args):
    return subprocess.run(
        args, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )


def mdns_services(adb):
    proc = run([adb, "mdns", "services"])
    out = []
    for line in (proc.stdout or "").splitlines():
        m = SERVICE_RE.match(line.strip())
        if m:
            out.append(m.groupdict())
    return out


def read_config():
    cfg = {}
    if os.path.isfile(CONFIG):
        try:
            with open(CONFIG, "r", encoding="utf-8") as fh:
                cfg = json.load(fh)
        except Exception:
            cfg = {}
    return cfg


def write_config(**values):
    cfg = read_config()
    cfg.update({k: str(v) for k, v in values.items() if v})
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(CONFIG, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=2)


def detect_ips():
    """Kembalikan daftar IP perangkat di jaringan lokal dari tabel ARP."""
    ips = []
    try:
        out = subprocess.run(
            ["arp", "-a"], capture_output=True, text=True,
            encoding="utf-8", errors="replace", creationflags=0x08000000,
        ).stdout or ""
        for line in out.splitlines():
            m = re.match(r"\s*(\d+\.\d+\.\d+\.\d+)\s+[0-9a-fA-F-]{17}\s+\w+", line)
            ip = m.group(1) if m else ""
            if (
                ip
                and not ip.endswith(".1")
                and not ip.startswith(("224.", "239.", "255."))
                and ip not in ips
            ):
                ips.append(ip)
    except Exception:
        pass
    return ips


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("ADB Connect")
        self.root.geometry("360x560")
        self.root.resizable(False, False)

        self.adb = find_adb()
        self.q = queue.Queue()
        self.running = False
        self.stop_evt = threading.Event()
        self.photo = None
        self.name = None
        self.password = None

        frm = ttk.Frame(root, padding=14)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="ADB Connect", font=("Segoe UI", 16, "bold")).pack()
        ttk.Label(
            frm,
            text="HP: Developer options > Wireless debugging > Pair device with QR code",
            wraplength=330,
            justify="center",
            font=("Segoe UI", 9),
        ).pack(pady=(4, 10))

        # Pilih IP HP (auto-detect dari ARP; bisa diketik manual juga)
        cfg = read_config()
        detected = detect_ips()
        choices = []
        for ip in detected:
            if ip not in choices:
                choices.append(ip)
        saved = cfg.get("HOST", "")
        if saved and saved not in choices:
            choices.insert(0, saved)
        if not choices:
            choices = [""]

        ttk.Label(frm, text="IP HP (pilih / ketik):", font=("Segoe UI", 9)).pack()
        self.ip_var = tk.StringVar(value=choices[0])
        self.ip_combo = ttk.Combobox(
            frm, textvariable=self.ip_var, values=choices, state="normal"
        )
        self.ip_combo.pack(fill="x", pady=(0, 8))
        ttk.Button(
            frm, text="Refresh IP", command=self.refresh_ips, width=14
        ).pack(pady=(0, 8))

        self.btn = ttk.Button(frm, text="Buat QR & Tunggu Scan", command=self.start)
        self.btn.pack(fill="x")

        self.qr_lbl = tk.Label(frm, text="QR akan tampil di sini", fg="gray")
        self.qr_lbl.pack(pady=12)

        self.status = tk.StringVar(value="Siap. Klik tombol untuk mulai.")
        ttk.Label(frm, textvariable=self.status, wraplength=390, justify="center").pack()

        log_frame = ttk.LabelFrame(frm, text="Log", padding=4)
        log_frame.pack(fill="both", expand=True, pady=(10, 0))
        self.log = tk.Text(log_frame, height=10, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True)

        ttk.Button(frm, text="Tutup", command=root.destroy).pack(fill="x", pady=(8, 0))

        self.root.after(120, self.pump)

    def refresh_ips(self):
        ips = detect_ips()
        if not ips:
            self.say("Tidak ada IP terdeteksi. Pastikan HP satu WiFi dengan PC.")
            return
        self.ip_combo["values"] = ips
        self.ip_var.set(ips[0])
        self.say(f"IP terdeteksi: {', '.join(ips)}")

    def say(self, msg):
        self.log.config(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.config(state="disabled")
        self.status.set(msg)

    def show_qr(self, payload):
        img = qrcode.make(payload).convert("RGB")
        # Ukuran tetap 200x200 px supaya muat di jendela
        img = img.resize((200, 200), Image.Resampling.NEAREST)
        self.photo = ImageTk.PhotoImage(img)
        self.qr_lbl.config(image=self.photo, text="", fg="black")

    def start(self):
        if self.running:
            return
        if not self.adb:
            messagebox.showerror(
                "ADB tidak ditemukan",
                "Letakkan adb.exe di folder aplikasi, atau pasang Android platform-tools.",
            )
            return
        host = self.ip_var.get().strip()
        if not host or not re.match(r"^\d+\.\d+\.\d+\.\d+$", host):
            messagebox.showerror("IP HP", "Pilih / ketik IP HP yang benar dulu.")
            return
        write_config(HOST=host)
        self.running = True
        self.stop_evt.clear()
        self.pair_target = None
        self.btn.config(state="disabled", text="Menunggu scan HP...")
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.qr_lbl.config(image="", text="Menyiapkan QR...", fg="gray")

        self.name = "adb-qr-" + secrets.token_hex(3)
        self.password = str(secrets.randbelow(900000) + 100000)
        payload = f"WIFI:T:ADB;S:{self.name};P:{self.password};;"
        self.show_qr(payload)
        self.say("QR siap. Scan dari HP sekarang, lalu tunggu dialog port pairing...")

        t = threading.Thread(target=self.worker, daemon=True)
        t.start()

    def wait_for(self, kind, timeout=300):
        deadline = time.time() + timeout
        while time.time() < deadline and not self.stop_evt.is_set():
            for svc in mdns_services(self.adb):
                if svc["kind"] == kind and svc["name"] == self.name:
                    return svc
            time.sleep(0.3)
        return None

    def ask_pair_port(self):
        """Dipanggil di UI thread setelah HP scan QR."""
        cfg = read_config()
        host = cfg.get("HOST", "192.168.1.3")
        pair_port = simpledialog.askstring(
            "Port Pairing",
            "HP sudah scan QR?\n"
            "Sekarang lihat di layar HP: menu pairing menampilkan PORT PAIRING.\n"
            "Ketik di sini (misal 37377):",
            initialvalue=cfg.get("PPAIR", ""),
            parent=self.root,
        )
        if not pair_port or not str(pair_port).isdigit():
            self.q.put(("error", "Dibatalkan / port bukan angka."))
            return
        write_config(HOST=host, PPAIR=str(pair_port))
        self.pair_target = f"{host}:{pair_port}"
        self.q.put(("log", f"Pairing ke {self.pair_target}..."))
        self.q.put(("pair_ready", ""))

    def ask_connect_port(self):
        """Minta PORT KONEKSI sekali; disimpan otomatis untuk sesi berikutnya."""
        cfg = read_config()
        pconn = simpledialog.askstring(
            "Port Koneksi",
            "Lihat di layar HP: menu Wireless debugging\n"
            "baris 'IP address & Port' (BUKAN port QR).\n"
            "Ketik port koneksinya (misal 41051):",
            initialvalue=cfg.get("PCONN", ""),
            parent=self.root,
        )
        if not pconn or not str(pconn).isdigit():
            self.q.put(("error", "Dibatalkan / port bukan angka."))
            return
        write_config(PCONN=str(pconn))
        self.q.put(("log", f"Port koneksi disimpan: {pconn}"))

    def worker(self):
        try:
            run([self.adb, "start-server"])

            # Tunggu HP scan: cek mDNS sebentar. Kalau tidak ada, minta port manual.
            pairing = self.wait_for("pairing", 20)
            if pairing:
                target = f"{pairing['host']}:{pairing['port']}"
                self.q.put(("log", f"Pairing ditemukan via mDNS: {target}"))
            else:
                self.q.put(("log", "mDNS tidak terdeteksi. Minta port pairing dari HP..."))
                self.root.after(0, self.ask_pair_port)
                # Tunggu sampai pair_target tersedia atau dialog dibatalkan
                deadline = time.time() + 300
                while time.time() < deadline and not self.stop_evt.is_set():
                    if getattr(self, "pair_target", None):
                        break
                    time.sleep(0.2)
                target = getattr(self, "pair_target", None)
                if not target:
                    return

            proc = run([self.adb, "pair", target, self.password])
            if proc.returncode != 0:
                self.q.put(("error", "adb pair gagal: " + (proc.stderr or proc.stdout).strip()))
                return
            self.q.put(("log", "Pairing berhasil."))

            # Coba dulu apakah adb sudah otomatis connect (beberapa HP/adb melakukan ini)
            devices = run([self.adb, "devices"]).stdout or ""
            if re.search(r"\bdevice\b", devices):
                self.q.put(("done", devices.strip()))
                return

            # Port koneksi: mDNS dulu, lalu config, terakhir minta lewat dialog.
            cfg = read_config()
            host = cfg.get("HOST", "")
            connect = self.wait_for("connect", 3)
            if connect:
                addr = f"{connect['host']}:{connect['port']}"
            elif cfg.get("PCONN"):
                addr = f"{host}:{cfg['PCONN']}"
            else:
                self.root.after(0, self.ask_connect_port)
                deadline = time.time() + 300
                while time.time() < deadline and not self.stop_evt.is_set():
                    pconn = read_config().get("PCONN", "")
                    if pconn:
                        break
                    time.sleep(0.2)
                pconn = read_config().get("PCONN", "")
                if not pconn:
                    return
                addr = f"{host}:{pconn}"
            write_config(PCONN=addr.split(":")[-1])

            self.q.put(("log", f"Menghubungkan ke {addr}..."))
            run([self.adb, "connect", addr])
            devices = run([self.adb, "devices", "-l"]).stdout or ""
            self.q.put(("done", devices.strip()))
        except Exception as exc:
            self.q.put(("error", str(exc)))

    def pump(self):
        try:
            while True:
                kind, msg = self.q.get_nowait()
                if kind == "log":
                    self.say(msg)
                elif kind == "error":
                    self.say("ERROR: " + msg)
                    messagebox.showerror("ADB Connect", msg)
                    self.finish()
                elif kind == "pair_ready":
                    pass  # sinyal internal: dialog port sudah dijawab
                elif kind == "done":
                    self.say("Selesai!\n" + msg)
                    self.finish()
        except queue.Empty:
            pass
        self.root.after(120, self.pump)

    def finish(self):
        self.running = False
        self.stop_evt.set()
        self.btn.config(state="normal", text="Buat QR & Tunggu Scan")


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
