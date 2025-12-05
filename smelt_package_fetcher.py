#!/usr/bin/env python3
"""
Fetch incident -> package mapping from an openQA job via Smelt GraphQL.

Usage (CLI):
    python smelt_package_fetcher.py https://openqa.suse.de/tests/123456

Usage (imported):
    from smelt_package_fetcher import get_incident_packages_from_openqa

    res = get_incident_packages_from_openqa(
        "https://openqa.suse.de/tests/123456"
    )
"""

from __future__ import annotations

import argparse
import json
import os
from typing import Dict, List, Set

import requests


DEFAULT_GRAPHQL_ENDPOINT = "https://smelt.suse.de/graphql"


class OpenQAIncidentError(Exception):
    """Custom exception for this module."""


def _json_vars_url(openqa_test_url: str) -> str:
    """
    Takes an openQA test as arg (<openqa_url>/tests/<job_id>),
    and return the corresponding vars.json url.
    """
    openqa_test_url = openqa_test_url.rstrip("/")
    return f"{openqa_test_url}/file/vars.json"


def _fetch_vars_json(openqa_test_url: str, timeout: int = 30) -> dict:
    """Download vars.json for a provided test URL."""
    vars_url = _json_vars_url(openqa_test_url)
    try:
        resp = requests.get(vars_url, timeout=timeout)
    except requests.RequestException as e:
        raise OpenQAIncidentError(f"Failed to fetch vars.json from {vars_url}: {e}") from e

    if resp.status_code != 200:
        raise OpenQAIncidentError(
            f"vars.json request failed ({resp.status_code}) for {vars_url}"
        )

    try:
        return resp.json()
    except ValueError as e:
        raise OpenQAIncidentError(f"Invalid JSON in vars.json from {vars_url}: {e}") from e


def _extract_incident_ids_from_vars(vars_json: dict) -> Set[int]:
    """
    Parse vars.json for keys containing '_ISSUES' whose values are
    comma-separated integers. Return a set of incident IDs.
    """
    incident_ids: Set[int] = set()

    for key, value in vars_json.items():
        if "_ISSUES" not in key:
            continue

        if not isinstance(value, str):
            # pass if not string
            continue

        parts = [p.strip() for p in value.split(",") if p.strip()]
        if not parts:
            continue

        # Only accept if all items are integers
        if all(part.isdigit() for part in parts):
            for part in parts:
                incident_ids.add(int(part))

    return incident_ids


def _fetch_packages_for_incident(
    incident_id: int,
    graphql_endpoint: str = DEFAULT_GRAPHQL_ENDPOINT,
    token: str | None = None,
    timeout: int = 10,
) -> List[str]:
    """
    CPerform graphql query for given incident ID and return
    a list of package names (unique).
    """

    query = f"""\
        query getIncidentPackages {{
          incidents(incidentId: {incident_id}) {{
            edges {{
              node {{
                incidentId
                packages {{
                  edges {{
                    node {{
                      name
                    }}
                  }}
                }}
              }}
            }}
          }}
        }}
    """

    params = {
        "query": query,
        "operationName": "getIncidentPackages",
        "variables": "{}",
    }

    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        resp = requests.get(
            graphql_endpoint,
            params=params,
            headers=headers,
            timeout=timeout,
        )
    except requests.RequestException as e:
        raise OpenQAIncidentError(
            f"GraphQL request failed for incident {incident_id}: {e}"
        ) from e

    if resp.status_code != 200:
        try:
            error_payload = resp.json()
            msg = error_payload.get("errors") or error_payload
        except ValueError:
            msg = resp.text

        raise OpenQAIncidentError(
            f"GraphQL returned HTTP {resp.status_code} for incident {incident_id}. "
            f"Response body: {msg}"
        )

    try:
        data = resp.json()
    except ValueError as e:
        raise OpenQAIncidentError(
            f"Invalid JSON from GraphQL for incident {incident_id}: {e}"
        ) from e

    if "errors" in data and data["errors"]:
        raise OpenQAIncidentError(
            f"GraphQL errors for incident {incident_id}: {data['errors']}"
        )

    incidents = data.get("data", {}).get("incidents", {})
    edges = incidents.get("edges", []) or []

    package_names: Set[str] = set()

    for edge in edges:
        node = edge.get("node", {})
        packages = node.get("packages", {})
        pkg_edges = packages.get("edges", []) or []
        for pkg_edge in pkg_edges:
            pkg_node = pkg_edge.get("node", {})
            name = pkg_node.get("name")
            if isinstance(name, str) and name:
                package_names.add(name)

    return sorted(package_names)


