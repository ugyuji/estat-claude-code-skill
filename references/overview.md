# e-Stat API 3.0 Overview

Common information for all e-Stat API 3.0 endpoints.

## Base URL

```
https://api.e-stat.go.jp/rest/3.0/app/
```

## Authentication

All requests require an `appId` parameter. Obtain an application ID by registering at the e-Stat API portal.

| Parameter | Required | Description |
|-----------|----------|-------------|
| `appId`   | Yes      | Application ID issued upon registration |

## Response Formats

Four formats are available. The URL path determines the format.

| Format | URL Pattern | Notes |
|--------|-------------|-------|
| XML    | `https://api.e-stat.go.jp/rest/3.0/app/{endpoint}` | Default format |
| JSON   | `https://api.e-stat.go.jp/rest/3.0/app/json/{endpoint}` | Attributes prefixed with `@`, text content in `$` key |
| JSONP  | `https://api.e-stat.go.jp/rest/3.0/app/jsonp/{endpoint}` | Requires `callback` parameter |
| CSV    | `https://api.e-stat.go.jp/rest/3.0/app/getSimple{Endpoint}` | Available for getStatsList, getMetaInfo, getStatsData, getStatsDatas |

### JSON Format Notes

- Full-width characters are converted to Unicode escape sequences (`\u####`).
- Special characters `< > & = '` are escaped as `\u003c`, `\u003e`, `\u0026`, `\u003d`, `\u0027`.
- Double quotes and backslashes are escaped with a backslash.
- Repeated same-name XML tags become JSON arrays.
- XML attributes become keys prefixed with `@`; text content becomes the `$` key.

### CSV Format Notes

- Fields are comma-separated and enclosed in double quotes.
- Internal double quotes are doubled for escaping.
- Format is tag name followed by value per row.
- Use `sectionHeaderFlg=2` to skip header sections and output data rows only.

## Common Parameters

| Parameter | Required | Description | Values |
|-----------|----------|-------------|--------|
| `appId`   | Yes      | Application ID | String |
| `lang`    | No       | Language | `J` (Japanese, default), `E` (English) |
| `callback`| JSONP only | JSONP callback function name | String |

## Pagination

Endpoints that return lists support pagination via `startPosition` and `limit`.

| Parameter | Description | Default |
|-----------|-------------|---------|
| `startPosition` | Row number to start from (1-based) | 1 |
| `limit` | Maximum number of records to return | 100,000 |

When results exceed the limit, the response includes a `NEXT_KEY` value in the `RESULT_INF` block. Pass this value as `startPosition` in the next request to continue retrieval without gaps or duplication.

```
RESULT_INF
  TOTAL_NUMBER   -- total matching records
  FROM_NUMBER    -- first record in this response
  TO_NUMBER      -- last record in this response
  NEXT_KEY       -- pass as startPosition for next page (only present when more data exists)
```

## Error Codes

All responses include a `RESULT` block with `STATUS` and `ERROR_MSG`.

| STATUS | Meaning |
|--------|---------|
| `0`    | Success |
| `1`    | No matching data found |
| `2`    | No data for request N (bulk retrieval only) |
| `100`  | Authentication failed (invalid or missing appId) |
| `101`  | Required parameter `{0}` is missing |
| `102`  | Invalid parameter value for `{0}` |
| `103`  | Parameter `{0}` exceeds `{1}` bytes |
| `104`  | Parameter `{0}` contains invalid characters |
| `105`  | Too many values specified for `{0}` (max 100) |
| `200`  | Database access error |
| `201`  | Database access error |
| `202`  | Database access error |
| `203`  | Database access error |
| `299`  | Unexpected error |
| `300`  | Specified data does not exist |
| `301`  | Insufficient permissions for the requested data |
| `302`  | Filtering conditions result in zero records |
| `303`  | Automatic dataset ID generation failed |
| `400`  | Bulk retrieval exceeds 100,000 cell limit |
| `401`  | Request N in bulk retrieval returned an error |

## Rate Limits and Constraints

| Constraint | Limit |
|------------|-------|
| Default record limit per request | 100,000 rows |
| Maximum code specifications per parameter | 100 values |
| Bulk retrieval total cell limit | 100,000 cells across all requests |
| Dataset ID length | 30 characters max |
| Dataset ID characters | Alphanumeric, `-`, `_`, `.`, `@` |
| Dataset name length | 256 full-width characters max |
| Parameter encoding | UTF-8, URL-encoded |

## Common Response Structure

All responses follow this pattern:

```xml
<ROOT_ELEMENT>
  <RESULT>
    <STATUS>0</STATUS>
    <ERROR_MSG>Success</ERROR_MSG>
    <DATE>2024-01-01T00:00:00.000+09:00</DATE>
  </RESULT>
  <PARAMETER>
    <!-- echoes request parameters -->
  </PARAMETER>
  <!-- endpoint-specific data -->
</ROOT_ELEMENT>
```

## TABLE_INF Structure

The `TABLE_INF` element appears in multiple endpoints and has a consistent structure:

| Field | Attribute | Description |
|-------|-----------|-------------|
| `TABLE_INF` | `id` | Statistics table ID (statsDataId) |
| `STAT_NAME` | `@code` | Survey name and code |
| `GOV_ORG` | `@code` | Government organization and code |
| `STATISTICS_NAME` | -- | Full statistics name |
| `TITLE` | -- | Table title |
| `CYCLE` | -- | Publication cycle |
| `SURVEY_DATE` | -- | Survey reference date |
| `OPEN_DATE` | -- | Publication date |
| `SMALL_AREA` | -- | Small area flag |
| `COLLECT_AREA` | -- | Collection area level |
| `MAIN_CATEGORY` | `@code` | Main category and code |
| `SUB_CATEGORY` | `@code` | Sub-category and code |
| `OVERALL_TOTAL_NUMBER` | -- | Total number of data cells |
| `UPDATED_DATE` | -- | Last update date |
| `STATISTICS_NAME_SPEC` | -- | Tabulation details (optional) |
| `TITLE_SPEC` | -- | Table category/name/explanation (optional) |

## Filtering with Level and Code Parameters

Many endpoints support hierarchical filtering using level (`lv`) and code (`cd`) parameters for dimensions: `Tab`, `Time`, `Area`, `Cat01`-`Cat15`.

| Pattern | Description | Example |
|---------|-------------|---------|
| `lv{Dim}` | Select hierarchy levels (hyphen-separated) | `lvArea=1-2` |
| `cd{Dim}` | Select specific codes (comma-separated) | `cdArea=01000,02000` |
| `cd{Dim}From` | Range start code | `cdAreaFrom=01000` |
| `cd{Dim}To` | Range end code | `cdAreaTo=05000` |

### Special Code Values

| Keyword | Meaning |
|---------|---------|
| `min`   | Minimum code value in the category |
| `max`   | Maximum code value in the category |

Note: `min`/`max` cannot be combined with comma-separated multiple codes.

## Available Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `getStatsList` | GET | Search and list statistics tables |
| `getMetaInfo` | GET | Get metadata for a statistics table |
| `getStatsData` | GET | Retrieve statistical data |
| `postDataset` | POST | Register/delete a dataset |
| `refDataset` | GET | Reference registered datasets |
| `getDataCatalog` | GET | Browse data catalog |
| `getStatsDatas` | POST | Batch retrieval of multiple statistics |
