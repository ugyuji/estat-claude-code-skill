#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["requests>=2.31.0"]
# ///
"""
e-Stat API v3.0 CLI client.

Provides access to Japan's official statistics portal (e-Stat) via its REST API.
Supports all major endpoints: search, metadata, data retrieval, catalog,
dataset management, and batch operations.

Usage:
    estat.py search "人口" --limit 5 --summary
    estat.py meta 0003411595 --summary
    estat.py data 0003411595 --cd-cat01 01000 --summary
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any


import requests
from pathlib import Path

BASE_URL = "https://api.e-stat.go.jp/rest/3.0/app"
SKILL_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    """Load .env file from the skill directory if it exists."""
    env_file = SKILL_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip("\"'")
            if key not in os.environ:
                os.environ[key] = value


_load_dotenv()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def build_url(endpoint: str, fmt: str) -> str:
    """Build the full API URL based on format and endpoint name."""
    if fmt == "csv":
        # CSV uses getSimple prefix for applicable endpoints
        csv_map = {
            "getStatsList": "getSimpleStatsList",
            "getMetaInfo": "getSimpleMetaInfo",
            "getStatsData": "getSimpleStatsData",
            "getStatsDatas": "getSimpleStatsDatas",
        }
        ep = csv_map.get(endpoint, endpoint)
        return f"{BASE_URL}/{ep}"
    else:
        return f"{BASE_URL}/json/{endpoint}"


def api_get(endpoint: str, params: dict[str, Any], fmt: str) -> Any:
    """Perform a GET request to the e-Stat API."""
    url = build_url(endpoint, fmt)
    resp = requests.get(url, params=params, timeout=60)
    resp.raise_for_status()
    if fmt == "csv":
        return resp.text
    return resp.json()


def api_post(endpoint: str, data: dict[str, Any], fmt: str) -> Any:
    """Perform a POST request to the e-Stat API."""
    # Endpoints that only support XML (no /json/ prefix)
    xml_only = {"postDataset"}
    if fmt == "csv" and endpoint in ("getStatsDatas",):
        url = build_url(endpoint, fmt)
    elif endpoint in xml_only:
        url = f"{BASE_URL}/{endpoint}"
    elif fmt == "json":
        url = f"{BASE_URL}/json/{endpoint}"
    else:
        url = f"{BASE_URL}/{endpoint}"
    resp = requests.post(url, data=data, timeout=120)
    resp.raise_for_status()
    if fmt == "csv":
        return resp.text
    if endpoint in xml_only:
        # XML response — return raw text (no JSON parsing)
        return resp.text
    return resp.json()


def check_result(data: dict) -> bool:
    """Check API result status and print errors. Returns True if OK."""
    # The JSON response wraps everything under a top-level key like GET_STATS_LIST, etc.
    # We need to find the RESULT block inside.
    result = _find_result(data)
    if result is None:
        return True  # No RESULT block found, assume OK
    status = int(result.get("STATUS", 0))
    if status >= 100:
        msg = result.get("ERROR_MSG", "Unknown error")
        print(f"Error (status={status}): {msg}", file=sys.stderr)
        return False
    if status == 1:
        msg = result.get("ERROR_MSG", "No matching data found")
        print(f"Warning: {msg}", file=sys.stderr)
    return True


def _find_result(data: dict) -> dict | None:
    """Find the RESULT block in the response."""
    if "RESULT" in data:
        return data["RESULT"]
    for key, val in data.items():
        if isinstance(val, dict) and "RESULT" in val:
            return val["RESULT"]
    return None


def _find_data_block(data: dict, block_name: str) -> Any:
    """Find a named data block in the nested response.

    Returns the value associated with ``block_name`` (may be dict, list,
    str, etc.) or ``None`` if not found.
    """
    if block_name in data:
        return data[block_name]
    for key, val in data.items():
        if isinstance(val, dict):
            found = _find_data_block(val, block_name)
            if found is not None:
                return found
    return None


def _ensure_list(obj: Any) -> list:
    """Ensure the object is a list (JSON sometimes returns a single dict)."""
    if obj is None:
        return []
    if isinstance(obj, list):
        return obj
    return [obj]


def output_json(data: Any) -> None:
    """Print JSON output."""
    print(json.dumps(data, ensure_ascii=False, indent=2))


def output_csv(text: str) -> None:
    """Print CSV output."""
    print(text)


def get_next_key(data: dict) -> str | None:
    """Extract NEXT_KEY from the response for pagination."""
    # NEXT_KEY can be in various locations depending on endpoint
    nk = _find_data_block(data, "NEXT_KEY")
    if nk is not None:
        if isinstance(nk, dict):
            return nk.get("$") or nk.get("#text")
        return str(nk)
    # Also check in TABLE_INF or DATALIST_INF etc.
    for top_key in data:
        if isinstance(data[top_key], dict):
            for mid_key in data[top_key]:
                if isinstance(data[top_key][mid_key], dict):
                    if "NEXT_KEY" in data[top_key][mid_key]:
                        nk = data[top_key][mid_key]["NEXT_KEY"]
                        if isinstance(nk, dict):
                            return nk.get("$") or nk.get("#text")
                        return str(nk)
    return None


def strip_none(params: dict) -> dict:
    """Remove None values from params dict."""
    return {k: v for k, v in params.items() if v is not None}


# ---------------------------------------------------------------------------
# search (getStatsList)
# ---------------------------------------------------------------------------

def cmd_search(args: argparse.Namespace) -> None:
    params = strip_none({
        "appId": args.app_id,
        "lang": args.lang,
        "searchWord": args.keyword,
        "surveyYears": args.survey_years,
        "openYears": args.open_years,
        "statsField": args.stats_field,
        "statsCode": args.stats_code,
        "searchKind": args.search_kind,
        "collectArea": args.collect_area,
        "updatedDate": args.updated_date,
        "limit": args.limit,
    })

    if args.format == "csv":
        text = api_get("getStatsList", params, "csv")
        output_csv(text)
        return

    all_tables: list[dict] = []
    while True:
        data = api_get("getStatsList", params, "json")
        if not check_result(data):
            sys.exit(1)

        datalist = _find_data_block(data, "DATALIST_INF")
        if datalist is None:
            if not all_tables:
                print("No results found.", file=sys.stderr)
            break

        tables = _ensure_list(datalist.get("TABLE_INF", []))
        all_tables.extend(tables)

        if not args.all:
            break
        nk = get_next_key(data)
        if nk is None:
            break
        params["startPosition"] = nk

    if args.summary:
        print(f"Found {len(all_tables)} table(s):")
        print("-" * 80)
        for t in all_tables:
            tid = t.get("@id", "?")
            title_info = t.get("TITLE", {})
            if isinstance(title_info, dict):
                title = title_info.get("$", title_info.get("#text", str(title_info)))
            else:
                title = str(title_info)
            survey = t.get("SURVEY_DATE", "?")
            org = t.get("STAT_NAME", {})
            if isinstance(org, dict):
                org_name = org.get("$", org.get("#text", str(org)))
            else:
                org_name = str(org)
            open_date = t.get("OPEN_DATE", "?")
            print(f"  ID: {tid}")
            print(f"  Title: {title}")
            print(f"  Organization: {org_name}")
            print(f"  Survey Date: {survey}")
            print(f"  Open Date: {open_date}")
            print()
    else:
        output_json(all_tables if args.all else data)


# ---------------------------------------------------------------------------
# meta (getMetaInfo)
# ---------------------------------------------------------------------------

def cmd_meta(args: argparse.Namespace) -> None:
    params = strip_none({
        "appId": args.app_id,
        "lang": args.lang,
        "statsDataId": args.stats_data_id,
    })

    if args.format == "csv":
        text = api_get("getMetaInfo", params, "csv")
        output_csv(text)
        return

    data = api_get("getMetaInfo", params, "json")
    if not check_result(data):
        sys.exit(1)

    if args.summary:
        class_inf = _find_data_block(data, "CLASS_INF")
        if class_inf is None:
            print("No metadata found.", file=sys.stderr)
            return
        class_objs = _ensure_list(class_inf.get("CLASS_OBJ", []))
        print(f"Metadata dimensions ({len(class_objs)}):")
        print("-" * 80)
        for obj in class_objs:
            dim_id = obj.get("@id", "?")
            dim_name = obj.get("@name", "?")
            classes = _ensure_list(obj.get("CLASS", []))
            print(f"  [{dim_id}] {dim_name} ({len(classes)} codes)")
            for cls in classes[:20]:  # Show first 20
                code = cls.get("@code", "?")
                name = cls.get("@name", "?")
                level = cls.get("@level", "")
                unit = cls.get("@unit", "")
                indent = "    " + "  " * (int(level) - 1 if level and level.isdigit() and int(level) > 0 else 0)
                extra = f" [{unit}]" if unit else ""
                print(f"{indent}{code}: {name}{extra}")
            if len(classes) > 20:
                print(f"    ... and {len(classes) - 20} more")
            print()
    else:
        output_json(data)


# ---------------------------------------------------------------------------
# data (getStatsData)
# ---------------------------------------------------------------------------

def cmd_data(args: argparse.Namespace) -> None:
    params = strip_none({
        "appId": args.app_id,
        "lang": args.lang,
        "statsDataId": args.stats_data_id,
        "dataSetId": getattr(args, "dataset_id", None),
        "limit": args.limit,
        "metaGetFlg": "N" if args.no_meta else "Y",
        "cntGetFlg": "Y" if args.cnt_only else None,
        "replaceSpChar": str(args.replace_sp_char) if args.replace_sp_char is not None else None,
    })

    # Add filtering params
    for i in range(1, 16):
        attr = f"cd_cat{i:02d}"
        val = getattr(args, attr, None)
        if val:
            params[f"cdCat{i:02d}"] = val
        attr_from = f"cd_cat{i:02d}_from"
        val_from = getattr(args, attr_from, None)
        if val_from:
            params[f"cdCat{i:02d}From"] = val_from
        attr_to = f"cd_cat{i:02d}_to"
        val_to = getattr(args, attr_to, None)
        if val_to:
            params[f"cdCat{i:02d}To"] = val_to
        lv_attr = f"lv_cat{i:02d}"
        lv_val = getattr(args, lv_attr, None)
        if lv_val:
            params[f"lvCat{i:02d}"] = lv_val

    for name, param_name in [
        ("cd_area", "cdArea"), ("cd_area_from", "cdAreaFrom"), ("cd_area_to", "cdAreaTo"),
        ("cd_tab", "cdTab"), ("cd_tab_from", "cdTabFrom"), ("cd_tab_to", "cdTabTo"),
        ("cd_time", "cdTime"), ("cd_time_from", "cdTimeFrom"), ("cd_time_to", "cdTimeTo"),
        ("lv_tab", "lvTab"), ("lv_time", "lvTime"), ("lv_area", "lvArea"),
    ]:
        val = getattr(args, name, None)
        if val:
            params[param_name] = val

    if args.format == "csv":
        text = api_get("getStatsData", params, "csv")
        output_csv(text)
        return

    all_values: list[dict] = []
    class_inf = None

    while True:
        data = api_get("getStatsData", params, "json")
        if not check_result(data):
            sys.exit(1)

        stat_data = _find_data_block(data, "STATISTICAL_DATA")
        if stat_data is None:
            if not all_values:
                print("No data found.", file=sys.stderr)
            break

        if class_inf is None:
            class_inf = stat_data.get("CLASS_INF")

        data_inf = stat_data.get("DATA_INF", {})
        values = _ensure_list(data_inf.get("VALUE", []))
        all_values.extend(values)

        if not args.all:
            break
        nk = _find_data_block(stat_data, "NEXT_KEY")
        if nk is None:
            # Also check in TABLE_INF
            table_inf = stat_data.get("TABLE_INF", {})
            nk = table_inf.get("NEXT_KEY")
        if nk is None:
            nk = get_next_key(data)
        if nk is None:
            break
        if isinstance(nk, dict):
            nk = nk.get("$") or nk.get("#text")
        params["startPosition"] = str(nk)

    if args.cnt_only:
        # Count-only mode: just show the result
        output_json(data)
        return

    if args.summary:
        _data_summary(all_values, class_inf)
    else:
        if args.all:
            output_json(all_values)
        else:
            output_json(data)


def _data_summary(values: list[dict], class_inf: dict | None) -> None:
    """Print a human-readable summary of statistical data."""
    # Build code -> name mappings from CLASS_INF
    mappings: dict[str, dict[str, str]] = {}
    if class_inf:
        class_objs = _ensure_list(class_inf.get("CLASS_OBJ", []))
        for obj in class_objs:
            dim_id = obj.get("@id", "")
            classes = _ensure_list(obj.get("CLASS", []))
            code_map: dict[str, str] = {}
            for cls in classes:
                code = cls.get("@code", "")
                name = cls.get("@name", "")
                code_map[code] = name
            mappings[dim_id] = code_map

    # Determine which dimensions are present in the data
    if not values:
        print("No data values.", file=sys.stderr)
        return

    dim_keys = []
    sample = values[0]
    for key in ("@tab", "@cat01", "@cat02", "@cat03", "@cat04", "@cat05",
                "@cat06", "@cat07", "@cat08", "@cat09", "@cat10",
                "@cat11", "@cat12", "@cat13", "@cat14", "@cat15",
                "@area", "@time"):
        if key in sample:
            dim_keys.append(key)

    print(f"Data: {len(values)} value(s)")
    print("-" * 100)

    # Build header
    headers = []
    for dk in dim_keys:
        dim_id = dk.lstrip("@")
        dim_name = dim_id
        # Find human-readable dimension name
        if class_inf:
            for obj in _ensure_list(class_inf.get("CLASS_OBJ", [])):
                if obj.get("@id") == dim_id:
                    dim_name = obj.get("@name", dim_id)
                    break
        headers.append(dim_name)
    headers.append("Value")
    headers.append("Unit")

    # Print as table
    # Calculate column widths
    rows: list[list[str]] = []
    for v in values:
        row = []
        for dk in dim_keys:
            dim_id = dk.lstrip("@")
            code = v.get(dk, "")
            name = mappings.get(dim_id, {}).get(code, code)
            row.append(name)
        val = v.get("$", "")
        unit = v.get("@unit", "")
        row.append(str(val))
        row.append(unit)
        rows.append(row)

    # Calculate widths
    col_widths = [len(h) for h in headers]
    for row in rows[:200]:  # Limit display computation
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], _display_width(cell))

    # Print header
    header_line = "  ".join(h.ljust(col_widths[i]) for i, h in enumerate(headers))
    print(header_line)
    print("  ".join("-" * w for w in col_widths))

    # Print rows (limit to first 200 for readability)
    for row in rows[:200]:
        line = "  ".join(_pad(cell, col_widths[i]) for i, cell in enumerate(row))
        print(line)

    if len(rows) > 200:
        print(f"... ({len(rows) - 200} more rows)")


def _display_width(s: str) -> int:
    """Approximate display width accounting for wide (CJK) characters."""
    width = 0
    for ch in s:
        if ord(ch) > 0x2E7F:  # Rough heuristic for CJK
            width += 2
        else:
            width += 1
    return width


def _pad(s: str, target_width: int) -> str:
    """Pad string to target display width."""
    current = _display_width(s)
    return s + " " * max(0, target_width - current)


# ---------------------------------------------------------------------------
# catalog (getDataCatalog)
# ---------------------------------------------------------------------------

def cmd_catalog(args: argparse.Namespace) -> None:
    params = strip_none({
        "appId": args.app_id,
        "lang": args.lang,
        "searchWord": args.keyword,
        "surveyYears": args.survey_years,
        "statsField": args.stats_field,
        "statsCode": args.stats_code,
        "dataType": args.data_type,
        "catalogId": args.catalog_id,
        "resourceId": args.resource_id,
        "limit": args.limit or 100,
    })

    if args.format == "csv":
        print("Warning: getDataCatalog does not support CSV format, using JSON.", file=sys.stderr)

    all_items: list[dict] = []
    while True:
        data = api_get("getDataCatalog", params, "json")
        if not check_result(data):
            sys.exit(1)

        catalog = _find_data_block(data, "DATA_CATALOG_LIST_INF") or _find_data_block(data, "DATALIST_INF")
        if catalog is None:
            # Try top-level structure
            catalog = _find_data_block(data, "DATA_CATALOG_INF")
        if catalog is None:
            if not all_items:
                print("No catalog entries found.", file=sys.stderr)
            break

        items = _ensure_list(
            catalog.get("DATA_CATALOG_INF", catalog.get("TABLE_INF", []))
        )
        all_items.extend(items)

        if not args.all:
            break
        nk = get_next_key(data)
        if nk is None:
            break
        params["startPosition"] = nk

    if args.summary:
        print(f"Catalog: {len(all_items)} item(s)")
        print("-" * 80)
        for item in all_items:
            cat_id = item.get("CATALOG_ID", item.get("@id", "?"))
            title = item.get("TITLE", item.get("STAT_NAME", "?"))
            if isinstance(title, dict):
                title = title.get("$", title.get("#text", str(title)))
            desc = item.get("DESCRIPTION", "")
            if isinstance(desc, dict):
                desc = desc.get("$", desc.get("#text", str(desc)))
            print(f"  Catalog ID: {cat_id}")
            print(f"  Title: {title}")
            if desc:
                print(f"  Description: {desc}")
            print()
    else:
        if args.all:
            output_json(all_items)
        else:
            output_json(data)


# ---------------------------------------------------------------------------
# dataset-register (postDataset)
# ---------------------------------------------------------------------------

def cmd_dataset_register(args: argparse.Namespace) -> None:
    data = strip_none({
        "appId": args.app_id,
        "statsDataId": args.stats_data_id,
        "dataSetId": args.dataset_id,
        "dataSetName": args.dataset_name,
        "openSpecified": "1" if args.public else ("0" if args.private else None),
        "processMode": "D" if args.delete else "E",
    })

    # Add filtering params
    for i in range(1, 16):
        attr = f"cd_cat{i:02d}"
        val = getattr(args, attr, None)
        if val:
            data[f"cdCat{i:02d}"] = val
        lv_attr = f"lv_cat{i:02d}"
        lv_val = getattr(args, lv_attr, None)
        if lv_val:
            data[f"lvCat{i:02d}"] = lv_val

    for name, param_name in [
        ("cd_area", "cdArea"), ("cd_area_from", "cdAreaFrom"), ("cd_area_to", "cdAreaTo"),
        ("cd_tab", "cdTab"), ("cd_tab_from", "cdTabFrom"), ("cd_tab_to", "cdTabTo"),
        ("cd_time", "cdTime"), ("cd_time_from", "cdTimeFrom"), ("cd_time_to", "cdTimeTo"),
        ("lv_tab", "lvTab"), ("lv_time", "lvTime"), ("lv_area", "lvArea"),
    ]:
        val = getattr(args, name, None)
        if val:
            data[param_name] = val

    resp = api_post("postDataset", data, args.format)
    if isinstance(resp, str):
        print(resp)
    else:
        if not check_result(resp):
            sys.exit(1)
        if args.summary:
            result = _find_result(resp)
            if result:
                print(f"Status: {result.get('STATUS', '?')}")
                print(f"Message: {result.get('ERROR_MSG', 'OK')}")
        else:
            output_json(resp)


# ---------------------------------------------------------------------------
# dataset-ref (refDataset)
# ---------------------------------------------------------------------------

def cmd_dataset_ref(args: argparse.Namespace) -> None:
    params = strip_none({
        "appId": args.app_id,
        "lang": args.lang,
        "dataSetId": args.dataset_id,
        "collectArea": args.collect_area,
    })

    data = api_get("refDataset", params, args.format if args.format != "csv" else "json")
    if isinstance(data, str):
        print(data)
        return
    if not check_result(data):
        sys.exit(1)

    if args.summary:
        dataset_inf = _find_data_block(data, "DATASET_INF")
        if dataset_inf is None:
            print("No datasets found.", file=sys.stderr)
            return
        if isinstance(dataset_inf, dict):
            datasets = _ensure_list(dataset_inf.get("DATASET", dataset_inf))
        else:
            datasets = _ensure_list(dataset_inf)
        print(f"Datasets: {len(datasets)}")
        print("-" * 80)
        for ds in datasets:
            ds_id = ds.get("@id", ds.get("DATASET_ID", "?"))
            ds_name = ds.get("DATASET_NAME", "?")
            if isinstance(ds_name, dict):
                ds_name = ds_name.get("$", str(ds_name))
            print(f"  ID: {ds_id}")
            print(f"  Name: {ds_name}")
            print()
    else:
        output_json(data)


# ---------------------------------------------------------------------------
# batch (getStatsDatas)
# ---------------------------------------------------------------------------

def cmd_batch(args: argparse.Namespace) -> None:
    spec = args.spec
    # Try to read as file first
    if os.path.isfile(spec):
        with open(spec, "r", encoding="utf-8") as f:
            spec = f.read()

    # Validate JSON
    try:
        spec_parsed = json.loads(spec)
    except json.JSONDecodeError as e:
        print(f"Invalid JSON spec: {e}", file=sys.stderr)
        sys.exit(1)

    data = strip_none({
        "appId": args.app_id,
        "statsDatasSpec": json.dumps(spec_parsed, ensure_ascii=False),
        "metaGetFlg": "N" if args.no_meta else "Y",
        "replaceSpChar": str(args.replace_sp_char) if args.replace_sp_char is not None else None,
    })

    resp = api_post("getStatsDatas", data, args.format)
    if isinstance(resp, str):
        output_csv(resp)
        return
    if not check_result(resp):
        sys.exit(1)

    if args.summary:
        # Show summary of each dataset in the batch
        stat_datas = _find_data_block(resp, "STATISTICAL_DATA")
        if stat_datas is None:
            print("No data returned.", file=sys.stderr)
            return
        datas = _ensure_list(stat_datas)
        print(f"Batch results: {len(datas)} dataset(s)")
        for i, sd in enumerate(datas):
            data_inf = sd.get("DATA_INF", {}) if isinstance(sd, dict) else {}
            values = _ensure_list(data_inf.get("VALUE", []))
            print(f"  Dataset {i+1}: {len(values)} value(s)")
    else:
        output_json(resp)


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def make_common_parser() -> argparse.ArgumentParser:
    """Create a parent parser with arguments common to all subcommands."""
    parent = argparse.ArgumentParser(add_help=False)
    parent.add_argument(
        "--app-id",
        default=os.environ.get("ESTAT_APP_ID"),
        help="e-Stat application ID (or set ESTAT_APP_ID env var)",
    )
    parent.add_argument(
        "--format", choices=["json", "csv"], default="json",
        help="Output format (default: json)",
    )
    parent.add_argument(
        "--lang", choices=["J", "E"], default="J",
        help="Language: J=Japanese, E=English (default: J)",
    )
    parent.add_argument(
        "--summary", action="store_true",
        help="Print human-readable summary instead of raw JSON",
    )
    return parent


def add_filter_args(parser: argparse.ArgumentParser) -> None:
    """Add data filtering arguments (shared by data, dataset-register)."""
    for i in range(1, 16):
        parser.add_argument(f"--cd-cat{i:02d}", help=f"Category {i:02d} code filter")
        parser.add_argument(f"--cd-cat{i:02d}-from", help=f"Category {i:02d} range start")
        parser.add_argument(f"--cd-cat{i:02d}-to", help=f"Category {i:02d} range end")
        parser.add_argument(f"--lv-cat{i:02d}", help=f"Category {i:02d} level filter")
    parser.add_argument("--cd-area", help="Area code filter")
    parser.add_argument("--cd-area-from", help="Area code range start")
    parser.add_argument("--cd-area-to", help="Area code range end")
    parser.add_argument("--cd-tab", help="Table code filter")
    parser.add_argument("--cd-tab-from", help="Table code range start")
    parser.add_argument("--cd-tab-to", help="Table code range end")
    parser.add_argument("--cd-time", help="Time code filter")
    parser.add_argument("--cd-time-from", help="Time code range start")
    parser.add_argument("--cd-time-to", help="Time code range end")
    parser.add_argument("--lv-tab", help="Table level filter")
    parser.add_argument("--lv-time", help="Time level filter")
    parser.add_argument("--lv-area", help="Area level filter")


def build_parser() -> argparse.ArgumentParser:
    common = make_common_parser()

    parser = argparse.ArgumentParser(
        prog="estat",
        description="e-Stat API v3.0 CLI client for Japan's official statistics",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # --- search ---
    p_search = subparsers.add_parser(
        "search", parents=[common],
        help="Search for statistics tables (getStatsList)")
    p_search.add_argument("keyword", help="Search keyword (searchWord)")
    p_search.add_argument("--survey-years", help="Survey years filter (yyyy or yyyymm-yyyymm)")
    p_search.add_argument("--open-years", help="Open years filter")
    p_search.add_argument("--stats-field", help="Statistics field (2 or 4 digit)")
    p_search.add_argument("--stats-code", help="Statistics code (5 or 8 digit)")
    p_search.add_argument("--search-kind", choices=["1", "2"], help="1=statistics, 2=small areas")
    p_search.add_argument("--collect-area", choices=["1", "2", "3"], help="1=national, 2=pref, 3=muni")
    p_search.add_argument("--updated-date", help="Updated date filter")
    p_search.add_argument("--limit", type=int, default=100, help="Max results (default: 100)")
    p_search.add_argument("--all", action="store_true", help="Auto-paginate to get all results")
    p_search.set_defaults(func=cmd_search)

    # --- meta ---
    p_meta = subparsers.add_parser(
        "meta", parents=[common],
        help="Get table metadata (getMetaInfo)")
    p_meta.add_argument("stats_data_id", help="Statistics data ID")
    p_meta.set_defaults(func=cmd_meta)

    # --- data ---
    p_data = subparsers.add_parser(
        "data", parents=[common],
        help="Get statistical data (getStatsData)")
    p_data_id = p_data.add_mutually_exclusive_group(required=True)
    p_data_id.add_argument("stats_data_id", nargs="?", default=None, help="Statistics data ID")
    p_data_id.add_argument("--dataset-id", help="Registered dataset ID (alternative to statsDataId)")
    p_data.add_argument("--limit", type=int, default=100000, help="Max records (default: 100000)")
    p_data.add_argument("--all", action="store_true", help="Auto-paginate to get all results")
    add_filter_args(p_data)
    meta_group = p_data.add_mutually_exclusive_group()
    meta_group.add_argument("--meta", dest="no_meta", action="store_false", default=False,
                            help="Include metadata (default)")
    meta_group.add_argument("--no-meta", dest="no_meta", action="store_true",
                            help="Exclude metadata")
    p_data.add_argument("--cnt-only", action="store_true", help="Return count only")
    p_data.add_argument("--replace-sp-char", type=int, choices=[0, 1, 2, 3],
                        help="Special char replacement (0=none, 1=zero, 2=null, 3=NA)")
    p_data.set_defaults(func=cmd_data)

    # --- catalog ---
    p_catalog = subparsers.add_parser(
        "catalog", parents=[common],
        help="Get data catalog (getDataCatalog)")
    p_catalog.add_argument("--keyword", help="Search keyword")
    p_catalog.add_argument("--survey-years", help="Survey years filter")
    p_catalog.add_argument("--stats-field", help="Statistics field filter")
    p_catalog.add_argument("--stats-code", help="Statistics code filter")
    p_catalog.add_argument("--data-type", help="Data type filter (XLS,CSV,PDF,XML,DB)")
    p_catalog.add_argument("--catalog-id", help="Specific catalog ID")
    p_catalog.add_argument("--resource-id", help="Specific resource ID")
    p_catalog.add_argument("--limit", type=int, default=100, help="Max results (default: 100)")
    p_catalog.add_argument("--all", action="store_true", help="Auto-paginate to get all results")
    p_catalog.set_defaults(func=cmd_catalog)

    # --- dataset-register ---
    p_dsreg = subparsers.add_parser(
        "dataset-register", parents=[common],
        help="Register a dataset (postDataset)")
    p_dsreg.add_argument("stats_data_id", help="Statistics data ID")
    p_dsreg.add_argument("--dataset-id", help="Dataset ID (max 30 chars)")
    p_dsreg.add_argument("--dataset-name", help="Dataset name")
    add_filter_args(p_dsreg)
    vis_group = p_dsreg.add_mutually_exclusive_group()
    vis_group.add_argument("--public", action="store_true", help="Make dataset public")
    vis_group.add_argument("--private", action="store_true", help="Make dataset private (default)")
    p_dsreg.add_argument("--delete", action="store_true", help="Delete dataset (processMode=D)")
    p_dsreg.set_defaults(func=cmd_dataset_register)

    # --- dataset-ref ---
    p_dsref = subparsers.add_parser(
        "dataset-ref", parents=[common],
        help="Reference datasets (refDataset)")
    p_dsref.add_argument("--dataset-id", help="Dataset ID (omit to list all)")
    p_dsref.add_argument("--collect-area", choices=["1", "2", "3"],
                         help="1=national, 2=pref, 3=muni")
    p_dsref.set_defaults(func=cmd_dataset_ref)

    # --- batch ---
    p_batch = subparsers.add_parser(
        "batch", parents=[common],
        help="Batch data retrieval (getStatsDatas)")
    p_batch.add_argument("--spec", required=True,
                         help="JSON spec string or path to JSON file for statsDatasSpec")
    p_batch.add_argument("--no-meta", action="store_true", help="Exclude metadata")
    p_batch.add_argument("--replace-sp-char", type=int, choices=[0, 1, 2, 3],
                         help="Special char replacement")
    p_batch.set_defaults(func=cmd_batch)

    return parser


def _preprocess_argv(argv: list[str]) -> list[str]:
    """Move common options that appear before the subcommand to after it.

    This allows usage like:
        estat --app-id XXX search keyword
    which argparse normally rejects because --app-id is defined on the
    subparser, not the main parser.
    """
    subcommands = {"search", "meta", "data", "catalog",
                   "dataset-register", "dataset-ref", "batch"}

    # Find the subcommand position
    subcmd_idx = None
    for i, arg in enumerate(argv):
        if arg in subcommands:
            subcmd_idx = i
            break

    if subcmd_idx is None or subcmd_idx == 0:
        return argv  # No reordering needed

    # Split into before-subcommand and after-subcommand
    before = argv[:subcmd_idx]
    after = argv[subcmd_idx:]

    # Move everything from before to right after the subcommand name
    # e.g. ["--app-id", "XXX", "search", "keyword"] -> ["search", "--app-id", "XXX", "keyword"]
    return [after[0]] + before + after[1:]


def main() -> None:
    parser = build_parser()
    args = parser.parse_args(_preprocess_argv(sys.argv[1:]))

    if not args.app_id:
        parser.error("--app-id is required (or set ESTAT_APP_ID environment variable)")

    args.func(args)


if __name__ == "__main__":
    main()
