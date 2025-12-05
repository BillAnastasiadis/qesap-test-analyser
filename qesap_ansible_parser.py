#!/usr/bin/env python3
from __future__ import annotations

import re
import json
from dataclasses import dataclass, field
from collections import Counter
from pathlib import Path


# Data structures

@dataclass
class TaskResult:
    name: str
    host: str | None
    status: str          # ok / failed / changed / skipped / unreachable / ...
    raw_block: str       # full text block for "details"
    msg: str | None = None
    rc: int | None = None
    stdout: str | None = None
    stderr: str | None = None
    start: str | None = None
    end: str | None = None
    delta: str | None = None


@dataclass
class Play:
    name: str
    hosts: list[str] = field(default_factory=list)
    tasks: list[TaskResult] = field(default_factory=list)

    def stats(self) -> dict:
        c = Counter(t.status.lower() for t in self.tasks)
        return {
            "ok": c.get("ok", 0),
            "changed": c.get("changed", 0),
            "failed": c.get("failed", 0),
            "skipped": c.get("skipped", 0),
            "unreachable": c.get("unreachable", 0),
            "rescued": c.get("rescued", 0),
            "ignored": c.get("ignored", 0),
        }


# Parser

PLAY_RE = re.compile(r'PLAY \[(?P<name>.+?)\]')
TASK_HEADER_RE = re.compile(r'(TASK|RUNNING HANDLER) \[(?P<name>.+?)\]')

# Matches ok/changed/failed/skipped/etc result lines
TASK_RESULT_RE = re.compile(
    r'\b(?P<status>ok|failed|changed|skipped|skipping|unreachable|rescued|ignored|fatal):\s*'
    r'\[(?P<host>[^\]]+)\]\s*(?:=>\s*(?P<data>{.*))?',
    re.IGNORECASE,
)

HOST_PATTERN = re.compile(r'^[A-Za-z0-9_.:-]+$')

# Matches the ansible/python/jinja versions
ANSIBLE_VERSION_REG = re.compile(r'ansible \[core\s+([0-9.]+)\]', re.IGNORECASE)
PYTHON_VERSION_REG = re.compile(r'python version\s*=\s*([0-9.]+)', re.IGNORECASE)
JINJA_VERSION_REG  = re.compile(r'jinja version\s*=\s*([0-9.]+)',  re.IGNORECASE)


def is_probable_host(s: str) -> bool:
    """
    Heuristic filter: decide if 's' looks like an Ansible host name
    rather than some random debug list (e.g. ssh algorithms).
    """
    s = s.strip()
    if not s:
        return False
    if len(s) > 64:
        return False
    if not HOST_PATTERN.match(s):
        return False
    return True


