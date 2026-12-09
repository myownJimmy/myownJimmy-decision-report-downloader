#!/usr/bin/env python3
"""Deliver downloaded report(s) to WeCom WeDrive and record their addresses.

Accepts one or more local files as positional args. For each file:
  1. Ensure the target WeDrive folder exists (search by name; create if missing)
     inside the configured shared space (space resolved once).
  2. Upload the file via wecom-cli.
  3. Append a record (local path + WeDrive path + timestamp) to the ledger.

WeCom push notification is NOT sent here - the agent sends it via the A2A
WeCom messaging agent, using the REMINDER text this script prints.
"""

import argparse
import json
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

CONFIG_PATH = Path.home() / ".workbuddy" / "decision-report-downloader" / "config.json"


def load_config():
    if not CONFIG_PATH.exists():
        raise RuntimeError("config missing; run config_manager.py init first")
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def cli(args, timeout=120):
    """Run wecom-cli, strip preamble noise, return parsed JSON object."""
    proc = subprocess.run(
        ["wecom-cli"] + args, capture_output=True, text=True, timeout=timeout
    )
    if proc.returncode != 0:
        raise RuntimeError(f"wecom-cli {' '.join(args)} failed:\n{proc.stdout}\n{proc.stderr}")
    out = proc.stdout.strip()
    idx = out.find("{")
    if idx < 0:
        raise RuntimeError(f"no JSON in wecom-cli output: {out[:500]}")
    return json.loads(out[idx:])


def ensure_folder(space_id, space_name, folder_name):
    """Return (folder_id, folder_path). Create the folder if missing."""
    res = cli(["disk", "files", "search", "--json", json.dumps(
        {"keywords": [folder_name], "search_type": "folder", "limit": 50},
        ensure_ascii=False)])
    for f in res.get("files", []):
        path = f.get("path", "")
        if f.get("file_name") == folder_name and (space_name in path or not space_name):
            return f.get("id"), f.get("path")
    created = cli(["disk", "folders", "create", "--json", json.dumps(
        {"folder_id": space_id, "folder_name": folder_name}, ensure_ascii=False)])
    folder = created.get("folder", {})
    if not folder.get("id"):
        raise RuntimeError(f"folder create failed: {created}")
    return folder.get("id"), folder.get("path")


def list_spaces():
    return cli(["disk", "files", "search", "--json", json.dumps(
        {"search_type": "space", "limit": 100}, ensure_ascii=False)]).get("files", [])


def resolve_space_name(configured, spaces):
    """Resolve target shared space; auto-detect the bot's own when empty."""
    if configured:
        return configured
    candidates = [f.get("file_name") for f in spaces
                  if (f.get("file_name") or "").endswith("的共享空间")]
    if len(candidates) == 1:
        return candidates[0]
    raise RuntimeError(
        "wedrive.space is not configured and could not be auto-detected "
        f"(candidates: {candidates}). Set it via config_manager.py set wedrive.space <name>."
    )


def get_space_id(space_name, spaces=None):
    spaces = spaces if spaces is not None else list_spaces()
    for f in spaces:
        if f.get("file_name") == space_name:
            return f.get("id")
    raise RuntimeError(f"shared space not found: {space_name}")


def upload_file(folder_id, local_path, file_name):
    # wecom-cli restricts uploads to its sandbox (/private/tmp on macOS).
    # Stage a uniquely-named copy there before uploading, then clean it up.
    import shutil
    import uuid
    src = Path(local_path).expanduser()
    staging_dir = Path("/private/tmp") if Path("/private/tmp").is_dir() else Path(tempfile.gettempdir())
    staged = staging_dir / f"wecom-report-{uuid.uuid4().hex[:8]}-{file_name}"
    shutil.copy2(src, staged)
    try:
        res = cli(["disk", "files", "upload", "--json", json.dumps(
            {"folder_id": folder_id, "file_path": str(staged), "file_name": file_name},
            ensure_ascii=False)])
    finally:
        try:
            staged.unlink()
        except OSError:
            pass
    f = res.get("file", {})
    if not f.get("id"):
        raise RuntimeError(f"upload failed: {res}")
    return f


def append_ledger(ledger_path, record):
    p = Path(ledger_path).expanduser()
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def report_name_for(local_path, cfg):
    """Map a local filename back to a configured report path, if possible.

    Filenames may carry a ``_YYYYMMDD_HHMMSS`` download timestamp; strip it
    before matching so the ledger still records the clean report name.
    """
    import re
    file_name = Path(local_path).name
    stem = re.sub(r"_\d{8}_\d{6}$", "", Path(local_path).stem)
    for r in cfg.get("reports", []):
        configured = r.get("filename") or f"{r.get('name')}.xlsx"
        if (configured == file_name
                or Path(configured).stem == stem
                or r.get("name") == stem):
            return r.get("path") or r.get("name")
    return stem


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("local_paths", nargs="+", help="one or more local report files")
    args = ap.parse_args()

    cfg = load_config()
    paths = [str(Path(p).expanduser()) for p in args.local_paths]
    for p in paths:
        if not Path(p).exists():
            raise RuntimeError(f"local file not found: {p}")

    wd = cfg.get("wedrive", {})
    folder_id = folder_path = None
    if wd.get("upload", True):
        print("[1/2] resolving WeDrive space + folder", flush=True)
        spaces = list_spaces()
        space_name = resolve_space_name(wd.get("space"), spaces)
        folder_name = wd.get("folder") or "品牌数据指标"
        space_id = get_space_id(space_name, spaces)
        folder_id, folder_path = ensure_folder(space_id, space_name, folder_name)

    saved_list = []
    for i, local_path in enumerate(paths, 1):
        file_name = Path(local_path).name
        if wd.get("upload", True):
            print(f"[2/2] uploading {i}/{len(paths)}: {file_name}", flush=True)
            uploaded = upload_file(folder_id, local_path, file_name)
            wedrive_path = uploaded.get("path") or f"{folder_path}/{file_name}"
        else:
            wedrive_path = None
        saved = {"local": local_path, "wedrive": wedrive_path}
        saved_list.append(saved)

        record = {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "report": report_name_for(local_path, cfg),
            "date_mode": cfg.get("date", {}).get("mode"),
            "date_start": cfg.get("date", {}).get("start", ""),
            "date_end": cfg.get("date", {}).get("end", ""),
            "saved": saved,
        }
        append_ledger(cfg.get("ledger"), record)
        time.sleep(1)

    print("\nSAVED_ADDRESSES=" + json.dumps(saved_list, ensure_ascii=False))
    items = "；".join(
        f"{Path(s['local']).stem} → {s.get('wedrive') or '未上传微盘'}"
        for s in saved_list
    )
    date_cfg = cfg.get("date", {})
    print("REMINDER=" + (
        f"【报表下载提醒】本次共下载 {len(saved_list)} 份报表并上传至企业微信微盘。"
        f"明细：{items}。"
        f"本地路径：{'、'.join(s['local'] for s in saved_list)}。"
        f"数据时间范围：{date_cfg.get('start') or '系统默认'} 至 "
        f"{date_cfg.get('end') or '今天'}。请及时查阅。"
    ))


if __name__ == "__main__":
    main()
