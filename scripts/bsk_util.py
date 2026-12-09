#!/usr/bin/env python3
"""Shared helpers for driving the FineReport decision system via the bsk CLI.

bsk assigns dynamic @eN refs each observation, so scripts must resolve elements
by their visible label instead of hardcoding refs. This module provides that.
"""

import json
import re
import subprocess
import sys
import time

BSK = "bsk"
# bsk is a global CLI; no fixed working directory is required. A hard-coded
# path broke portability across machines, so run from the caller's cwd instead.
WORKDIR = None

_REF_RE = re.compile(r'(@e\d+)\s+(\w+)\s+"([^"]*)"')


def run(args, timeout=180):
    """Run a bsk command and return stdout. Raises on non-zero exit."""
    proc = subprocess.run(
        [BSK] + args,
        cwd=WORKDIR,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"bsk {' '.join(args)} failed ({proc.returncode}):\n"
            f"stdout: {proc.stdout}\nstderr: {proc.stderr}"
        )
    return proc.stdout


def observe():
    """Return (text, observation_id) from a fresh bsk observe --json."""
    out = run(["observe", "--json"])
    data = json.loads(out)
    return data.get("text", ""), data.get("observation_id")


def find_ref(label, role=None, nth=0, text=None):
    """Find a @eN ref whose visible label matches `label`.

    Args:
        label: exact (case-sensitive) label text to match.
        role: optional element kind filter, e.g. "button" / "textbox".
        nth: which match to return when several exist (0-based).
        text: optional observation text; if omitted, a fresh observe is used.
    Returns:
        ref string like "@e168", or None if not found.
    """
    obs = text if text is not None else observe()[0]
    matches = []
    for line in obs.splitlines():
        for ref, kind, lab in _REF_RE.findall(line):
            if lab == label and (role is None or kind == role):
                matches.append((ref, kind, lab))
    if len(matches) <= nth:
        return None
    return matches[nth][0]


def contains(haystack_text, needle):
    return needle in haystack_text


def click_label(label, role="button", nth=0):
    ref = find_ref(label, role=role, nth=nth)
    if not ref:
        raise LookupError(f"no element found for label={label!r} role={role!r} nth={nth}")
    return run(["click", ref])


def wait_for_label(label, role="button", timeout=60, interval=2):
    """Poll until `label` appears in the observation."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        text, _ = observe()
        if find_ref(label, role=role, text=text):
            return text
        time.sleep(interval)
    raise TimeoutError(f"label={label!r} not visible within {timeout}s")


if __name__ == "__main__":
    # CLI: find_ref.py <label> [--role ROLE] [--nth N]
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("label")
    ap.add_argument("--role", default=None)
    ap.add_argument("--nth", type=int, default=0)
    args = ap.parse_args()
    ref = find_ref(args.label, role=args.role, nth=args.nth)
    if ref:
        print(ref)
    else:
        sys.exit(1)
