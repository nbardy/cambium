#!/usr/bin/env python3
"""Render docs/charts/apfs-benchmarks.svg from recorded macOS APFS JSON evidence."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "docs/benchmark-results/2026-11-28-darwin-arm64"
OUT = ROOT / "docs/charts/apfs-benchmarks.svg"


def load_data():
    apfs = json.loads((EVIDENCE / "benchmark-apfs.json").read_text())
    rust = json.loads((EVIDENCE / "rust-cargo-deps.json").read_text())
    by_method = {r["method"]: r for r in apfs["results"]}
    return by_method, rust


def bar_panel(
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    subtitle: str,
    badge: str,
    rows: list[tuple[str, float, str, bool]],
    max_val: float,
) -> str:
    out = [
        f'<g transform="translate({x},{y})">',
        f'  <rect x="0" y="0" width="{w}" height="{h}" rx="12" fill="#161b22" stroke="#30363d" stroke-width="1"/>',
        f'  <text x="18" y="28" fill="#f0f6fc" font-size="14" font-weight="700">{title}</text>',
        f'  <text x="18" y="46" fill="#8b949e" font-size="11">{subtitle}</text>',
    ]
    # Badge top right
    bw = max(72, len(badge) * 7 + 18)
    bx = w - bw - 16
    out.append(f'  <rect x="{bx}" y="14" width="{bw}" height="22" rx="11" fill="#132e21" stroke="#2ea043" stroke-width="1"/>')
    out.append(f'  <text x="{bx + bw/2:.1f}" y="29" text-anchor="middle" fill="#3fb950" font-size="11" font-weight="700">{badge}</text>')

    label_x = 18
    bar_x = 152
    bar_max_w = w - bar_x - 86
    n = len(rows)
    start_y = 66
    step_y = (h - start_y - 14) / max(n, 1)
    bar_h = min(22, step_y - 10)

    for i, (label, val, val_str, highlight) in enumerate(rows):
        ry = start_y + i * step_y
        bw_px = max(6.0, (val / max_val) * bar_max_w) if max_val > 0 else 6.0
        fill = "#2ea043" if highlight else "#484f58"
        text_fill = "#f0f6fc" if highlight else "#c9d1d9"
        val_fill = "#3fb950" if highlight else "#8b949e"
        weight = "700" if highlight else "500"
        out.append(f'  <text x="{label_x}" y="{ry + bar_h/2 + 4:.1f}" fill="{text_fill}" font-size="11.5" font-weight="{weight}">{label}</text>')
        out.append(f'  <rect x="{bar_x}" y="{ry:.1f}" width="{bar_max_w:.1f}" height="{bar_h:.1f}" rx="4" fill="#21262d"/>')
        out.append(f'  <rect x="{bar_x}" y="{ry:.1f}" width="{bw_px:.1f}" height="{bar_h:.1f}" rx="4" fill="{fill}"/>')
        out.append(f'  <text x="{bar_x + bar_max_w + 10:.1f}" y="{ry + bar_h/2 + 4:.1f}" fill="{val_fill}" font-size="11.5" font-weight="{weight}">{val_str}</text>')

    out.append("</g>")
    return "\n".join(out)


def main() -> None:
    by_method, rust = load_data()

    mib = 1024 * 1024
    git_env_mib = by_method["git-env-copy"]["physical_added_bytes"] / mib
    git_mib = by_method["git"]["physical_added_bytes"] / mib
    simgit_mib = by_method["simgit"]["physical_added_bytes"] / mib
    cam_mib = by_method["cambium-auto"]["physical_added_bytes"] / mib

    git_env_s1 = by_method["git-env-copy"]["first_status_seconds"]
    git_s1 = by_method["git"]["first_status_seconds"]
    simgit_s1 = by_method["simgit"]["first_status_seconds"]
    cam_s1 = by_method["cambium-auto"]["first_status_seconds"]

    rust_git_total = rust["git_worktree"]["total_seconds"]
    rust_cam_total = rust["cambium_seeded"]["total_seconds"]
    rust_git_crates = rust["git_worktree"]["crates_compiled"]
    rust_cam_crates = rust["cambium_seeded"]["crates_compiled"]

    cam_size = rust["cambium_seeded"]["status"][0]["size"]
    rust_logical_mib = cam_size["logical_bytes"] / mib
    rust_excl_mib = cam_size["exclusive_bytes"] / mib

    p1 = bar_panel(
        20, 58, 430, 196,
        "APFS Disk (8 worktrees)",
        "1,000 tracked + 500 dep files (64 KiB each) per worktree",
        f"{git_env_mib / cam_mib:.1f}× less disk",
        [
            ("git + env copy", git_env_mib, f"{git_env_mib:.0f} MiB", False),
            ("git (no deps)", git_mib, f"{git_mib:.0f} MiB", False),
            ("simgit (no deps)", simgit_mib, f"{simgit_mib:.0f} MiB", False),
            ("Cambium (8/8 envs)", cam_mib, f"{cam_mib:.0f} MiB", True),
        ],
        git_env_mib,
    )

    p2 = bar_panel(
        470, 58, 430, 196,
        "Rust Build (new worktree)",
        "167-crate workspace (cargo build --offline, no sccache)",
        f"{rust_git_total / rust_cam_total:.1f}× faster",
        [
            (f"git ({rust_git_crates} crates)", rust_git_total, f"{rust_git_total:.1f}s", False),
            (f"Cambium ({rust_cam_crates} local)", rust_cam_total, f"{rust_cam_total:.1f}s", True),
        ],
        rust_git_total,
    )

    p3 = bar_panel(
        20, 270, 430, 174,
        "Rust Worktree Disk (target/)",
        "Full tree + compiled target/debug (APFS exclusive exact)",
        f"{rust_logical_mib / rust_excl_mib:.1f}× less disk",
        [
            ("git worktree (full)", rust_logical_mib, f"{rust_logical_mib:.0f} MiB", False),
            ("Cambium (APFS excl.)", rust_excl_mib, f"{rust_excl_mib:.0f} MiB", True),
        ],
        rust_logical_mib,
    )

    p4 = bar_panel(
        470, 270, 430, 174,
        "First git status (8 worktrees)",
        "Prepared Git index immediately after creation",
        f"{git_env_s1 / cam_s1:.1f}× faster",
        [
            ("git + env copy", git_env_s1, f"{git_env_s1:.2f}s", False),
            ("git (no deps)", git_s1, f"{git_s1:.2f}s", False),
            ("simgit (no deps)", simgit_s1, f"{simgit_s1:.2f}s", False),
            ("Cambium (8/8 envs)", cam_s1, f"{cam_s1:.2f}s", True),
        ],
        git_env_s1,
    )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 482" width="920" height="482" role="img" aria-label="Cambium APFS and Rust cargo-deps benchmark charts">
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
  </style>
  <rect x="0" y="0" width="920" height="482" rx="16" fill="#0d1117"/>
  <text x="24" y="34" fill="#f0f6fc" font-size="18" font-weight="700">Cambium v1.0 — Measured on macOS Apple Silicon (APFS)</text>
  <text x="896" y="34" text-anchor="end" fill="#8b949e" font-size="11.5">Lower is better · 2026-11-28</text>
{p1}
{p2}
{p3}
{p4}
  <text x="24" y="466" fill="#8b949e" font-size="10.5">Raw JSON evidence: docs/benchmark-results/2026-11-28-darwin-arm64/ · Rust seed reused 103 third-party crates (149 units, rustc 1.99.1)</text>
</svg>
'''
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(svg, encoding="utf-8")
    print(f"Wrote {OUT} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
