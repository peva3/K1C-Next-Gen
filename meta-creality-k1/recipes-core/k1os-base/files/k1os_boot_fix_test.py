#!/usr/bin/env python3
"""Host-side tests for k1os-boot-fix (no printer, no real network).

    python3 k1os_boot_fix_test.py <k1os-boot-fix>

Starts a fake Moonraker HTTP server on 127.0.0.1 and checks warm-reboot MCU
recovery and first-boot load-cell zeroing.
"""
from __future__ import annotations

import http.server
import importlib.machinery
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import threading
import urllib.parse

SCRIPT = os.path.abspath(sys.argv[1])
loader = importlib.machinery.SourceFileLoader("k1os_boot_fix", SCRIPT)
spec = importlib.util.spec_from_loader("k1os_boot_fix", loader)
mod = importlib.util.module_from_spec(spec)
loader.exec_module(mod)

FAILS = []
CHECKS = 0


def check(what, cond, detail=""):
    global CHECKS
    CHECKS += 1
    if cond:
        print("ok   %s" % what)
    else:
        FAILS.append(what)
        print("FAIL %s%s" % (what, (": " + str(detail)) if detail else ""))


CONFIG_TEMPLATE = """[mcu]
serial: /dev/ttyS7

#*# <---------------------- SAVE_CONFIG ---------------------->
#*# DO NOT EDIT THIS BLOCK OR BELOW. The contents are auto-generated.
#*#
#*# [load_cell_probe]
#*# counts_per_gram = 116.71463
"""

CONFIG_SAVED = """[mcu]
serial: /dev/ttyS7

#*# <---------------------- SAVE_CONFIG ---------------------->
#*# DO NOT EDIT THIS BLOCK OR BELOW. The contents are auto-generated.
#*#
#*# [load_cell_probe]
#*# counts_per_gram = 116.71463
#*# reference_tare_counts = 169576, -417769, 15719, -361434
#*#
#*# [bed_mesh default]
#*# version = 1
"""


class State:
    def __init__(self):
        self.info = {"state": "ready", "state_message": "Printer is ready"}
        self.print_state = "standby"
        self.scripts = []
        self.restarts = 0
        self.config = None
        self.saved_text = CONFIG_SAVED

    def reset(self):
        self.__init__()


S = State()


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/printer/info":
            self._send({"result": S.info})
        elif parsed.path == "/printer/objects/query":
            self._send({"result": {"status": {"print_stats": {"state": S.print_state}}}})
        else:
            self._send({"error": "not found"}, 404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)
        if parsed.path == "/printer/gcode/script":
            q = urllib.parse.parse_qs(parsed.query)
            script = q.get("script", [""])[0]
            S.scripts.append(script)
            if "LOAD_CELL_CALIBRATE" in script:
                pass
            elif script == "SAVE_CONFIG" and S.config:
                open(S.config, "w", encoding="utf-8").write(S.saved_text)
            self._send({"result": "ok"})
        elif parsed.path == "/printer/firmware_restart":
            S.restarts += 1
            self._send({"result": "ok"})
        else:
            self._send({"error": "not found"}, 404)


httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
port = httpd.server_address[1]
thread = threading.Thread(target=httpd.serve_forever, daemon=True)
thread.start()
BASE = "http://127.0.0.1:%d" % port
TMP = tempfile.mkdtemp(prefix="k1os-boot-fix-test-")

