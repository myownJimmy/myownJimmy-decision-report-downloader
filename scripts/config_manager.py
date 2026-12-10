#!/usr/bin/env python3
"""Config & credential manager for decision-report-downloader.

Credentials are stored OUTSIDE the skill directory so packaging/distributing
the skill never leaks them. File: ~/.workbuddy/decision-report-downloader/config.json (chmod 600).

Reports are stored as a LIST under "reports". Each report is addressed by a
slash-separated path: <top group>/<sub group>/.../<report name>, e.g.
  2026年数字指标/品牌数据指标/品牌销售出货总表
The last segment is the report name; earlier segments are directory levels to
expand in order. Hyphen-separated user input (the reference format
"2026年数字指标-品牌数据指标-品牌销售出货总表") is also accepted and normalized.

Subcommands:
  path                         print the config file path
  exists                       exit 0 if initialized (account + password + >=1 report)
  show                         print config as JSON (password masked)
  get KEY                      print a single value (dot notation supported)
  set KEY VALUE                set a value (dot notation supported)
  init --account --password [--report PATH ...] [...]   create/overwrite config
  report add PATH [--filename NAME.xlsx]   add a report (repeatable init too)
  report remove PATH_OR_NAME               remove a report
  report list                  list configured reports
  reset                        delete the config file
"""

import argparse
import json
import os
import sys
from pathlib import Path

CONFIG_DIR = Path.home() / ".workbuddy" / "decision-report-downloader"
CONFIG_PATH = CONFIG_DIR / "config.json"

# Reference example shown to users on first run.
REFERENCE_REPORT = "2026年数字指标/品牌数据指标/品牌销售出货总表"

DEFAULTS = {
    "account": "",
    "password": "",
    "report_url": "https://oa.t3c.com.cn:9443/WebReport/decision",
    "reports": [],
    "date": {
        "mode": "system_default",  # system_default | custom | ask_each_run
        "start": "",
        "end": "",
    },
    "download": {
        "dir": "~/Downloads",
        "timestamp": True,  # append _YYYYMMDD_HHMMSS before the extension
    },
    "wedrive": {
        # Leave space empty to auto-detect the bot's own shared space at runtime.
        "space": "",
        "folder": "品牌数据指标",
        "upload": True,
    },
    "notify_wecom": False,  # no WeCom reminder by default: download + save to WeDrive is the whole flow
    "ledger": str(CONFIG_DIR / "download_ledger.jsonl"),
}


def parse_report_path(path):
    """Normalize a user path into {path, groups, name, filename}.

    Splits on '/' when present, else on '-' to accept the reference format.
    The last segment is the report name; the rest are directory levels.
    """
    path = path.strip()
    sep = "/" if "/" in path else "-"
    parts = [p.strip() for p in path.split(sep) if p.strip()]
    if len(parts) < 2:
        raise ValueError(
            f"report path needs at least a directory and a name: {path!r}. "
            f"Reference: {REFERENCE_REPORT}"
        )
    groups, name = parts[:-1], parts[-1]
    return {
        "path": "/".join(parts),
        "groups": groups,
        "name": name,
        "filename": f"{name}.xlsx",
    }


def load():
    if not CONFIG_PATH.exists():
        return None
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: cannot read config: {exc}", file=sys.stderr)
        sys.exit(2)
    # Backward compatibility: migrate a legacy single "report" object.
    if "reports" not in cfg and isinstance(cfg.get("report"), dict):
        r = cfg["report"]
        flattened = "/".join(
            [r.get("top_group", ""), r.get("sub_group", ""), r.get("name", "")]
        ).strip("/")
        cfg["reports"] = [parse_report_path(flattened)]
        cfg.pop("report", None)
        save(cfg)
    cfg.setdefault("reports", [])
    return cfg


def save(cfg):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    try:
        os.chmod(CONFIG_PATH, 0o600)
    except OSError:
        pass


def mask(cfg):
    out = json.loads(json.dumps(cfg))
    pw = out.get("password", "")
    out["password"] = ("*" * len(pw)) if pw else ""
    return out


def get_nested(cfg, key):
    node = cfg
    for part in key.split("."):
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return None
    return node


def set_nested(cfg, key, value):
    parts = key.split(".")
    node = cfg
    for part in parts[:-1]:
        if part not in node or not isinstance(node[part], dict):
            node[part] = {}
        node = node[part]
    node[parts[-1]] = value


def coerce(raw):
    low = raw.strip().lower()
    if low in ("true", "yes", "1"):
        return True
    if low in ("false", "no", "0"):
        return False
    return raw


