#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path
import argparse
import urllib.request
import urllib.error
import urllib.parse
import tempfile
import shutil

from smelt_package_fetcher import get_incident_packages_from_openqa
from qesap_ansible_parser import AnsibleLogParser
from qesap_ansible_html import generate_html


def resolve_source(
    local_path: str | None,
    url: str | None,
    openqa_url: str | None,
    temp_files: list[Path],
    label: str,
) -> tuple[Path, str]:
    """
    Resolve a source (local file OR exact log url OR openQA url) into a local path + display name.
    """
    if local_path and (url or openqa_url):
        raise SystemExit(
            f"For {label} source, specify either a local logfile OR --get-url/--get-openqa, not both."
        )

    if local_path:
        p = Path(local_path)
        if not p.is_file():
            raise SystemExit(f"{label.capitalize()} log - file not found: {local_path}")
        return p, local_path

    if url:
        # Download the URL to a temp file
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                data = resp.read()
        except urllib.error.URLError as e:
            raise SystemExit(f"Failed to download {label} log from URL: {e}") from e

        tmp = Path(tempfile.mkstemp(prefix=f"ansible_log_{label}_", suffix=".log")[1])
        tmp.write_bytes(data)
        temp_files.append(tmp)
        return tmp, url

    if openqa_url:
        # For openqa, we must append the ansible log path.
        # The caller passes something like:
        #   https://openqa.suse.de/tests/123456
        # Here we fetch:
        #   <url>/file/deploy_qesap_ansible-qesap_exec_ansible.log.txt
        base = openqa_url.rstrip("/")
        log_url = f"{base}/file/deploy_qesap_ansible-qesap_exec_ansible.log.txt"

        try:
            with urllib.request.urlopen(log_url, timeout=30) as resp:
                data = resp.read()
        except urllib.error.URLError as e:
            print(
                f"Warning: failed to download {label} log from openqa ({log_url}): {e}. "
                "Continuing without Ansible log.",
                file=sys.stderr,
            )
            return None, openqa_url

        tmp = Path(tempfile.mkstemp(prefix=f"ansible_log_{label}_", suffix=".log")[1])
        tmp.write_bytes(data)
        temp_files.append(tmp)
        return tmp, log_url

    raise SystemExit(f"Nothing provided for {label} log.")


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(
        description="Analyze and compare Ansible logs, including package facts and openQA incident packages.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    # First source: positional logfile OR URL / openQA
    parser.add_argument(
        "logfile",
        nargs="?",
        help="Path to the first Ansible log file. If using --get-url/--get-openqa, this becomes optional.",
    )
    parser.add_argument(
        "outfile",
        nargs="?",
        help="Optional output HTML file. If omitted, derived from the first logfile/URL.",
    )

    parser.add_argument(
        "--get-url",
        help="Download ansible log from URL for first source.",
    )
    parser.add_argument(
        "--get-openqa",
        help="Fetch ansible log from an openQA test URL for first source.",
    )

    # Second source (comparison)
    parser.add_argument(
        "--second-log",
        help="Path to second Ansible log file to compare.",
    )
    parser.add_argument(
        "--get-url2",
        help="Download ansible log from URL for second source.",
    )
    parser.add_argument(
        "--get-openqa2",
        help="Fetch ansible log from an openQA test URL for second source.",
    )

    args = parser.parse_args(argv[1:])

    # If first source is URL/openQA and a positional was given,
    # treat that positional as OUTFILE (not as a local logfile),
    # unless the user already provided an explicit outfile.
    if (args.get_url or args.get_openqa) and args.logfile and not args.outfile:
        args.outfile = args.logfile
        args.logfile = None

    # First source: must exist (local OR url OR openqa)
    if not (args.logfile or args.get_url or args.get_openqa):
        print(
            f"Usage: {argv[0]} LOGFILE [OUTFILE] "
            "[--get-url URL | --get-openqa URL] "
            "[--second-log LOGFILE | --get-url2 URL | --get-openqa2 URL]",
            file=sys.stderr,
        )
        raise SystemExit(1)

    temp_files: list[Path] = []

    try:
        # Process first source
        log_path1, display_name1 = resolve_source(
            args.logfile,
            args.get_url,
            args.get_openqa,
            temp_files,
            label="first",
        )

        # Process second source, if it is provided
        has_second = bool(args.second_log or args.get_url2 or args.get_openqa2)
        log_path2: Path | None = None
        display_name2: str | None = None

        if has_second:
            log_path2, display_name2 = resolve_source(
                args.second_log,
                args.get_url2,
                args.get_openqa2,
                temp_files,
                label="second",
            )

        if args.outfile:
            out_path = Path(args.outfile)
        else:
            # derive from first source
            if args.get_url or args.get_openqa:
                if args.get_url: # if exact log URL
                    parsed = urllib.parse.urlparse(args.get_url)
                else: # if openqa test link
                    parsed = urllib.parse.urlparse(display_name1)
                name = Path(parsed.path).name or "ansible.log"
                out_path = Path(name + ".html")
            else:
                out_path = log_path1.with_suffix(log_path1.suffix + ".html")

        parser1 = AnsibleLogParser()
        plays1 = []
        pkg1: dict[str, dict[str, tuple[str | None, str | None]]] = {}

        if log_path1 is not None:
            plays1 = parser1.parse_file(log_path1)
            pkg1 = parser1.host_packages

        # Incident packages from openqa (first log - if applicable)
        inc1: dict[str, list[str]] = {}
        if getattr(args, "get_openqa", None):
            raw_inc1 = get_incident_packages_from_openqa(args.get_openqa)
            inc1 = {str(k): v for k, v in (raw_inc1 or {}).items()}

        plays2 = None
        env2 = None
        pkg2: dict[str, dict[str, tuple[str | None, str | None]]] | None = None
        inc2: dict[str, list[str]] = {}

        # Parse second log only if it exists
        if has_second and log_path2 is not None:
            parser2 = AnsibleLogParser()
            plays2 = parser2.parse_file(log_path2)
            env2 = {
                "ansible": parser2.ansible_version or "-",
                "python": parser2.python_version or "-",
                "jinja":  parser2.jinja_version or "-",
            }
            pkg2 = parser2.host_packages

        if getattr(args, "get_openqa2", None):
            raw_inc2 = get_incident_packages_from_openqa(args.get_openqa2)
            inc2 = {str(k): v for k, v in (raw_inc2 or {}).items()}

        env1 = {
            "ansible": parser1.ansible_version or "-",
            "python": parser1.python_version or "-",
            "jinja":  parser1.jinja_version or "-",
        }

        # Generate HTML (single or double, depending on args)
        title = "SUSE QE-SAP TEST COMPARISON AND ANALYSIS TOOL"
        html_text = generate_html(
            plays1,
            title=title,
            log_name1=display_name1,
            plays2=plays2,
            log_name2=display_name2,
            env1=env1,
            env2=env2,
            pkg1=pkg1,
            pkg2=pkg2,
            inc1=inc1,
            inc2=inc2,
        )

        out_path.write_text(html_text, encoding="utf-8")
        print(f"Wrote report to: {out_path}")

    finally:
        # Cleanup the downloaded fles
        for p in temp_files:
            try:
                p.unlink(missing_ok=True)
            except Exception:
                pass


if __name__ == "__main__":
    main(sys.argv)
