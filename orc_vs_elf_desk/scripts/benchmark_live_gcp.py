#!/usr/bin/env python3
"""Live GCP Happy Path Latency Benchmark: OrcDesk (4 noisy agents) vs. ElfDesk (1 surgical agent).

Sends the exact same conversation to both deployed apps in your GCP project (--location us)
and prints turn-by-turn wall-clock latency (ms), spoken outputs, and a final head-to-head table.

Usage:
  export GCP_PROJECT_ID="your-gcp-project-id"
  export ORC_DESK_APP_ID="projects/your-gcp-project-id/locations/us/apps/<orc-app-id>"
  export ELF_DESK_APP_ID="projects/your-gcp-project-id/locations/us/apps/<elf-app-id>"
  python3 scripts/benchmark_live_gcp.py --mode public
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
import uuid

import google.auth
from google.auth.transport.requests import Request

PROJECT_ID = os.environ.get("GCP_PROJECT_ID", "YOUR_GCP_PROJECT_ID")
ORC_APP = os.environ.get("ORC_DESK_APP_ID", f"projects/{PROJECT_ID}/locations/us/apps/YOUR_ORC_DESK_APP_ID")
ELF_APP = os.environ.get("ELF_DESK_APP_ID", f"projects/{PROJECT_ID}/locations/us/apps/YOUR_ELF_DESK_APP_ID")

PUBLIC_STORY_TURNS = [
    ("Turn 1 (Greeting)", "Hello"),
    (
        "Turn 2 (Ashlands & Silverwood Story + CXAS)",
        "Give me the public status of Ashlands and Silverwood, and tell me what Google Cloud CX Agent Studio is used for.",
    ),
]

HAPPY_PATH_TURNS = [
    ("Turn 1 (Greeting)", "Hello"),
    ("Turn 2 (Verify STU-0042 / 02139)", "Please verify my learner account STU-0042 with zip code 02139"),
    ("Turn 3 (CXAS FAQ + Lab Status)", "What is Google Cloud CX Agent Studio used for, and how many lab credits do I have?"),
    ("Turn 4 (Book FDE Morning)", "Great, please book me an FDE mentoring session for the Morning slot."),
    ("Turn 5 (Confirm Slot)", "Morning please"),
]


def get_headers() -> dict[str, str]:
    creds, _ = google.auth.default()
    creds.refresh(Request())
    return {
        "Authorization": f"Bearer {creds.token}",
        "x-goog-user-project": PROJECT_ID,
        "Content-Type": "application/json",
    }


def send_turn(headers: dict[str, str], app_resource: str, session_id: str, text: str) -> tuple[int, list[str], bool]:
    url = f"https://ces.googleapis.com/v1beta/{app_resource}/sessions/{session_id}:runSession"
    payload = {
        "config": {"session": f"{app_resource}/sessions/{session_id}"},
        "inputs": [{"text": text}],
    }
    data = None
    for attempt in range(5):
        t0 = time.perf_counter()
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode(), headers=headers, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                data = json.loads(r.read().decode())
            break
        except urllib.error.HTTPError as err:
            if err.code == 429 and attempt < 4:
                wait = 4 * (attempt + 1)
                print(f"    [429 rate-limit, waiting {wait}s...]")
                time.sleep(wait)
                continue
            body = err.read().decode(errors="ignore")
            raise RuntimeError(f"HTTP {err.code}: {body}") from err

    ms = int((time.perf_counter() - t0) * 1000)
    texts = [o["text"] for o in data.get("outputs", []) if "text" in o]
    ended = any("endSession" in o for o in data.get("outputs", []))
    time.sleep(2.0)  # Avoid gemini-3.1-flash-live preview burst 429
    return ms, texts, ended


def run_app_benchmark(
    headers: dict[str, str], label: str, app_resource: str, turns: list[tuple[str, str]]
) -> list[tuple[str, int, str]]:
    print(f"\n=== LIVE GCP BENCHMARK: {label} ===")
    sid = f"bench-{uuid.uuid4().hex[:8]}"
    results: list[tuple[str, int, str]] = []
    for turn_label, msg in turns:
        ms, texts, ended = send_turn(headers, app_resource, sid, msg)
        reply = " | ".join(texts) + (" [END_SESSION]" if ended else "")
        print(f"  [{ms:5d} ms] {turn_label}")
        print(f"             USER : {msg}")
        print(f"             AGENT: {reply[:320]}")
        results.append((turn_label, ms, reply))
        if ended:
            break
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Live GCP Latency Benchmark: OrcDesk vs ElfDesk")
    parser.add_argument(
        "--mode",
        choices=["public", "full"],
        default="public",
        help="'public' = fast 2-turn Ashlands/Silverwood story (low token usage); 'full' = 5-turn authenticated Happy Path",
    )
    args = parser.parse_args()
    turns = PUBLIC_STORY_TURNS if args.mode == "public" else HAPPY_PATH_TURNS

    headers = get_headers()
    orc_res = run_app_benchmark(headers, "🧌 OrcDesk v1.3 (4 noisy agents, 75 flat Protobuf vars)", ORC_APP, turns)
    time.sleep(3.0)
    elf_res = run_app_benchmark(headers, "🧝 ElfDesk v1.3 (1 surgical agent, 5 vars / 75 fields in 1 STRING)", ELF_APP, turns)

    orc_total = sum(r[1] for r in orc_res)
    elf_total = sum(r[1] for r in elf_res)
    orc_avg = orc_total / max(1, len(orc_res))
    elf_avg = elf_total / max(1, len(elf_res))

    print("\n" + "=" * 82)
    print(f"  ⏱️  LIVE GCP LATENCY COMPARISON — MODE: {args.mode.upper()} ({PROJECT_ID} / us)")
    print("=" * 82)
    print(f"  {'Turn':<40} | {'OrcDesk (ms)':>12} | {'ElfDesk (ms)':>12} | {'Delta'}")
    print("-" * 82)
    for i in range(max(len(orc_res), len(elf_res))):
        lbl = orc_res[i][0] if i < len(orc_res) else elf_res[i][0]
        o_ms = orc_res[i][1] if i < len(orc_res) else 0
        e_ms = elf_res[i][1] if i < len(elf_res) else 0
        delta = o_ms - e_ms
        sign = "+" if delta >= 0 else ""
        print(f"  {lbl:<40} | {o_ms:>9d} ms | {e_ms:>9d} ms | {sign}{delta} ms saved")
    print("-" * 82)
    speedup = orc_total / elf_total if elf_total > 0 else 0.0
    print(f"  {'TOTAL':<40} | {orc_total:>9d} ms | {elf_total:>9d} ms | {orc_total - elf_total:+d} ms ({speedup:.2f}x faster)")
    print(f"  {'AVG PER TURN':<40} | {orc_avg:>9.0f} ms | {elf_avg:>9.0f} ms | {orc_avg - elf_avg:+.0f} ms/turn")
    print("=" * 82 + "\n")


if __name__ == "__main__":
    main()
