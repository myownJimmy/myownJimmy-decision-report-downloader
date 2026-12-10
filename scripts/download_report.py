#!/usr/bin/env python3
"""Orchestrate: log into the FineReport decision system, open each configured
report, set the date range once, export via Excel > 原样导出, and save files locally.

Reads credentials and the report LIST from config_manager.py's config file.
Dynamic @eN refs are resolved by visible label through bsk_util.

On success prints one line per report:  OK: <path> (<bytes> bytes)
and a final summary:  DOWNLOADED_COUNT=<n>
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bsk_util as B

CONFIG_PATH = Path.home() / ".workbuddy" / "decision-report-downloader" / "config.json"


def load_config():
    if not CONFIG_PATH.exists():
        raise RuntimeError("config missing; run config_manager.py init first")
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if not cfg.get("reports"):
        raise RuntimeError(
            "no reports configured; use config_manager.py report add <path> "
            "or init --report <path>"
        )
    return cfg


def resolve_path(path, download_dir):
    d = os.path.expanduser(download_dir)
    Path(d).mkdir(parents=True, exist_ok=True)
    return str(Path(d) / path)


def stamp_filename(filename, enabled=True):
    """Insert a download-time timestamp before the extension.

    e.g. 品牌销售出货总表.xlsx -> 品牌销售出货总表_20261209_183944.xlsx
    Timestamp format: YYYYMMDD_HHMMSS. Disable via config download.timestamp=false.
    """
    if not enabled:
        return filename
    p = Path(filename)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{p.stem}_{ts}{p.suffix}"


def is_logged_in(text):
    """Already logged in when the directory tree / system title is present."""
    return ("数据决策系统" in text) and ("数字指标" in text or "系统管理" in text)


def try_login(cfg):
    """Fill and submit the login form when present. Returns observation text."""
    text, _ = B.observe()
    if is_logged_in(text):
        return text

    textboxes = [m for line in text.splitlines() for m in B._REF_RE.findall(line)
                 if m[1] == "textbox"]
    if len(textboxes) >= 2:
        user_ref, pass_ref = textboxes[0][0], textboxes[1][0]
    elif len(textboxes) == 1:
        user_ref, pass_ref = textboxes[0][0], None
    else:
        raise RuntimeError("login form not recognized; inspect page and handle manually")

    B.run(["fill", user_ref, "--value", cfg["account"]])
    if pass_ref:
        B.run(["fill", pass_ref, "--value", cfg["password"]])

    login_btn = B.find_ref("登录", role="button") or B.find_ref("登 录", role="button")
    if login_btn:
        B.run(["click", login_btn])
    else:
        B.run(["press", "Enter", "--ref", pass_ref or user_ref])
    time.sleep(3)
    B.run(["sync"])
    text, _ = B.observe()
    if not is_logged_in(text):
        raise RuntimeError("login did not succeed; verify credentials / handle captcha")
    return text


def expand_and_open(report):
    """Expand each directory level in order, then open the report tab.

    `report` has {groups: [...], name: str}. Groups that are already visible
    are skipped, which keeps this idempotent across multiple reports.
    """
    groups = report.get("groups", [])
    name = report["name"]

    for idx, group in enumerate(groups):
        text, _ = B.observe()
        next_marker = groups[idx + 1] if idx + 1 < len(groups) else name
        if next_marker in text:
            continue
        # Click this level's tree node to expand it.
        if B.find_ref(group, role="button", text=text):
            B.click_label(group, role="button")
            time.sleep(1)
            B.run(["sync"])

    # Open the report (first match = tree node; tab label appears later).
    text, _ = B.observe()
    B.click_label(name, role="button", nth=0)
    time.sleep(2)
    B.run(["sync"])


def apply_dates(cfg):
    date_cfg = cfg.get("date", {})
    mode = date_cfg.get("mode", "system_default")
    if mode != "custom":
        # system_default: keep the system's pre-filled range.
        # ask_each_run is resolved by the SKILL.md flow before calling this script.
        return
    start, end = date_cfg.get("start"), date_cfg.get("end")
    if not (start and end):
        raise RuntimeError("date.mode=custom requires date.start and date.end")

    text, _ = B.observe()
    textboxes = [m for line in text.splitlines() for m in B._REF_RE.findall(line)
                 if m[1] == "textbox"]
    if len(textboxes) < 2:
        # Some reports (e.g. 总长日报 series) are single-day queries with only
        # one date box pre-filled by the system. There is no start/end pair to
        # set, so keep the system default rather than failing the whole run.
        if len(textboxes) == 1:
            print("  (single date box detected; keeping system default date)",
                  flush=True)
            return
        raise RuntimeError("date inputs not found")
    start_ref, end_ref = textboxes[0][0], textboxes[1][0]
    B.run(["fill", start_ref, "--value", start])
    B.run(["press", "Enter", "--ref", start_ref])
    B.run(["fill", end_ref, "--value", end])
    B.run(["press", "Enter", "--ref", end_ref])
    time.sleep(1)


def run_query():
    B.click_label("查询", role="button")
    # Wait for the result table to render.
    B.wait_for_label("导出", role="button", timeout=90)
    time.sleep(3)
    B.run(["sync"])


def export_exact(out_path):
    # The export dropdown is transient: a `sync` re-capture closes it, so use
    # passive `observe` between steps. Retry opening the menu a few times —
    # the first click after a query can be swallowed while the table settles.
    excel_ok = False
    for attempt in range(3):
        B.click_label("导出", role="button")
        time.sleep(1.5)
        if B.find_ref("Excel", role="button") or B.all_refs("Excel", role="button"):
            excel_ok = True
            break
    if not excel_ok:
        raise RuntimeError("Excel menu item not found")

    B.hover_label("Excel", role="button")
    time.sleep(1.5)
    exact_refs = B.all_refs("原样导出", role="button")
    if not exact_refs:
        # Hover may need to hit a different Excel duplicate to open the submenu.
        for excel in B.all_refs("Excel", role="button"):
            try:
                B.run(["hover", excel])
                time.sleep(1)
            except RuntimeError:
                continue
            exact_refs = B.all_refs("原样导出", role="button")
            if exact_refs:
                break
    if not exact_refs:
        raise RuntimeError("原样导出 menu item not found")

    last_err = None
    for ref in exact_refs:
        try:
            return B.run(["download", ref, "--out", out_path, "--timeout", "180000", "--overwrite"])
        except RuntimeError as e:
            last_err = e
            continue
    raise last_err


def download_one(report, cfg, out_override=None):
    """Open, query, and export a single report. Returns its local path."""
    name = report["name"]
    filename = report.get("filename") or f"{name}.xlsx"
    dl_cfg = cfg.get("download", {})
    # Append a timestamp to the local filename so each run is distinguishable.
    # An explicit --out is treated as a final path and is left untouched.
    if out_override is None:
        filename = stamp_filename(filename, dl_cfg.get("timestamp", True))
    out = out_override or resolve_path(filename, dl_cfg["dir"])
    Path(out).parent.mkdir(parents=True, exist_ok=True)

    expand_and_open(report)
    # Date inputs live inside the report page, so they only exist AFTER the
    # report tab has been opened. Applying them earlier (on the home page)
    # fails with "date inputs not found". Re-applying per report is harmless.
    apply_dates(cfg)
    run_query()
    export_exact(out)

    size = Path(out).stat().st_size if Path(out).exists() else 0
    if size == 0:
        raise RuntimeError(f"download produced an empty/missing file: {out}")
    print(f"OK: {out} ({size} bytes)", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="override output path (only valid with a single report)")
    ap.add_argument("--only", help="download only the report whose path/name matches")
    args = ap.parse_args()

    cfg = load_config()
    reports = cfg["reports"]
    if args.only:
        reports = [r for r in reports
                   if r.get("path") == args.only or r.get("name") == args.only]
        if not reports:
            raise RuntimeError(f"no report matches --only {args.only!r}")
    if args.out and len(reports) != 1:
        raise RuntimeError("--out can only be used when exactly one report is selected")

    print(f"[1/5] opening {cfg['report_url']}", flush=True)
    B.open_url(cfg["report_url"])

    print("[2/5] ensuring login", flush=True)
    try_login(cfg)

    # Date range is applied inside download_one(), after the report page is
    # opened (the date inputs only exist within the report page).

    saved = []
    total = len(reports)
    for i, report in enumerate(reports, 1):
        print(f"[4/5] report {i}/{total}: {report.get('path', report['name'])}", flush=True)
        out = download_one(report, cfg, out_override=args.out)
        saved.append(out)

    print("[5/5] done", flush=True)
    print("DOWNLOADED_COUNT=" + str(len(saved)))
    print("DOWNLOADED_PATHS=" + json.dumps(saved, ensure_ascii=False))


if __name__ == "__main__":
    main()
