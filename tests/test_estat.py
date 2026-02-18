#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest>=8.0.0", "requests>=2.31.0"]
# ///
"""Tests for estat.py — e-Stat API v3.0 CLI client."""

from __future__ import annotations

import argparse
import json
import sys
from io import StringIO
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

# Import the module under test
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent / "scripts"))
import estat


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture()
def base_args():
    """Minimal argparse.Namespace with common fields."""
    return argparse.Namespace(
        app_id="TEST_ID",
        lang="J",
        format="json",
        summary=False,
    )


# =============================================================================
# Pure helpers
# =============================================================================

class TestBuildUrl:
    def test_json_format(self):
        url = estat.build_url("getStatsList", "json")
        assert url == f"{estat.BASE_URL}/json/getStatsList"

    def test_csv_format_with_simple_prefix(self):
        url = estat.build_url("getStatsList", "csv")
        assert url == f"{estat.BASE_URL}/getSimpleStatsList"

    def test_csv_format_without_simple_prefix(self):
        url = estat.build_url("getDataCatalog", "csv")
        assert url == f"{estat.BASE_URL}/getDataCatalog"

    def test_csv_all_mapped_endpoints(self):
        for ep, simple in [
            ("getStatsList", "getSimpleStatsList"),
            ("getMetaInfo", "getSimpleMetaInfo"),
            ("getStatsData", "getSimpleStatsData"),
            ("getStatsDatas", "getSimpleStatsDatas"),
        ]:
            assert estat.build_url(ep, "csv") == f"{estat.BASE_URL}/{simple}"


class TestStripNone:
    def test_removes_none_values(self):
        assert estat.strip_none({"a": 1, "b": None, "c": "x"}) == {"a": 1, "c": "x"}

    def test_empty_dict(self):
        assert estat.strip_none({}) == {}

    def test_all_none(self):
        assert estat.strip_none({"a": None, "b": None}) == {}

    def test_keeps_falsy_non_none(self):
        result = estat.strip_none({"a": 0, "b": "", "c": False, "d": None})
        assert result == {"a": 0, "b": "", "c": False}


class TestEnsureList:
    def test_none_returns_empty(self):
        assert estat._ensure_list(None) == []

    def test_list_passthrough(self):
        lst = [1, 2, 3]
        assert estat._ensure_list(lst) is lst

    def test_dict_wrapped(self):
        d = {"key": "val"}
        assert estat._ensure_list(d) == [d]

    def test_string_wrapped(self):
        assert estat._ensure_list("hello") == ["hello"]


class TestDisplayWidth:
    def test_ascii(self):
        assert estat._display_width("hello") == 5

    def test_cjk(self):
        assert estat._display_width("日本") == 4  # 2 chars x 2 width

    def test_mixed(self):
        assert estat._display_width("ab日") == 4  # 2 ascii + 1 CJK(2)

    def test_empty(self):
        assert estat._display_width("") == 0


class TestPad:
    def test_ascii_padding(self):
        result = estat._pad("hi", 6)
        assert result == "hi    "

    def test_cjk_padding(self):
        result = estat._pad("日", 4)
        # "日" width=2, need 2 more spaces
        assert result == "日  "

    def test_no_padding_needed(self):
        result = estat._pad("hello", 5)
        assert result == "hello"

    def test_over_width(self):
        result = estat._pad("toolong", 3)
        assert result == "toolong"  # No truncation, just no padding


# =============================================================================
# Response parsing helpers
# =============================================================================

class TestFindResult:
    def test_top_level(self):
        data = {"RESULT": {"STATUS": 0}}
        assert estat._find_result(data) == {"STATUS": 0}

    def test_nested(self):
        data = {"GET_STATS_LIST": {"RESULT": {"STATUS": 0}, "DATALIST_INF": {}}}
        assert estat._find_result(data) == {"STATUS": 0}

    def test_not_found(self):
        assert estat._find_result({"data": "something"}) is None


