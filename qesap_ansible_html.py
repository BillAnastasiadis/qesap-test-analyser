#!/usr/bin/env python3
from __future__ import annotations

import html

from qesap_ansible_parser import Play 


def generate_html(
    plays: list[Play],
    title: str,
    log_name1: str,
    plays2: list[Play] | None = None,
    log_name2: str | None = None,
    env1: dict | None = None,
    env2: dict | None = None,
    pkg1: dict[str, tuple[str | None, str | None]] | None = None,
    pkg2: dict[str, tuple[str | None, str | None]] | None = None,
    inc1: dict[str, list[str]] | None = None,
    inc2: dict[str, list[str]] | None = None,
) -> str:
    def esc(s) -> str:
        if s is None:
            return ""
        return html.escape(str(s))

    html_parts: list[str] = []

    html_parts.append("""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <title>{title}</title>
  <style>
    :root {{
      --bg-page: #dde3e0;
      --bg-card: #f7f9f8;
      --bg-soft: #eef2f0;
      --border-soft: #c5d0ca;
      --text-main: #232826;
      --text-muted: #6d7872;
      --accent: #73ba25;
      --accent-dark: #4d7f1a;
      --accent-soft: #e5f3d4;
      --danger: #d32f2f;
      --danger-soft: #fbe4e4;
    }}

    * {{
      box-sizing: border-box;
    }}

    body {{
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      margin: 0;
      padding: 1.2rem 0 1.6rem;
      background: radial-gradient(circle at top left, #eef4f1 0, #dde3e0 45%, #d2d8d4 100%);
      color: var(--text-main);
    }}

    .page-wrapper {{
      width: 98vw;
      max-width: 1900px;
      margin: 0 auto;
      padding: 1.2rem 1.8rem 2rem;
      background: var(--bg-card);
      border-radius: 18px;
      border: 1px solid rgba(195,205,199,0.9);
      box-shadow:
        0 10px 30px rgba(0,0,0,0.07),
        0 0 0 1px rgba(255,255,255,0.85);
    }}

    .page-header {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1.2rem;
      margin-bottom: 0.3rem;
    }}

    .title-block {{
      display: flex;
      flex-direction: column;
      gap: 0.18rem;
    }}

    h1 {{
      margin: 0;
      font-size: 1.5rem;
      letter-spacing: 0.03em;
      text-transform: uppercase;
      font-weight: 750;
      color: #26312b;
    }}

    .subtitle {{
      margin: 0;
      font-size: 0.86rem;
      color: var(--text-muted);
    }}

    .product-badge {{
      padding: 0.26rem 0.8rem;
      border-radius: 999px;
      border: 1px solid rgba(115,186,37,0.6);
      background: linear-gradient(135deg, #f2f7ee 0, #e6f3dd 40%, #f7fbf4 100%);
      font-size: 0.78rem;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--accent-dark);
      display: inline-flex;
      align-items: center;
      gap: 0.35rem;
    }}

    .product-badge-dot {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--accent);
    }}

    h2 {{
      margin: 0.5rem 0 0.8rem;
      color: var(--text-muted);
      font-size: 0.9rem;
      font-weight: 400;
    }}

    details {{
      margin: 0.25rem 0;
      border-radius: 14px; 
    }}
    summary {{
      cursor: pointer;
      list-style: none;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    summary::-webkit-details-marker {{
      display: none;
    }}

    .log-section {{
      margin-top: 0.8rem;
      background: #73ba25
      border-radius: 14px;
      border: 2px solid var(--accent);
      padding: 0.4rem 0.9rem 0.7rem;
    }}
    .log-summary {{
      cursor: pointer;
      font-weight: 600;
      font-size: 0.95rem;
      color: #252c29;
      list-style: none;
    }}
    .log-summary::-webkit-details-marker {{
      display: none;
    }}
    .log-summary::before {{
      content: "▸";
      display: inline-block;
      margin-right: 0.4rem;
      transform: translateY(-1px);
      font-size: 0.9rem;
      color: #6d7872;
    }}
    .log-section[open] .log-summary::before {{
      content: "▾";
    }}
    .log-inner {{
      margin-top: 0.4rem;
      background: #ffffff;
      border-radius: 10px;
      border: 1px solid #d6dfd9;
      padding: 0.6rem 0.8rem 0.9rem;
    }}

    .env-header-small {{
      font-size: 0.8rem;
      color: #6d7872;
    }}
    .env-header-small strong {{
      color: #4d7f1a;
      font-weight: 600;
    }}

    .env-header {{
      margin: 0.4rem 0 0.9rem;
      font-size: 0.85rem;
      color: var(--text-muted);
      display: flex;
      flex-wrap: wrap;
      gap: 0.8rem 1.5rem;
    }}
    .env-header span {{
      white-space: nowrap;
    }}
    .env-header strong {{
      color: var(--accent-dark);
      font-weight: 600;
    }}
    .env-header-label {{
      font-weight: 600;
      color: #313a35;
      margin-right: 0.3rem;
    }}

    .pkg-section {{
      margin-top: 2rem;
      background: #73ba25
      border-radius: 14px;
      border: 2px solid var(--accent);
      padding: 0.4rem 0.9rem 0.7rem;
    }}
    .pkg-summary {{
      cursor: pointer;
      font-weight: 600;
      font-size: 0.95rem;
      color: #252c29;
      list-style: none;
    }}
    .pkg-summary::-webkit-details-marker {{
      display: none;
    }}
    .pkg-summary::before {{
      content: "▸";
      display: inline-block;
      margin-right: 0.4rem;
      transform: translateY(-1px);
      font-size: 0.9rem;
      color: #6d7872;
    }}
    .pkg-section[open] .pkg-summary::before {{
      content: "▾";
    }}
    .pkg-inner {{
      margin-top: 0.4rem;
      background: #ffffff;
      border-radius: 10px;
      border: 1px solid #d6dfd9;
      padding: 0.6rem 0.8rem 0.9rem;
    }}
    .pkg-toolbar {{
      display: flex;
      align-items: center;
      gap: 0.7rem;
      font-size: 0.8rem;
      margin-bottom: 0.5rem;
      color: #6d7872;
    }}
    .pkg-toolbar button {{
      border-radius: 999px;
      border: 1px solid #c5d0ca;
      padding: 0.15rem 0.7rem;
      font-size: 0.78rem;
      cursor: pointer;
      background: #f7f9f8;
      color: #313a35;
    }}
    .pkg-toolbar button:hover {{
      background: #e5f3d4;
      border-color: #b0c4ad;
    }}
    .pkg-toolbar button.pkg-filter-active {{
      background: #e5f3d4;
      border-color: #73ba25;
      color: #2e7d32;
      font-weight: 600;
    }}
    table.pkg-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.8rem;
    }}
    table.pkg-table th,
    table.pkg-table td {{
      padding: 0.3rem 0.4rem;
      border-bottom: 1px solid #e0e7e2;
      text-align: left;
      vertical-align: top;
      white-space: nowrap;
    }}
    table.pkg-table th {{
      font-weight: 600;
      color: #313a35;
      background: #f1f4f2;
    }}
    table.pkg-table tr:last-child td {{
      border-bottom: none;
    }}
    .pkg-row-normal {{
      background: #ffffff;
    }}
    .pkg-row-release-mismatch {{
      background: #fff4e1;
    }}
    .pkg-row-version-mismatch {{
      background: #ffebee;
    }}
    .pkg-missing {{
      color: #c62828;
      font-weight: 600;
    }}

    .inc-section {{
      margin-top: 1.5rem;
      background: #73ba25
      border-radius: 14px;
      border: 2px solid var(--accent);
      padding: 0.4rem 0.9rem 0.7rem;
    }}
    .inc-summary {{
      cursor: pointer;
      font-weight: 600;
      font-size: 0.95rem;
      color: #252c29;
      list-style: none;
    }}
    .inc-summary::-webkit-details-marker {{
      display: none;
    }}
    .inc-summary::before {{
      content: "▸";
      display: inline-block;
      margin-right: 0.4rem;
      transform: translateY(-1px);
      font-size: 0.9rem;
      color: #6d7872;
    }}
    .inc-section[open] .inc-summary::before {{
      content: "▾";
    }}
    .inc-inner {{
      margin-top: 0.4rem;
      background: #ffffff;
      border-radius: 10px;
      border: 1px solid #d6dfd9;
      padding: 0.6rem 0.8rem 0.9rem;
    }}
    .inc-layout {{
      display: flex;
      gap: 1.6rem;
      align-items: flex-start;
      flex-wrap: wrap;
    }}
    .inc-column-header {{
      font-size: 0.86rem;
      color: #6d7872;
      margin-bottom: 0.35rem;
    }}
    table.inc-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.8rem;
    }}
    table.inc-table th,
    table.inc-table td {{
      padding: 0.3rem 0.4rem;
      border-bottom: 1px solid #e0e7e2;
      text-align: left;
      vertical-align: top;
      white-space: nowrap;
    }}
    table.inc-table th {{
      font-weight: 600;
      color: #313a35;
      background: #f1f4f2;
    }}
    table.inc-table tr:last-child td {{
      border-bottom: none;
    }}
    .inc-pkg-present {{
      color: #2e7d32;
      font-weight: 600;
    }}
    .inc-pkg-partial {{
      color: #c47f00;
      font-weight: 600;
    }}
    .inc-pkg-missing {{
      color: #c62828;
      font-weight: 600;
    }}

    .toolbar {{
      margin: 0.9rem 0 1.3rem;
      padding: 0.55rem 1rem;
      background: var(--bg-soft);
      border-radius: 999px;
      border: 1px solid var(--border-soft);
      display: inline-flex;
      align-items: center;
      gap: 0.9rem;
      font-size: 0.82rem;
    }}
    .toolbar-label {{
      font-weight: 600;
      color: #313a35;
    }}
    .status-filter {{
      display: inline-flex;
      gap: 0.6rem;
      align-items: center;
      flex-wrap: wrap;
    }}
    .status-filter label {{
    display: inline-flex;
    align-items: center;
    gap: 0.25rem;
    cursor: pointer;
    padding: 0.08rem 0.45rem;
    border-radius: 999px;
    border: 1px solid #d6dfd9;
    font-weight: 500;
    font-size: 0.8rem;
    }}

    /* OK */
    .status-filter label[data-status="ok"] {{
    background: #e4f3e6;
    color: #2e7d32;
    border-color: #c9e7cd;
    }}

    /* Changed */
    .status-filter label[data-status="changed"] {{
    background: #fff4e1;
    color: #c47f00;
    border-color: #f1d8aa;
    }}

    /* Failed */
    .status-filter label[data-status="failed"] {{
    background: #ffebee;
    color: #c62828;
    border-color: #f4c2c4;
    }}

    /* Skipped */
    .status-filter label[data-status="skipped"] {{
    background: #eeeeee;
    color: #616161;
    border-color: #d1d1d1;
    }}

    /* Unreachable */
    .status-filter label[data-status="unreachable"] {{
    background: #f3e5f5;
    color: #6a1b9a;
    border-color: #e4c2ec;
    }}

    /* Rescued */
    .status-filter label[data-status="rescued"] {{
    background: #e1f5fe;
    color: #0277bd;
    border-color: #b4e4f6;
    }}

    /* Ignored */
    .status-filter label[data-status="ignored"] {{
    background: #eceff1;
    color: #455a64;
    border-color: #cfd8dc;
    }}
    .status-filter input[type="checkbox"] {{
      accent-color: var(--accent);
    }}
    .toolbar button {{
      border: 1px solid rgba(115,186,37,0.8);
      border-radius: 999px;
      padding: 0.18rem 0.85rem;
      font-size: 0.78rem;
      cursor: pointer;
      background: #ffffff;
      color: var(--accent-dark);
      text-transform: uppercase;
      letter-spacing: 0.08em;
    }}
    .toolbar button:hover {{
      background: var(--accent-soft);
    }}

    .layout {{
      display: flex;
      gap: 1.6rem;
      align-items: flex-start;
      margin-top: 0.2rem;
    }}
    .column {{
      flex: 1 1 0;
      min-width: 0;
    }}
    .column-header {{
      margin-bottom: 0.55rem;
      font-size: 0.86rem;
      color: var(--text-muted);
    }}
    .column-header strong {{
      color: #252c29;
    }}

    .play {{
      margin: 0.6rem 0;
      padding: 0.25rem 0.2rem 0.45rem;
      background: #f1f4f2;
      border-radius: 10px;
      border: 1px solid #d2dcd6;
    }}

    .play-summary {{
      padding: 0.45rem 0.75rem;
      background: #ffffff;
      border-radius: 8px;
      box-shadow: 0 2px 4px rgba(0,0,0,0.05);
      font-weight: 600;
      display: flex;
      align-items: center;
      justify-content: space-between;
      border-left: 4px solid var(--accent);
      border-right: 1px solid rgba(0,0,0,0.02);
    }}
    .play-failed > .play-summary {{
      background: var(--danger-soft);
      border-left-color: var(--danger);
    }}
    .play-name {{
      margin-right: 1rem;
      font-size: 0.92rem;
      color: #242b27;
    }}
    .play-stats span {{
      margin-left: 0.35rem;
      font-size: 0.8rem;
      padding: 0.1rem 0.4rem;
      border-radius: 999px;
      background: #ffffff;
      border: 1px solid #d4ddd6;
    }}
    .stat-ok {{ color: #2e7d32; }}
    .stat-changed {{ color: #c47f00; }}
    .stat-failed {{ color: #c62828; }}
    .stat-skipped {{ color: #616161; }}
    .stat-unreachable {{ color: #6a1b9a; }}
    .stat-rescued {{ color: #0277bd; }}
    .stat-ignored {{ color: #455a64; }}

    .play-body {{
      margin-left: 0.85rem;
      padding: 0.5rem 0.2rem 0.3rem 0.85rem;
      border-left: 2px solid #c2cec7;
    }}

    .task {{
      margin: 0.22rem 0;
    }}
    .task.hidden {{
      display: none;
    }}
    .task summary {{
      padding: 0.24rem 0.6rem;
      background: #ffffff;
      border-radius: 6px;
      box-shadow: 0 1px 2px rgba(0,0,0,0.06);
      font-size: 0.9rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      border: 1px solid #d6dfd9;
    }}
    .task-main {{
      display: flex;
      flex-wrap: nowrap;
      gap: 0.45rem;
      align-items: baseline;
      min-width: 0;
    }}
    .task-status {{
      font-weight: 700;
      text-transform: uppercase;
      font-size: 0.73rem;
      padding: 0.05rem 0.45rem;
      border-radius: 999px;
      flex-shrink: 0;
    }}
    .task-status-ok {{ background: #e4f3e6; color: #2e7d32; }}
    .task-status-changed {{ background: #fff4e1; color: #c47f00; }}
    .task-status-failed {{ background: #ffebee; color: #c62828; }}
    .task-status-skipped {{ background: #eeeeee; color: #616161; }}
    .task-status-unreachable {{ background: #f3e5f5; color: #6a1b9a; }}
    .task-status-rescued {{ background: #e1f5fe; color: #0277bd; }}
    .task-status-ignored {{ background: #eceff1; color: #455a64; }}

    .task-name {{
      font-weight: 500;
      min-width: 0;
      color: #252c29;
    }}
    .task-host {{
      font-size: 0.78rem;
      color: var(--text-muted);
      flex-shrink: 0;
    }}

    .task-body {{
      padding: 0.34rem 0.55rem 0.6rem 0.9rem;
      margin-top: 0.24rem;
      background: #ffffff;
      border-radius: 0 0 6px 6px;
      border-left: 2px solid var(--accent);
      border-top: 1px solid #e0e7e2;
    }}
    .kv {{
      font-size: 0.85rem;
      margin: 0.12rem 0;
      color: #353d39;
    }}
    .kv strong {{
      color: var(--accent-dark);
      font-weight: 600;
    }}

    pre {{
      font-size: 0.8rem;
      background: #171b18;
      color: #f3f7f4;
      padding: 0.45rem 0.7rem;
      border-radius: 5px;
      overflow-x: auto;
      border: 1px solid #2e3632;
    }}
    .sub-details summary {{
      background: transparent;
      border-radius: 0;
      box-shadow: none;
      padding-left: 0;
      font-size: 0.8rem;
      color: var(--accent-dark);
    }}
    .sub-details summary:hover {{
      text-decoration: underline;
    }}
    .sub-details {{
      margin-top: 0.18rem;
    }}

    .play.hidden {{
      display: none;
    }}
  </style>
</head>
<body>
  <div class="page-wrapper">
    <div class="page-header">
      <div class="title-block">
        <h1>{title}</h1>
        <p class="subtitle">Interactive Ansible log explorer with side-by-side comparison and status filtering.</p>
      </div>
      <div class="product-badge">
        <span class="product-badge-dot"></span>
        <span>SUSE QE-SAP</span>
      </div>
    </div>
""".format(
        title=html.escape(title),
    ))

    # Filter toolbar
    html_parts.append("""
    <details class="log-section">
      <summary class="log-summary">Ansible log analysis</summary>
      <div class="log-inner">
""")

    # Filter toolbar
    html_parts.append("""
    <div class="toolbar">
      <span class="toolbar-label">Filter by status:</span>
      <div class="status-filter">
        <label data-status="ok"><input type="checkbox" data-status="ok" checked>OK</label>
        <label data-status="changed"><input type="checkbox" data-status="changed" checked>Changed</label>
        <label data-status="failed"><input type="checkbox" data-status="failed" checked>Failed</label>
        <label data-status="skipped"><input type="checkbox" data-status="skipped" checked>Skipped</label>
        <label data-status="unreachable"><input type="checkbox" data-status="unreachable" checked>Unreachable</label>
        <label data-status="rescued"><input type="checkbox" data-status="rescued" checked>Rescued</label>
        <label data-status="ignored"><input type="checkbox" data-status="ignored" checked>Ignored</label>
      </div>
      <button type="button" id="filter-all">All</button>
      <button type="button" id="filter-none">None</button>
    </div>
""")

    # Environment info from parser(s)
    ans1 = (env1 or {}).get("ansible", "-")
    py1  = (env1 or {}).get("python", "-")
    j1   = (env1 or {}).get("jinja", "-")

    # Layout: single vs dual
    if plays2 is None:
        # Single log: show global env header above the layout
        html_parts.append(f"""
    <div class="env-header">
      <span><span class="env-header-label">Environment:</span></span>
      <span>ansible-core: <strong>{esc(ans1)}</strong></span>
      <span>python: <strong>{esc(py1)}</strong></span>
      <span>jinja: <strong>{esc(j1)}</strong></span>
    </div>
""")
        html_parts.append(
            "    <h2>Log file: {log}</h2>\n".format(log=esc(log_name1))
        )
        html_parts.append("    <div class=\"layout\">\n")
        html_parts.append("      <div class=\"column\">\n")
        html_parts.append(
            "        <div class=\"column-header\"><strong>Log:</strong> {log}</div>\n".format(
                log=esc(log_name1)
            )
        )
        html_parts.append(render_column_html(plays, esc))
        html_parts.append("      </div>\n")
        html_parts.append("    </div>\n")
    else:
        # Two logs: env info goes into each column header
        ans2 = (env2 or {}).get("ansible", "-")
        py2  = (env2 or {}).get("python", "-")
        j2   = (env2 or {}).get("jinja", "-")

        html_parts.append(
            "    <h2>Comparing two logs side by side</h2>\n"
        )
        html_parts.append("    <div class=\"layout\">\n")

        # Left column
        html_parts.append("      <div class=\"column\">\n")
        html_parts.append(
            "        <div class=\"column-header\">"
            f"<strong>Left log:</strong> {esc(log_name1)}"
            "<br><span class=\"env-header-small\">"
            f"ansible-core: <strong>{esc(ans1)}</strong> · "
            f"python: <strong>{esc(py1)}</strong> · "
            f"jinja: <strong>{esc(j1)}</strong>"
            "</span></div>\n"
        )
        html_parts.append(render_column_html(plays, esc))
        html_parts.append("      </div>\n")

        # Right column
        html_parts.append("      <div class=\"column\">\n")
        html_parts.append(
            "        <div class=\"column-header\">"
            f"<strong>Right log:</strong> {esc(log_name2)}"
            "<br><span class=\"env-header-small\">"
            f"ansible-core: <strong>{esc(ans2)}</strong> · "
            f"python: <strong>{esc(py2)}</strong> · "
            f"jinja: <strong>{esc(j2)}</strong>"
            "</span></div>\n"
        )
        html_parts.append(render_column_html(plays2, esc))
        html_parts.append("      </div>\n")

        html_parts.append("    </div>\n")

    # Close the log-section wrapper
    html_parts.append("""
      </div>
    </details>
""")

    # PACKAGE COMPARISON AREA BELOW
    host_pkgs1 = pkg1 or {}
    host_pkgs2 = pkg2 or {}

    # Only render if we have any package facts at all
    if host_pkgs1 or host_pkgs2:
        html_parts.append("""
    <details class="pkg-section">
      <summary class="pkg-summary">Package facts comparison</summary>
      <div class="pkg-inner">
""")

        hosts1 = sorted(host_pkgs1.keys())
        hosts2 = sorted(host_pkgs2.keys())

        if not plays2:
            # Single log: package x host table
            all_pkgs1: set[str] = set()
            for h, pkgs in host_pkgs1.items():
                all_pkgs1.update(pkgs.keys())
            all_pkgs1 = set(all_pkgs1)

            html_parts.append("""
        <table class="pkg-table">
          <thead>
            <tr>
              <th>Package</th>
              <th>Host</th>
              <th>Version</th>
              <th>Release</th>
            </tr>
          </thead>
          <tbody>
""")

            for pkg_name in sorted(all_pkgs1):
                # For single log we keep rows neutral (normal)
                for idx, host in enumerate(hosts1):
                    ver, rel = host_pkgs1.get(host, {}).get(pkg_name, (None, None))
                    if ver is None and rel is None:
                        # Package not on this host → skip row in single-log view
                        continue

                    if idx == 0:
                        html_parts.append(
                            "            <tr class=\"pkg-row pkg-row-normal\" data-pkg-type=\"normal\">"
                            f"<td>{esc(pkg_name)}</td>"
                            f"<td>{esc(host)}</td>"
                            f"<td>{esc(ver) if ver is not None else '-'}</td>"
                            f"<td>{esc(rel) if rel is not None else '-'}</td>"
                            "</tr>\n"
                        )
                    else:
                        html_parts.append(
                            "            <tr class=\"pkg-row pkg-row-normal\" data-pkg-type=\"normal\">"
                            "<td></td>"
                            f"<td>{esc(host)}</td>"
                            f"<td>{esc(ver) if ver is not None else '-'}</td>"
                            f"<td>{esc(rel) if rel is not None else '-'}</td>"
                            "</tr>\n"
                        )

            html_parts.append("""
          </tbody>
        </table>
""")
        else:
            # Dual log: per-package, per-host comparison

            # All package names from both logs
            all_pkgs: set[str] = set()
            for pkgs in host_pkgs1.values():
                all_pkgs.update(pkgs.keys())
            for pkgs in host_pkgs2.values():
                all_pkgs.update(pkgs.keys())
            all_pkgs = set(all_pkgs)

            html_parts.append("""
        <div class="pkg-toolbar">
          <span>Show rows:</span>
          <button type="button" data-pkg-filter="all" class="pkg-filter-active">All</button>
          <button type="button" data-pkg-filter="release">Release mismatch only</button>
          <button type="button" data-pkg-filter="version">Version/missing mismatch only</button>
        </div>
        <table class="pkg-table">
          <thead>
            <tr>
              <th>Package</th>
              <th>Host (left)</th>
              <th>Version (left)</th>
              <th>Release (left)</th>
              <th>Host (right)</th>
              <th>Version (right)</th>
              <th>Release (right)</th>
            </tr>
          </thead>
          <tbody>
""")

            set_hosts1 = set(hosts1)
            set_hosts2 = set(hosts2)

            for pkg_name in sorted(all_pkgs):
                # Presence on hosts in each log
                hosts1_with = {h for h in hosts1 if pkg_name in host_pkgs1.get(h, {})}
                hosts2_with = {h for h in hosts2 if pkg_name in host_pkgs2.get(h, {})}

                # Is the package present on all hosts of each log?
                all_present_log1 = bool(hosts1) and hosts1_with == set_hosts1
                all_present_log2 = bool(hosts2) and hosts2_with == set_hosts2

                # Determine row type: normal / release / version (for filters + coloring)
                if not (all_present_log1 and all_present_log2):
                    # Not available in all hosts/logs → treat as "version mismatch"
                    row_type = "version"
                    row_class = "pkg-row-version-mismatch"
                else:
                    # Present in all hosts in both logs; compare versions/releases
                    versions1 = {host_pkgs1[h][pkg_name][0] for h in hosts1}
                    versions2 = {host_pkgs2[h][pkg_name][0] for h in hosts2}

                    if versions1 != versions2:
                        row_type = "version"
                        row_class = "pkg-row-version-mismatch"
                    else:
                        releases1 = {host_pkgs1[h][pkg_name][1] for h in hosts1}
                        releases2 = {host_pkgs2[h][pkg_name][1] for h in hosts2}
                        if releases1 != releases2:
                            row_type = "release"
                            row_class = "pkg-row-release-mismatch"
                        else:
                            row_type = "normal"
                            row_class = "pkg-row-normal"

                # Show all hosts (union) in alphabetical order
                union_hosts = sorted(set_hosts1 | set_hosts2)
                first_row = True
                for host in union_hosts:
                    v1, r1 = host_pkgs1.get(host, {}).get(pkg_name, (None, None))
                    v2, r2 = host_pkgs2.get(host, {}).get(pkg_name, (None, None))

                    if first_row:
                        html_parts.append(
                            f"            <tr class=\"pkg-row {row_class}\" data-pkg-type=\"{row_type}\">"
                            f"<td>{esc(pkg_name)}</td>"
                            f"<td>{esc(host) if host in set_hosts1 else '-'}</td>"
                            f"<td>{esc(v1) if v1 is not None else '-'}</td>"
                            f"<td>{esc(r1) if r1 is not None else '-'}</td>"
                            f"<td>{esc(host) if host in set_hosts2 else '-'}</td>"
                            f"<td>{esc(v2) if v2 is not None else '-'}</td>"
                            f"<td>{esc(r2) if r2 is not None else '-'}</td>"
                            "</tr>\n"
                        )
                        first_row = False
                    else:
                        html_parts.append(
                            f"            <tr class=\"pkg-row {row_class}\" data-pkg-type=\"{row_type}\">"
                            "<td></td>"
                            f"<td>{esc(host) if host in set_hosts1 else '-'}</td>"
                            f"<td>{esc(v1) if v1 is not None else '-'}</td>"
                            f"<td>{esc(r1) if r1 is not None else '-'}</td>"
                            f"<td>{esc(host) if host in set_hosts2 else '-'}</td>"
                            f"<td>{esc(v2) if v2 is not None else '-'}</td>"
                            f"<td>{esc(r2) if r2 is not None else '-'}</td>"
                            "</tr>\n"
                        )

            html_parts.append("""
          </tbody>
        </table>
""")

        html_parts.append("""
      </div>
    </details>
""")

    # INCIDENT_PACKAGE SECTION
    inc1 = inc1 or {}
    inc2 = inc2 or {}

    # Only render if we have any incident mapping at all
    if inc1 or inc2:
        html_parts.append("""
    <details class="inc-section">
      <summary class="inc-summary">Incident packages (from openQA)</summary>
      <div class="inc-inner">
""")

        # Helper: sort incident IDs numerically if possible
        def _sorted_incidents(mapping):
            def sort_key(k):
                s = str(k)
                if s.isdigit():
                    return (0, int(s))
                return (1, s)
            return [str(k) for k in sorted(mapping.keys(), key=sort_key)]

        # Does this log have ansible package data?
        has_pkg1 = bool(pkg1)
        has_pkg2 = bool(pkg2)

        if not plays2:
            # Single log: one table, 2 columns: Incident | Package
            html_parts.append("""
        <table class="inc-table">
          <thead>
            <tr>
              <th>Incident</th>
              <th>Package</th>
            </tr>
          </thead>
          <tbody>
""")
            for inc_id in _sorted_incidents(inc1):
                pkgs = inc1.get(inc_id) or []
                if not pkgs:
                    pkgs = ["-"]

                first = True
                for pkg in pkgs:
                    # color logic based on hosts:
                    #  - green: present in all hosts
                    #  - orange: present in some, but not all
                    #  - red: not present in any host
                    if not host_pkgs1:
                        cls = ""  # no package facts collected
                    else:
                        hosts1 = sorted(host_pkgs1.keys())
                        hosts_with_pkg = [h for h in hosts1 if pkg in host_pkgs1.get(h, {})]
                        if not hosts_with_pkg:
                            cls = "inc-pkg-missing"
                        elif len(hosts_with_pkg) == len(hosts1):
                            cls = "inc-pkg-present"
                        else:
                            cls = "inc-pkg-partial"

                    if first:
                        html_parts.append(
                            "            <tr>"
                            f"<td>{esc(inc_id)}</td>"
                            f"<td><span class=\"{cls}\">{esc(pkg)}</span></td>"
                            "</tr>\n"
                        )
                        first = False
                    else:
                        html_parts.append(
                            "            <tr>"
                            "<td></td>"
                            f"<td><span class=\"{cls}\">{esc(pkg)}</span></td>"
                            "</tr>\n"
                        )

            html_parts.append("""
          </tbody>
        </table>
""")
        else:
            # Two logs: side-by-side tables in a flex layout
            html_parts.append("""
        <div class="inc-layout">
          <div class="column">
            <div class="inc-column-header"><strong>Left log incidents</strong></div>
            <table class="inc-table">
              <thead>
                <tr>
                  <th>Incident</th>
                  <th>Package</th>
                </tr>
              </thead>
              <tbody>
""")
            # Left table
            for inc_id in _sorted_incidents(inc1):
                pkgs = inc1.get(inc_id) or []
                if not pkgs:
                    pkgs = ["-"]

                first = True
                for pkg in pkgs:
                    if not host_pkgs1:
                        cls = ""
                    else:
                        hosts1 = sorted(host_pkgs1.keys())
                        hosts_with_pkg = [h for h in hosts1 if pkg in host_pkgs1.get(h, {})]
                        if not hosts_with_pkg:
                            cls = "inc-pkg-missing"
                        elif len(hosts_with_pkg) == len(hosts1):
                            cls = "inc-pkg-present"
                        else:
                            cls = "inc-pkg-partial"

                    if first:
                        html_parts.append(
                            "                <tr>"
                            f"<td>{esc(inc_id)}</td>"
                            f"<td><span class=\"{cls}\">{esc(pkg)}</span></td>"
                            "</tr>\n"
                        )
                        first = False
                    else:
                        html_parts.append(
                            "                <tr>"
                            "<td></td>"
                            f"<td><span class=\"{cls}\">{esc(pkg)}</span></td>"
                            "</tr>\n"
                        )

            html_parts.append("""
              </tbody>
            </table>
          </div>
          <div class="column">
            <div class="inc-column-header"><strong>Right log incidents</strong></div>
            <table class="inc-table">
              <thead>
                <tr>
                  <th>Incident</th>
                  <th>Package</th>
                </tr>
              </thead>
              <tbody>
""")

            # Right table
            for inc_id in _sorted_incidents(inc2):
                pkgs = inc2.get(inc_id) or []
                if not pkgs:
                    pkgs = ["-"]

                first = True
                for pkg in pkgs:
                    if not host_pkgs2:
                        cls = ""
                    else:
                        hosts2 = sorted(host_pkgs2.keys())
                        hosts_with_pkg = [h for h in hosts2 if pkg in host_pkgs2.get(h, {})]
                        if not hosts_with_pkg:
                            cls = "inc-pkg-missing"
                        elif len(hosts_with_pkg) == len(hosts2):
                            cls = "inc-pkg-present"
                        else:
                            cls = "inc-pkg-partial"

                    if first:
                        html_parts.append(
                            "                <tr>"
                            f"<td>{esc(inc_id)}</td>"
                            f"<td><span class=\"{cls}\">{esc(pkg)}</span></td>"
                            "</tr>\n"
                        )
                        first = False
                    else:
                        html_parts.append(
                            "                <tr>"
                            "<td></td>"
                            f"<td><span class=\"{cls}\">{esc(pkg)}</span></td>"
                            "</tr>\n"
                        )

            html_parts.append("""
              </tbody>
            </table>
          </div>
        </div>
""")

        html_parts.append("""
      </div>
    </details>
""")

    # Filtering script
    html_parts.append("""
    <script>
      (function() {
        const checkboxes = document.querySelectorAll('.status-filter input[type="checkbox"]');
        const btnAll = document.getElementById('filter-all');
        const btnNone = document.getElementById('filter-none');

        function applyFilter() {
          const allowed = new Set(
            Array.from(checkboxes)
              .filter(cb => cb.checked)
              .map(cb => cb.getAttribute('data-status'))
          );

          // tasks
          const tasks = document.querySelectorAll('.task');
          tasks.forEach(task => {
            const st = task.getAttribute('data-status');
            if (!st || allowed.has(st)) {
              task.classList.remove('hidden');
            } else {
              task.classList.add('hidden');
            }
          });

          // plays: hide plays that have no visible tasks
          const plays = document.querySelectorAll('.play');
          plays.forEach(play => {
            const visibleTask = play.querySelector('.task:not(.hidden)');
            if (visibleTask) {
              play.classList.remove('hidden');
            } else {
              play.classList.add('hidden');
            }
          });
        }

        checkboxes.forEach(cb => {
          cb.addEventListener('change', applyFilter);
        });

        if (btnAll) {
          btnAll.addEventListener('click', function() {
            checkboxes.forEach(cb => cb.checked = true);
            applyFilter();
          });
        }

        if (btnNone) {
          btnNone.addEventListener('click', function() {
            checkboxes.forEach(cb => cb.checked = false);
            applyFilter();
          });
        }

        // Initial filter pass for tasks
        applyFilter();

        // ----- Package comparison filters (if present) -----
        const pkgButtons = document.querySelectorAll('[data-pkg-filter]');
        const pkgRows = document.querySelectorAll('.pkg-row');

        if (pkgButtons.length && pkgRows.length) {
          function applyPkgFilter(mode) {
            pkgRows.forEach(row => {
              const t = row.getAttribute('data-pkg-type') || 'normal';
              if (mode === 'all') {
                row.style.display = '';
              } else if (mode === 'release') {
                row.style.display = (t === 'release') ? '' : 'none';
              } else if (mode === 'version') {
                row.style.display = (t === 'version') ? '' : 'none';
              }
            });
          }

          pkgButtons.forEach(btn => {
            btn.addEventListener('click', function() {
              const mode = btn.getAttribute('data-pkg-filter') || 'all';

              pkgButtons.forEach(b => b.classList.remove('pkg-filter-active'));
              btn.classList.add('pkg-filter-active');

              applyPkgFilter(mode);
            });
          });

          // Initial: show all
          applyPkgFilter('all');
        }
      })();
    </script>
  </div>
</body>
</html>
""")

    return "".join(html_parts)