try:
    # 1. Warm-reboot MCU shutdown: one FIRMWARE_RESTART, then ready.
    S.reset()
    S.info = {"state": "error",
              "state_message": "Can not update MCU 'mcu' config as it is shutdown"}
    restarted = []

    def on_restart(_base):
        restarted.append(True)
        S.info = {"state": "ready", "state_message": "Printer is ready"}
        return {"result": "ok"}

    info = mod.recover_mcu(BASE, timeout=2.0, poll=0.01, delay=0.0,
                           attempts=2, post_restart=on_restart,
                           sleep=lambda _s: None)
    check("recovery: FIRMWARE_RESTART issued once", len(restarted) == 1, restarted)
    check("recovery: Klipper ready afterwards", info.get("state") == "ready", info)

    # 2. Unrelated Klipper error is left alone.
    S.reset()
    S.info = {"state": "shutdown",
              "state_message": "MCU 'mcu' shutdown: Timer too close"}
    info = mod.recover_mcu(BASE, timeout=2.0, poll=0.01, delay=0.0,
                           attempts=2, post_restart=lambda _b: restarted.append("bad"),
                           sleep=lambda _s: None)
    check("unrelated error: no FIRMWARE_RESTART", len(restarted) == 1, restarted)
    check("unrelated error: state reported", info.get("state") == "shutdown", info)

    # Warm-reboot recovery settle logic and message helpers.
    class Fake:
        """A clock that only sleep() moves, and Klipper's state as a function of it."""
        def __init__(self, state_at): self.t = 0.0; self.state_at = state_at; self.restarts = []
        def info(self, _b): return self.state_at(self)
        def restart(self, _b): self.restarts.append(self.t)
        def sleep(self, s): self.t += s
        def run(self, timeout=90):
            return mod.recover_mcu("http://x", timeout, 1.0, 2.0, 2,
                                   post_restart=self.restart, info_fn=self.info,
                                   sleep=self.sleep, clock=lambda: self.t)
    ERR = {"state": "error", "state_message": "Can not update MCU 'mcu' config as it is shutdown"}
    READY = {"state": "ready", "state_message": "Printer is ready"}
    f = Fake(lambda s: ERR if not s.restarts or s.t < s.restarts[0] + 5 else ({} if s.t < s.restarts[0] + 8 else READY))
    out = f.run()
    check("old error: one restart only", len(f.restarts) == 1, f.restarts)
    check("old error: ready afterwards", out.get("state") == "ready", out)
    f = Fake(lambda s: ERR if not s.restarts or s.t >= s.restarts[0] + 4 and len(s.restarts) == 1 else ({"state": "startup"} if s.t < s.restarts[-1] + 4 else READY))
    out = f.run()
    check("new error: second restart", len(f.restarts) == 2 and f.restarts[1] - f.restarts[0] < mod.SETTLE, f.restarts)
    check("new error: ready afterwards", out.get("state") == "ready", out)
    f = Fake(lambda s: ERR); f.run()
    check("no effect: two restarts, settle time apart", len(f.restarts) == 2 and f.restarts[1] - f.restarts[0] >= mod.SETTLE, f.restarts)
    check("message: MCU named", mod.shutdown_mcu("Can not update MCU 'nozzle_mcu' config as it is shutdown\nOnce the...") == "nozzle_mcu")
    check("message: runtime shutdown ignored", mod.shutdown_mcu("MCU 'mcu' shutdown: Timer too close") is None)
    check("message: log line ignored", mod.shutdown_mcu("MCU 'mcu' is in a shutdown state - attempting reset") is None)

    # 3. First-boot tare: commands sent, config saved, marker removed.
    S.reset()
    cfg = os.path.join(TMP, "printer.cfg")
    marker = os.path.join(TMP, ".k1os-tare-pending")
    open(cfg, "w", encoding="utf-8").write(CONFIG_TEMPLATE)
    open(marker, "w", encoding="utf-8").write("fresh\n")
    S.config = cfg

    def fake_post(base, script, timeout=30.0):
        S.scripts.append(script)
        if script == "SAVE_CONFIG":
            open(cfg, "w", encoding="utf-8").write(CONFIG_SAVED)
        return {"result": "ok"}

    ok = mod.run_first_tare(BASE, marker, cfg, timeout=2.0, poll=0.01,
                            tare_delay=0.0, attempts=2,
                            post_script_fn=fake_post,
                            state_fn=lambda _b: S.print_state,
                            info_fn=lambda _b: S.info,
                            sleep=lambda _s: None)
    check("tare: completed", ok is True)
    check("tare: commands sent",
          S.scripts[:2] == ["LOAD_CELL_CALIBRATE TARE=true SAVE=true", "SAVE_CONFIG"],
          S.scripts)
    check("tare: saved config accepted", mod.tare_saved(cfg) is True)
    check("tare: pending marker removed", not os.path.exists(marker))
    check("tare: console confirmation sent",
          any("first-boot load-cell zero saved" in s for s in S.scripts[2:]), S.scripts)

    # 4. Already saved: no commands, marker cleared.
    S.reset()
    open(cfg, "w", encoding="utf-8").write(CONFIG_SAVED)
    open(marker, "w", encoding="utf-8").write("fresh\n")
    ok = mod.run_first_tare(BASE, marker, cfg, timeout=2.0, poll=0.01,
                            tare_delay=0.0, attempts=2,
                            sleep=lambda _s: None)
    check("already saved: no G-code sent", S.scripts == [], S.scripts)
    check("already saved: marker removed", not os.path.exists(marker))

    # 5. A print in progress defers tare and keeps the marker.
    S.reset()
    open(cfg, "w", encoding="utf-8").write(CONFIG_TEMPLATE)
    open(marker, "w", encoding="utf-8").write("fresh\n")
    S.print_state = "printing"
    ok = mod.run_first_tare(BASE, marker, cfg, timeout=2.0, poll=0.01,
                            tare_delay=0.0, attempts=2,
                            post_script_fn=lambda base, script, timeout=30.0:
                                (S.scripts.append(script), {"result": "ok"})[1],
                            state_fn=lambda _b: S.print_state,
                            info_fn=lambda _b: S.info,
                            sleep=lambda _s: None)
    check("printing: tare deferred", ok is False)
    check("printing: no G-code sent", S.scripts == [], S.scripts)
    check("printing: marker kept", os.path.exists(marker))

    # 6. CLI main: ready + no marker exits quickly without touching anything.
    S.reset()
    S.info = {"state": "ready", "state_message": "Printer is ready"}
    rc = mod.main(["--url", BASE, "--marker", os.path.join(TMP, "absent"),
                   "--config", cfg, "--timeout", "2", "--poll", "0.01"])
    check("cli: exits 0 when idle", rc == 0, rc)
    check("cli: no commands when idle", S.scripts == [], S.scripts)

    # 7. CLI main: warm-reboot recovery through the fake HTTP API.
    S.reset()
    S.info = {"state": "error",
              "state_message": "Can not update MCU 'mcu' config as it is shutdown"}

    def restart_cli():
        S.restarts += 1
        S.info = {"state": "ready", "state_message": "Printer is ready"}

    # patch module-level post_firmware_restart via a tiny local wrapper
    orig_restart = mod.post_firmware_restart
    mod.post_firmware_restart = lambda base, timeout=15.0: (restart_cli(), {"result": "ok"})[1]
    try:
        rc = mod.main(["--url", BASE, "--marker", os.path.join(TMP, "absent"),
                       "--config", cfg, "--timeout", "2", "--poll", "0.01",
                       "--recovery-delay", "0"])
    finally:
        mod.post_firmware_restart = orig_restart
    check("cli recovery: exit 0", rc == 0, rc)
    check("cli recovery: restarted once", S.restarts == 1, S.restarts)
    check("cli recovery: console notice sent",
          any("MCU mcu recovered after a warm restart" in s for s in S.scripts), S.scripts)

    check("tare_saved: respects SAVE_CONFIG sections",
          mod.tare_saved(cfg) is False)
finally:
    httpd.shutdown()
    httpd.server_close()
    shutil.rmtree(TMP, ignore_errors=True)

print("k1os_boot_fix: %d checks, %d failed" % (CHECKS, len(FAILS)))
sys.exit(1 if FAILS else 0)