class TestFindDataBlock:
    def test_top_level(self):
        data = {"CLASS_INF": {"CLASS_OBJ": []}}
        assert estat._find_data_block(data, "CLASS_INF") == {"CLASS_OBJ": []}

    def test_nested(self):
        data = {"WRAPPER": {"INNER": {"TARGET": [1, 2]}}}
        assert estat._find_data_block(data, "TARGET") == [1, 2]

    def test_returns_list(self):
        data = {"DATASET_INF": [{"id": 1}, {"id": 2}]}
        result = estat._find_data_block(data, "DATASET_INF")
        assert isinstance(result, list)
        assert len(result) == 2

    def test_not_found(self):
        assert estat._find_data_block({"a": {"b": 1}}, "MISSING") is None

    def test_returns_string(self):
        data = {"NEXT_KEY": "12345"}
        assert estat._find_data_block(data, "NEXT_KEY") == "12345"


class TestGetNextKey:
    def test_direct_string(self):
        data = {"NEXT_KEY": "100"}
        assert estat.get_next_key(data) == "100"

    def test_dict_with_dollar(self):
        data = {"NEXT_KEY": {"$": "200"}}
        assert estat.get_next_key(data) == "200"

    def test_dict_with_text(self):
        data = {"NEXT_KEY": {"#text": "300"}}
        assert estat.get_next_key(data) == "300"

    def test_deeply_nested(self):
        data = {"TOP": {"MID": {"NEXT_KEY": "500"}}}
        assert estat.get_next_key(data) == "500"

    def test_not_found(self):
        data = {"DATA": {"VALUES": [1, 2]}}
        assert estat.get_next_key(data) is None


class TestCheckResult:
    def test_ok_status(self):
        data = {"RESULT": {"STATUS": 0}}
        assert estat.check_result(data) is True

    def test_error_status(self, capsys):
        data = {"RESULT": {"STATUS": 100, "ERROR_MSG": "Bad request"}}
        assert estat.check_result(data) is False
        assert "Bad request" in capsys.readouterr().err

    def test_warning_status(self, capsys):
        data = {"RESULT": {"STATUS": 1, "ERROR_MSG": "該当データなし"}}
        assert estat.check_result(data) is True
        assert "該当データなし" in capsys.readouterr().err

    def test_no_result_block(self):
        assert estat.check_result({"DATA": []}) is True


# =============================================================================
# _preprocess_argv
# =============================================================================

class TestPreprocessArgv:
    def test_no_reorder_needed(self):
        argv = ["search", "人口", "--limit", "5"]
        assert estat._preprocess_argv(argv) == argv

    def test_reorder_common_flags(self):
        argv = ["--app-id", "XXX", "search", "人口"]
        result = estat._preprocess_argv(argv)
        assert result == ["search", "--app-id", "XXX", "人口"]

    def test_no_subcommand(self):
        argv = ["--help"]
        assert estat._preprocess_argv(argv) == argv

    def test_multiple_flags_before_subcommand(self):
        argv = ["--app-id", "XXX", "--summary", "meta", "12345"]
        result = estat._preprocess_argv(argv)
        assert result == ["meta", "--app-id", "XXX", "--summary", "12345"]


# =============================================================================
# api_get / api_post
# =============================================================================