def render_column_html(plays: list[Play], esc) -> str:
    """
    Render the inner HTML for a single log (one column).
    Plays are collapsed by default.
    """
    parts: list[str] = []

    if not plays:
        parts.append("<p>No plays detected.</p>\n")
        return "".join(parts)

    for i, play in enumerate(plays, start=1):
        stats = play.stats()
        has_fail = stats["failed"] > 0 or stats["unreachable"] > 0
        play_classes = "play"
        if has_fail:
            play_classes += " play-failed"

        parts.append(f'<details class="{play_classes}">\n')  # collapsed by default
        parts.append('  <summary class="play-summary">\n')
        parts.append('    <span class="play-name">#{idx} PLAY: {name}</span>\n'.format(
            idx=i,
            name=esc(play.name),
        ))
        parts.append('    <span class="play-stats">')
        if play.tasks:
            parts.append(
                '<span class="stat-ok">OK: {}</span>'.format(stats["ok"])
            )
            parts.append(
                '<span class="stat-changed">CHANGED: {}</span>'.format(stats["changed"])
            )
            parts.append(
                '<span class="stat-failed">FAILED: {}</span>'.format(stats["failed"])
            )
            parts.append(
                '<span class="stat-skipped">SKIPPED: {}</span>'.format(stats["skipped"])
            )
            parts.append(
                '<span class="stat-unreachable">UNREACHABLE: {}</span>'.format(stats["unreachable"])
            )
            if stats["rescued"]:
                parts.append(
                    '<span class="stat-rescued">RESCUED: {}</span>'.format(stats["rescued"])
                )
            if stats["ignored"]:
                parts.append(
                    '<span class="stat-ignored">IGNORED: {}</span>'.format(stats["ignored"])
                )
        parts.append('</span>\n')
        parts.append('  </summary>\n')

        parts.append('  <div class="play-body">\n')

        for t in play.tasks:
            st = t.status.lower()
            known = {
                "ok", "changed", "failed", "skipped",
                "unreachable", "rescued", "ignored"
            }
            st_class = f"task-status-{st}" if st in known else "task-status"

            parts.append(f'    <details class="task" data-status="{esc(st)}">\n')
            parts.append('      <summary>\n')
            parts.append('        <div class="task-main">\n')
            parts.append(
                '          <span class="task-status {cls}">{st}</span>\n'.format(
                    cls=st_class,
                    st=esc(st),
                )
            )
            parts.append(
                '          <span class="task-name">{name}</span>\n'.format(
                    name=esc(t.name)
                )
            )
            if t.host:
                parts.append(
                    '          <span class="task-host">@{host}</span>\n'.format(
                        host=esc(t.host)
                    )
                )
            parts.append('        </div>\n')
            parts.append('      </summary>\n')

            parts.append('      <div class="task-body">\n')
            parts.append(
                '        <div class="kv"><strong>Status:</strong> {st}</div>\n'.format(
                    st=esc(t.status)
                )
            )
            if t.host:
                parts.append(
                    '        <div class="kv"><strong>Host:</strong> {host}</div>\n'.format(
                        host=esc(t.host)
                    )
                )
            if t.rc is not None:
                parts.append(
                    '        <div class="kv"><strong>RC:</strong> {rc}</div>\n'.format(
                        rc=t.rc
                    )
                )

            # timestamps
            if t.start or t.end or t.delta:
                if t.start:
                    parts.append(
                        '        <div class="kv"><strong>Start:</strong> {v}</div>\n'.format(
                            v=esc(t.start)
                        )
                    )
                if t.end:
                    parts.append(
                        '        <div class="kv"><strong>End:</strong> {v}</div>\n'.format(
                            v=esc(t.end)
                        )
                    )
                if t.delta:
                    parts.append(
                        '        <div class="kv"><strong>Duration:</strong> {v}</div>\n'.format(
                            v=esc(t.delta)
                        )
                    )

            # message / stdout / stderr
            if t.msg:
                parts.append('        <details class="sub-details">\n')
                parts.append('          <summary>Message</summary>\n')
                parts.append('          <pre>{}</pre>\n'.format(esc(t.msg)))
                parts.append('        </details>\n')

            if t.stdout:
                parts.append('        <details class="sub-details">\n')
                parts.append('          <summary>Stdout</summary>\n')
                parts.append('          <pre>{}</pre>\n'.format(esc(t.stdout)))
                parts.append('        </details>\n')

            if t.stderr:
                parts.append('        <details class="sub-details">\n')
                parts.append('          <summary>Stderr</summary>\n')
                parts.append('          <pre>{}</pre>\n'.format(esc(t.stderr)))
                parts.append('        </details>\n')

            # Raw full block
            parts.append('        <details class="sub-details">\n')
            parts.append('          <summary>Full raw block</summary>\n')
            parts.append('          <pre>{}</pre>\n'.format(esc(t.raw_block)))
            parts.append('        </details>\n')

            parts.append('      </div>\n')
            parts.append('    </details>\n')

        parts.append('  </div>\n')
        parts.append('</details>\n')

    return "".join(parts)