def get_incident_packages_from_openqa(
    openqa_test_url: str,
    graphql_endpoint: str = DEFAULT_GRAPHQL_ENDPOINT,
    token: str | None = None,
    openqa_timeout: int = 30,
    graphql_timeout: int = 10,
) -> Dict[int, List[str]]:
    """
    Main importable function.

    Given an openqa test URL, it:
      1. Fetches vars.json.
      2. Extracts incident IDs from *_ISSUES vars (comma-separated ints).
      3. For each incident ID, queries the Smelt graphql API for packages.
      4. Returns a dict: {incident_id (int): [list_of_package_names]}.

    :param openqa_test_url: URL in the form <openqa_url>/tests/<job_id>
    :param graphql_endpoint: GraphQL endpoint URL (default: https://smelt.suse.de/graphql)
    :param token: Optional bearer token. None, the function will look for SMELT_TOKEN env var.
    :param timeout: Timeout in seconds for HTTP requests.
    """
    vars_json = _fetch_vars_json(openqa_test_url, timeout=openqa_timeout)
    incident_ids = _extract_incident_ids_from_vars(vars_json)

    if not incident_ids:
        # No incidents found; return empty dict
        return {}

    if token is None:
        token = os.getenv("SMELT_TOKEN")

    result: Dict[int, List[str]] = {}

    for incident_id in sorted(incident_ids):
        packages = _fetch_packages_for_incident(
            incident_id,
            graphql_endpoint=graphql_endpoint,
            token=token,
            timeout=graphql_timeout,
        )
        result[incident_id] = packages

    return result


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch incident -> packages mapping from an openQA test via Smelt GraphQL."
    )
    parser.add_argument(
        "openqa_test_url",
        help="openQA test URL in the form <openqa_url>/tests/<job_id>",
    )
    parser.add_argument(
        "--graphql-endpoint",
        default=DEFAULT_GRAPHQL_ENDPOINT,
        help=f"GraphQL endpoint URL (default: {DEFAULT_GRAPHQL_ENDPOINT})",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=10,
        help="Timeout in seconds for HTTP requests (default: 10)",
    )
    parser.add_argument(
        "--token",
        default=None,
        help=(
            "Optional bearer token for Smelt. "
            "If omitted, the SMELT_TOKEN environment variable will be used if present."
        ),
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print the resulting dict as JSON.",
    )
    parser.add_argument(
        "--openqa-timeout",
        type=int,
        default=30,
        help="Timeout (seconds) for fetching vars.json from openqa (default: 30)",
    )

    parser.add_argument(
        "--graphql-timeout",
        type=int,
        default=10,
        help="Timeout (seconds) for GraphQL requests (default: 10)",
    )

    return parser.parse_args()


def main() -> None:
    args = _parse_args()

    try:
        mapping = get_incident_packages_from_openqa(
            args.openqa_test_url,
            graphql_endpoint=args.graphql_endpoint,
            token=args.token,
            openqa_timeout=args.openqa_timeout,
            graphql_timeout=args.graphql_timeout,
        )
    except OpenQAIncidentError as e:
        print(f"ERROR: {e}")
        raise SystemExit(1)

    if args.pretty:
        # Convert keys to strings for nicer json, useful for cli
        json_mapping = {str(k): v for k, v in mapping.items()}
        print(json.dumps(json_mapping, indent=2, sort_keys=True))
    else:
        # plain python dict
        print(mapping)


if __name__ == "__main__":
    main()