class AnsibleLogParser:
    def __init__(self):
        self.plays: list[Play] = []
        self.current_play: Play | None = None
        self.current_task_header: str | None = None
        self.current_task: TaskResult | None = None
        # This is for the ansible-core/python/jinja header 
        self.ansible_version: str | None = None
        self.python_version: str | None = None
        self.jinja_version: str | None = None
        # This is for package facts, if found
        self.host_packages: dict[str, dict[str, tuple[str | None, str | None]]] = {}

    def parse_file(self, path: Path):
        with path.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                self._process_line(line.rstrip("\n"))

        if self.current_play is not None:
            self.plays.append(self.current_play)

        # second pass - tries to parse each task's raw_block
        for play in self.plays:
            for task in play.tasks:
                self._fill_fields_from_json(task)
                self._collect_package_facts(task)

        return self.plays
    
    def _fill_fields_from_json(self, task: TaskResult):
        """
        Look in the task.raw_block for JSON-like key/value fields and
        fill msg/rc/stdout/stderr/start/end/delta.

        This does not rely on a single valid JSON object (because the block
        can contain multiple or truncated ones); instead it scans the whole
        block and, for each field, takes the last occurrence.
        """
        block = task.raw_block or ""

        def last_match(pattern: str):
            m = None
            for m in re.finditer(pattern, block, re.MULTILINE):
                pass
            return m

        # rc
        m = last_match(r'"rc"\s*:\s*([0-9-]+)')
        if m:
            try:
                task.rc = int(m.group(1))
            except ValueError:
                pass

        # timestamps
        m = last_match(r'"start"\s*:\s*"([^"]+)"')
        if m:
            task.start = m.group(1)

        m = last_match(r'"end"\s*:\s*"([^"]+)"')
        if m:
            task.end = m.group(1)

        m = last_match(r'"delta"\s*:\s*"([^"]+)"')
        if m:
            task.delta = m.group(1)

        m = last_match(r'"msg"\s*:\s*"([^"]*)"')
        if m:
            task.msg = m.group(1)

        m = last_match(r'"stdout"\s*:\s*"((?:[^"\\]|\\.)*)"')
        if m:
            raw = m.group(1)
            try:
                task.stdout = bytes(raw, "utf-8").decode("unicode_escape")
            except Exception:
                task.stdout = raw

        m = last_match(r'"stderr"\s*:\s*"((?:[^"\\]|\\.)*)"')
        if m:
            raw = m.group(1)
            try:
                task.stderr = bytes(raw, "utf-8").decode("unicode_escape")
            except Exception:
                task.stderr = raw

    def _collect_package_facts(self, task: TaskResult) -> None:
        """
        If this is a 'Gather package facts' task, extract ansible_facts.packages
        and store per-host packages.

            host -> { package_name -> (version, release) }
        """
        if not task.name or "gather package facts" not in task.name.lower():
            return

        host = task.host or "(unknown-host)"

        data = self._extract_json_object(task.raw_block)
        if not data:
            return

        facts = data.get("ansible_facts") or {}
        packages = facts.get("packages")
        if not isinstance(packages, dict):
            return

        host_map = self.host_packages.setdefault(host, {})

        for pkg_name, entries in packages.items():
            if isinstance(entries, list) and entries:
                entry = entries[0]
            elif isinstance(entries, dict):
                entry = entries
            else:
                continue

            version = entry.get("version")
            release = entry.get("release")
            host_map[pkg_name] = (version, release)

    def _extract_json_object(self, text: str):
        """
        Scan the text for the first {...} region that parses as JSON.
        We first strip logger prefixes like 'DEBUG    OUTPUT:' from each line.
        """
        lines = text.splitlines()
        cleaned_lines = []

        for line in lines:
            # Strip the '... OUTPUT:' prefix if present - needed for QE-SAP-Deployment
            marker = "OUTPUT:"
            idx = line.find(marker)
            if idx != -1:
                payload = line[idx + len(marker):].lstrip()
            else:
                payload = line.strip()
            cleaned_lines.append(payload)

        s = "\n".join(cleaned_lines)
        n = len(s)

        for start in range(n):
            if s[start] != '{':
                continue
            depth = 0
            for i in range(start, n):
                ch = s[i]
                if ch == '{':
                    depth += 1
                elif ch == '}':
                    depth -= 1
                    if depth == 0:
                        candidate = s[start:i + 1]
                        candidate = (
                            candidate
                            .replace("True", "true")
                            .replace("False", "false")
                            .replace("None", "null")
                        )
                        try:
                            return json.loads(candidate)
                        except Exception:
                            # failed → try the next '{'
                            break
        return None

    def _process_line(self, line: str):
        # Try to get ansible-core/python/jinja versions
        if self.ansible_version is None:
            m = ANSIBLE_VERSION_REG.search(line)
            if m:
                self.ansible_version = m.group(1)

        if self.python_version is None:
            m = PYTHON_VERSION_REG.search(line)
            if m:
                self.python_version = m.group(1)

        if self.jinja_version is None:
            m = JINJA_VERSION_REG.search(line)
            if m:
                self.jinja_version = m.group(1)
        
        # PLAY line - denotes playbook start
        m_play = PLAY_RE.search(line)
        if m_play:
            if self.current_play is not None:
                self.plays.append(self.current_play)
            name = m_play.group("name").strip()
            self.current_play = Play(name=name)
            self.current_task_header = None
            self.current_task = None
            return

        # TASK header line
        m_task_header = TASK_HEADER_RE.search(line)
        if m_task_header:
            self.current_task_header = m_task_header.group("name").strip()
            return

        # TASK result line
        m_result = TASK_RESULT_RE.search(line)
        if m_result:
            status = m_result.group("status").lower()
            host = m_result.group("host").strip()

            if status == "skipping":
                status = "skipped"
            if status == "fatal":
                status = "failed"

            # filter garbage stuff that may end up in host
            if not is_probable_host(host):
                if self.current_task is not None:
                    self.current_task.raw_block += "\n" + line
                return

            if self.current_play is None:
                # wif there's a task result outside of a play; create a default play
                self.current_play = Play(name="(no PLAY header)")

            if host and host not in self.current_play.hosts:
                self.current_play.hosts.append(host)

            self.current_task = TaskResult(
                name=self.current_task_header or "(unnamed task)",
                host=host,
                status=status,
                raw_block=line,
            )
            self.current_play.tasks.append(self.current_task)
            return

        # Otherwise, add this line to the current task's raw block
        if self.current_task is not None:
            self.current_task.raw_block += "\n" + line