def add_report(cfg, path, filename=None):
    item = parse_report_path(path)
    if filename:
        item["filename"] = filename
    # De-duplicate by normalized path.
    cfg["reports"] = [r for r in cfg["reports"] if r.get("path") != item["path"]]
    cfg["reports"].append(item)
    return item


def print_reports(cfg):
    reports = cfg.get("reports", [])
    if not reports:
        print("(no reports configured)")
        return
    for i, r in enumerate(reports, 1):
        print(f"{i}. {r.get('path')}  ->  {r.get('filename')}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("path")
    sub.add_parser("exists")
    sub.add_parser("show")
    sub.add_parser("reset")

    p_get = sub.add_parser("get")
    p_get.add_argument("key")

    p_set = sub.add_parser("set")
    p_set.add_argument("key")
    p_set.add_argument("value")

    p_init = sub.add_parser("init")
    p_init.add_argument("--account", required=True)
    p_init.add_argument("--password", required=True)
    p_init.add_argument("--report", action="append", default=[],
                        help="report path, repeatable; e.g. 顶级/子级/报表名")
    p_init.add_argument("--report-url")
    p_init.add_argument("--date-mode")
    p_init.add_argument("--date-start")
    p_init.add_argument("--date-end")
    p_init.add_argument("--download-dir")
    p_init.add_argument("--wedrive-space")
    p_init.add_argument("--wedrive-folder")
    p_init.add_argument("--no-wedrive-upload", action="store_true")
    p_init.add_argument("--no-notify", action="store_true")

    p_report = sub.add_parser("report")
    rsub = p_report.add_subparsers(dest="report_cmd", required=True)
    p_add = rsub.add_parser("add")
    p_add.add_argument("path")
    p_add.add_argument("--filename")
    p_rm = rsub.add_parser("remove")
    p_rm.add_argument("path_or_name")
    rsub.add_parser("list")

    args = parser.parse_args()

    if args.cmd == "path":
        print(CONFIG_PATH)
        return

    if args.cmd == "exists":
        cfg = load()
        ok = bool(cfg and cfg.get("account") and cfg.get("password")
                  and cfg.get("reports"))
        sys.exit(0 if ok else 1)

    if args.cmd == "reset":
        if CONFIG_PATH.exists():
            CONFIG_PATH.unlink()
            print("deleted")
        else:
            print("not found")
        return

    if args.cmd == "init":
        cfg = json.loads(json.dumps(DEFAULTS))  # deep copy
        cfg["account"] = args.account
        cfg["password"] = args.password
        paths = args.report or [REFERENCE_REPORT]
        for p in paths:
            add_report(cfg, p)
        if args.report_url:
            cfg["report_url"] = args.report_url
        if args.date_mode:
            cfg["date"]["mode"] = args.date_mode
        if args.date_start:
            cfg["date"]["start"] = args.date_start
        if args.date_end:
            cfg["date"]["end"] = args.date_end
        if args.download_dir:
            cfg["download"]["dir"] = args.download_dir
        if args.wedrive_space:
            cfg["wedrive"]["space"] = args.wedrive_space
        if args.wedrive_folder:
            cfg["wedrive"]["folder"] = args.wedrive_folder
        if args.no_wedrive_upload:
            cfg["wedrive"]["upload"] = False
        if args.no_notify:
            cfg["notify_wecom"] = False
        save(cfg)
        print(f"initialized: {CONFIG_PATH}")
        print_reports(cfg)
        return

    cfg = load()
    if cfg is None:
        print("ERROR: config not initialized. Run 'init' first.", file=sys.stderr)
        sys.exit(2)

    if args.cmd == "show":
        print(json.dumps(mask(cfg), ensure_ascii=False, indent=2))
    elif args.cmd == "get":
        val = get_nested(cfg, args.key)
        if val is None:
            sys.exit(3)
        if isinstance(val, (dict, list)):
            print(json.dumps(val, ensure_ascii=False))
        else:
            print(val)
    elif args.cmd == "set":
        set_nested(cfg, args.key, coerce(args.value))
        save(cfg)
        print(f"set {args.key}")
    elif args.cmd == "report":
        if args.report_cmd == "list":
            print_reports(cfg)
        elif args.report_cmd == "add":
            item = add_report(cfg, args.path, args.filename)
            save(cfg)
            print(f"added: {item['path']} -> {item['filename']}")
        elif args.report_cmd == "remove":
            key = args.path_or_name.strip()
            before = len(cfg.get("reports", []))
            cfg["reports"] = [
                r for r in cfg.get("reports", [])
                if r.get("path") != key and r.get("name") != key
            ]
            save(cfg)
            removed = before - len(cfg.get("reports", []))
            print(f"removed {removed} report(s)")
            print_reports(cfg)


if __name__ == "__main__":
    main()