class TestApiGet:
    @patch("estat.requests.get")
    def test_json_response(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"key": "value"}
        mock_get.return_value = mock_resp

        result = estat.api_get("getStatsList", {"appId": "X"}, "json")

        assert result == {"key": "value"}
        mock_get.assert_called_once()
        url = mock_get.call_args[0][0]
        assert "/json/getStatsList" in url

    @patch("estat.requests.get")
    def test_csv_response(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.text = "col1,col2\na,b"
        mock_get.return_value = mock_resp

        result = estat.api_get("getStatsList", {"appId": "X"}, "csv")

        assert result == "col1,col2\na,b"
        url = mock_get.call_args[0][0]
        assert "/getSimpleStatsList" in url


class TestApiPost:
    @patch("estat.requests.post")
    def test_json_endpoint(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"result": "ok"}
        mock_resp.text = '{"result": "ok"}'
        mock_post.return_value = mock_resp

        result = estat.api_post("getStatsDatas", {"appId": "X"}, "json")

        assert result == {"result": "ok"}
        url = mock_post.call_args[0][0]
        assert "/json/getStatsDatas" in url

    @patch("estat.requests.post")
    def test_xml_only_endpoint(self, mock_post):
        xml_body = '<?xml version="1.0"?><POST_DATASET><RESULT><STATUS>0</STATUS></RESULT></POST_DATASET>'
        mock_resp = MagicMock()
        mock_resp.text = xml_body
        mock_post.return_value = mock_resp

        result = estat.api_post("postDataset", {"appId": "X"}, "json")

        assert result == xml_body
        url = mock_post.call_args[0][0]
        assert "/json/" not in url
        assert url.endswith("/postDataset")

    @patch("estat.requests.post")
    def test_csv_batch(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.text = "csv,data"
        mock_post.return_value = mock_resp

        result = estat.api_post("getStatsDatas", {"appId": "X"}, "csv")

        assert result == "csv,data"
        url = mock_post.call_args[0][0]
        assert "/getSimpleStatsDatas" in url


# =============================================================================
# Command functions
# =============================================================================

SAMPLE_SEARCH_RESPONSE = {
    "GET_STATS_LIST": {
        "RESULT": {"STATUS": 0, "ERROR_MSG": "正常に終了しました。"},
        "DATALIST_INF": {
            "NUMBER": 1,
            "TABLE_INF": {
                "@id": "0003443838",
                "STAT_NAME": {"$": "人口推計"},
                "TITLE": {"$": "概算値 年齢（５歳階級）"},
                "SURVEY_DATE": "0",
                "OPEN_DATE": "2026-01-20",
                "STATISTICS_NAME": "人口推計",
            },
        },
    }
}

SAMPLE_META_RESPONSE = {
    "GET_META_INFO": {
        "RESULT": {"STATUS": 0},
        "METADATA_INF": {
            "CLASS_INF": {
                "CLASS_OBJ": [
                    {
                        "@id": "cat01",
                        "@name": "人口",
                        "CLASS": {"@code": "001", "@name": "総人口"},
                    }
                ]
            }
        },
    }
}

SAMPLE_DATA_RESPONSE = {
    "GET_STATS_DATA": {
        "RESULT": {"STATUS": 0},
        "STATISTICAL_DATA": {
            "CLASS_INF": {
                "CLASS_OBJ": [
                    {
                        "@id": "tab",
                        "@name": "表章項目",
                        "CLASS": {"@code": "001", "@name": "人口"},
                    },
                    {
                        "@id": "time",
                        "@name": "時間軸",
                        "CLASS": {"@code": "2026000101", "@name": "2026年1月"},
                    },
                ]
            },
            "DATA_INF": {
                "VALUE": {
                    "@tab": "001",
                    "@time": "2026000101",
                    "@unit": "万人",
                    "$": "12295",
                }
            },
        },
    }
}


class TestCmdSearch:
    @patch("estat.api_get")
    def test_summary_output(self, mock_api, base_args, capsys):
        mock_api.return_value = SAMPLE_SEARCH_RESPONSE
        args = base_args
        args.keyword = "人口"
        args.survey_years = None
        args.open_years = None
        args.stats_field = None
        args.stats_code = None
        args.search_kind = None
        args.collect_area = None
        args.updated_date = None
        args.limit = 10
        args.all = False
        args.summary = True

        estat.cmd_search(args)

        out = capsys.readouterr().out
        assert "Found 1 table(s)" in out
        assert "0003443838" in out
        assert "人口推計" in out

    @patch("estat.api_get")
    def test_json_output(self, mock_api, base_args, capsys):
        mock_api.return_value = SAMPLE_SEARCH_RESPONSE
        args = base_args
        args.keyword = "人口"
        args.survey_years = None
        args.open_years = None
        args.stats_field = None
        args.stats_code = None
        args.search_kind = None
        args.collect_area = None
        args.updated_date = None
        args.limit = 10
        args.all = False

        estat.cmd_search(args)

        out = capsys.readouterr().out
        parsed = json.loads(out)
        assert "GET_STATS_LIST" in parsed


class TestCmdMeta:
    @patch("estat.api_get")
    def test_summary_output(self, mock_api, base_args, capsys):
        mock_api.return_value = SAMPLE_META_RESPONSE
        args = base_args
        args.stats_data_id = "0003443838"
        args.summary = True

        estat.cmd_meta(args)

        out = capsys.readouterr().out
        assert "Metadata dimensions (1)" in out
        assert "cat01" in out
        assert "総人口" in out


class TestCmdData:
    @patch("estat.api_get")
    def test_summary_output(self, mock_api, base_args, capsys):
        mock_api.return_value = SAMPLE_DATA_RESPONSE
        args = base_args
        args.stats_data_id = "0003443838"
        args.dataset_id = None
        args.limit = 100000
        args.all = False
        args.no_meta = False
        args.cnt_only = False
        args.replace_sp_char = None
        args.summary = True
        # Filter args (all None)
        for i in range(1, 16):
            setattr(args, f"cd_cat{i:02d}", None)
            setattr(args, f"cd_cat{i:02d}_from", None)
            setattr(args, f"cd_cat{i:02d}_to", None)
            setattr(args, f"lv_cat{i:02d}", None)
        for attr in ("cd_area", "cd_area_from", "cd_area_to",
                      "cd_tab", "cd_tab_from", "cd_tab_to",
                      "cd_time", "cd_time_from", "cd_time_to",
                      "lv_tab", "lv_time", "lv_area"):
            setattr(args, attr, None)

        estat.cmd_data(args)

        out = capsys.readouterr().out
        assert "Data: 1 value(s)" in out
        assert "12295" in out

    @patch("estat.api_get")
    def test_dataset_id_param(self, mock_api, base_args):
        mock_api.return_value = SAMPLE_DATA_RESPONSE
        args = base_args
        args.stats_data_id = None
        args.dataset_id = "my_dataset"
        args.limit = 100000
        args.all = False
        args.no_meta = False
        args.cnt_only = False
        args.replace_sp_char = None
        args.summary = True
        for i in range(1, 16):
            setattr(args, f"cd_cat{i:02d}", None)
            setattr(args, f"cd_cat{i:02d}_from", None)
            setattr(args, f"cd_cat{i:02d}_to", None)
            setattr(args, f"lv_cat{i:02d}", None)
        for attr in ("cd_area", "cd_area_from", "cd_area_to",
                      "cd_tab", "cd_tab_from", "cd_tab_to",
                      "cd_time", "cd_time_from", "cd_time_to",
                      "lv_tab", "lv_time", "lv_area"):
            setattr(args, attr, None)

        estat.cmd_data(args)

        call_params = mock_api.call_args[0][1]
        assert call_params.get("dataSetId") == "my_dataset"
        assert "statsDataId" not in call_params

    @patch("estat.api_get")
    def test_range_filters_sent(self, mock_api, base_args):
        mock_api.return_value = SAMPLE_DATA_RESPONSE
        args = base_args
        args.stats_data_id = "0003443838"
        args.dataset_id = None
        args.limit = 100000
        args.all = False
        args.no_meta = False
        args.cnt_only = False
        args.replace_sp_char = None
        args.summary = True
        for i in range(1, 16):
            setattr(args, f"cd_cat{i:02d}", None)
            setattr(args, f"cd_cat{i:02d}_from", None)
            setattr(args, f"cd_cat{i:02d}_to", None)
            setattr(args, f"lv_cat{i:02d}", None)
        for attr in ("cd_area", "cd_area_from", "cd_area_to",
                      "cd_tab", "cd_tab_from", "cd_tab_to",
                      "cd_time", "cd_time_from", "cd_time_to",
                      "lv_tab", "lv_time", "lv_area"):
            setattr(args, attr, None)
        # Set range filters
        args.cd_time_from = "2025000101"
        args.cd_time_to = "2026000101"
        args.cd_area_from = "01000"
        args.cd_area_to = "13000"

        estat.cmd_data(args)

        call_params = mock_api.call_args[0][1]
        assert call_params["cdTimeFrom"] == "2025000101"
        assert call_params["cdTimeTo"] == "2026000101"
        assert call_params["cdAreaFrom"] == "01000"
        assert call_params["cdAreaTo"] == "13000"


class TestCmdDatasetRef:
    @patch("estat.api_get")
    def test_summary_with_list_response(self, mock_api, base_args, capsys):
        """Regression: DATASET_INF can be a list, not just a dict."""
        mock_api.return_value = {
            "REF_DATASET": {
                "RESULT": {"STATUS": 0},
                "DATASET_INF": [
                    {"@id": "ds1", "DATASET_NAME": "Dataset One"},
                    {"@id": "ds2", "DATASET_NAME": "Dataset Two"},
                ],
            }
        }
        args = base_args
        args.dataset_id = None
        args.collect_area = None
        args.summary = True

        estat.cmd_dataset_ref(args)

        out = capsys.readouterr().out
        assert "Datasets: 2" in out
        assert "ds1" in out
        assert "ds2" in out

    @patch("estat.api_get")
    def test_summary_with_dict_response(self, mock_api, base_args, capsys):
        mock_api.return_value = {
            "REF_DATASET": {
                "RESULT": {"STATUS": 0},
                "DATASET_INF": {
                    "DATASET": {
                        "@id": "ds1",
                        "DATASET_NAME": "Only One",
                    }
                },
            }
        }
        args = base_args
        args.dataset_id = "ds1"
        args.collect_area = None
        args.summary = True

        estat.cmd_dataset_ref(args)

        out = capsys.readouterr().out
        assert "ds1" in out


class TestCmdCatalog:
    @patch("estat.api_get")
    def test_csv_warning(self, mock_api, base_args, capsys):
        mock_api.return_value = {
            "GET_DATA_CATALOG": {
                "RESULT": {"STATUS": 0},
            }
        }
        args = base_args
        args.format = "csv"
        args.keyword = None
        args.survey_years = None
        args.stats_field = None
        args.stats_code = None
        args.data_type = None
        args.catalog_id = None
        args.resource_id = None
        args.limit = 100
        args.all = False
        args.summary = False

        estat.cmd_catalog(args)

        err = capsys.readouterr().err
        assert "does not support CSV" in err


# =============================================================================
# Parser / CLI integration
# =============================================================================

class TestParser:
    def test_data_positional_arg(self):
        parser = estat.build_parser()
        args = parser.parse_args(["data", "12345", "--app-id", "X"])
        assert args.stats_data_id == "12345"
        assert args.dataset_id is None

    def test_data_dataset_id_flag(self):
        parser = estat.build_parser()
        args = parser.parse_args(["data", "--dataset-id", "my_ds", "--app-id", "X"])
        assert args.dataset_id == "my_ds"
        assert args.stats_data_id is None

    def test_data_requires_one_id(self):
        parser = estat.build_parser()
        with pytest.raises(SystemExit):
            parser.parse_args(["data", "--app-id", "X"])

    def test_range_filter_args_present(self):
        parser = estat.build_parser()
        args = parser.parse_args([
            "data", "12345", "--app-id", "X",
            "--cd-time-from", "2025", "--cd-time-to", "2026",
            "--cd-area-from", "01000", "--cd-area-to", "13000",
            "--cd-tab-from", "001", "--cd-tab-to", "003",
        ])
        assert args.cd_time_from == "2025"
        assert args.cd_time_to == "2026"
        assert args.cd_area_from == "01000"
        assert args.cd_area_to == "13000"
        assert args.cd_tab_from == "001"
        assert args.cd_tab_to == "003"

    def test_search_subcommand(self):
        parser = estat.build_parser()
        args = parser.parse_args(["search", "人口", "--app-id", "X", "--limit", "5"])
        assert args.keyword == "人口"
        assert args.limit == 5
