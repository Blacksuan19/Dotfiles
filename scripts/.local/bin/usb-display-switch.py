#!/usr/bin/env python3
"""USB-triggered display handoff between two computers sharing a monitor.

Run normally to watch; --dry-run logs actions without changing displays.
Stop automatic switching: systemctl --user disable --now usb-display-switch.service
"""
import argparse
import logging
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HUB = tuple(os.environ.get("USB_DISPLAY_HUB", "0bda:5423").lower().split(":"))
MONITOR_SERIAL = os.environ.get("USB_DISPLAY_MONITOR_SERIAL")
INTERNAL = os.environ.get("USB_DISPLAY_INTERNAL", "eDP-1")
EXTERNAL = os.environ.get("USB_DISPLAY_EXTERNAL", "HDMI-A-1")
LOCAL_INPUT = os.environ.get("USB_DISPLAY_LOCAL_INPUT", "0x11")
OTHER_INPUT = os.environ.get("USB_DISPLAY_OTHER_INPUT", "0x1b")
LOG = logging.getLogger("usb-display-switch")


def hub_present(root=Path("/sys/bus/usb/devices")):
    for device in root.iterdir():
        try:
            if ((device / "idVendor").read_text().strip().lower(),
                    (device / "idProduct").read_text().strip().lower()) == HUB:
                return True
        except (OSError, UnicodeError):
            continue
    return False


def execute(args, dry_run=False):
    LOG.info("%s%s", "DRY RUN: " if dry_run else "", " ".join(args))
    if not dry_run:
        subprocess.run(args, check=True, timeout=30)


def handoff(to_external, run=execute, sleep=time.sleep):
    # Always enable the destination before disabling the source. A failed
    # command aborts, leaving the source display enabled where possible.
    if to_external:
        run(["kscreen-doctor", f"output.{EXTERNAL}.enable"])
        sleep(2)
        run(["ddcutil", "--sn", MONITOR_SERIAL, "setvcp", "60", LOCAL_INPUT])
        run(["kscreen-doctor", f"output.{INTERNAL}.disable"])
    else:
        run(["kscreen-doctor", f"output.{INTERNAL}.enable"])
        run(["ddcutil", "--sn", MONITOR_SERIAL, "setvcp", "60", OTHER_INPUT])
        run(["kscreen-doctor", f"output.{EXTERNAL}.disable"])


class Debouncer:
    def __init__(self, delay=1.5):
        self.delay = delay
        self.candidate = None
        self.since = 0.0

    def update(self, state, now):
        if state != self.candidate:
            self.candidate, self.since = state, now
        return state if now - self.since >= self.delay else None


def watch(dry_run=False):
    for tool in ("kscreen-doctor", "ddcutil"):
        if not shutil.which(tool):
            raise RuntimeError(f"Required command not found: {tool}")
    debounce = Debouncer()
    applied = None
    retry_after = 0.0
    LOG.info("Watching USB hub %s:%s", *HUB)
    while True:
        now = time.monotonic()
        state = debounce.update(hub_present(), now)
        if state is not None and state != applied and now >= retry_after:
            LOG.info("Selecting %s", EXTERNAL if state else INTERNAL)
            try:
                handoff(state, run=lambda args: execute(args, dry_run))
                applied = state
                LOG.info("Handoff commands completed")
            except (subprocess.SubprocessError, OSError) as exc:
                LOG.error("Handoff failed; retrying in 15 seconds: %s", exc)
                applied = None
                retry_after = time.monotonic() + 15
        time.sleep(0.5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if not MONITOR_SERIAL:
        parser.error("Set USB_DISPLAY_MONITOR_SERIAL to the serial reported by ddcutil detect.")
    if len(HUB) != 2:
        parser.error("Set USB_DISPLAY_HUB to a vendor:product USB ID.")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        watch(args.dry_run)
    except KeyboardInterrupt:
        return 0
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        LOG.error("%s", exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
