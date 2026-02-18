# getStatsDatas (統計データ一括取得)

Retrieve statistical data from multiple statistics tables in a single request. Each sub-request can target a different table with its own filtering conditions.

## URL

| Format | URL |
|--------|-----|
| XML    | `https://api.e-stat.go.jp/rest/3.0/app/getStatsDatas` |
| JSON   | `https://api.e-stat.go.jp/rest/3.0/app/json/getStatsDatas` |
| JSONP  | `https://api.e-stat.go.jp/rest/3.0/app/jsonp/getStatsDatas` |
| CSV    | `https://api.e-stat.go.jp/rest/3.0/app/getSimpleStatsDatas` |

**Method:** POST
**Content-Type:** `application/x-www-form-urlencoded`

## Parameters

### Common Parameters

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `appId` | Yes | Application ID | String |
| `lang` | No | Language (applies to all sub-requests) | `J` (Japanese, default), `E` (English) |
| `metaGetFlg` | No | Include metadata in response | `Y` (include, default), `N` (exclude) |
| `explanationGetFlg` | No | Include explanations | `Y` (include, default), `N` (exclude) |
| `annotationGetFlg` | No | Include annotations | `Y` (include, default), `N` (exclude) |
| `replaceSpChar` | No | Special character handling | `0` = keep (default), `1` = zero, `2` = null, `3` = NA |
| `sectionHeaderFlg` | No | CSV section headers | `1` = include (default), `2` = skip |
| `callback` | JSONP only | JSONP callback function name | String |

### Request Specification

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `statsDatasSpec` | Yes | JSON array of request objects | JSON array string |

### statsDatasSpec Format

A JSON array where each element is an object specifying one sub-request. Each object supports the following fields:

| Field | Required | Description | Valid Values |
|-------|----------|-------------|--------------|
| `statsDataId` | Yes (unless dataSetId) | Statistics table ID | String |
| `dataSetId` | Yes (unless statsDataId) | Registered dataset ID | String |
| `lvTab` | No | Tab hierarchy levels | Hyphen-separated |
| `cdTab` | No | Specific tab codes | Comma-separated |
| `cdTabFrom` | No | Tab code range start | Code or `min` |
| `cdTabTo` | No | Tab code range end | Code or `max` |
| `lvTime` | No | Time hierarchy levels | Hyphen-separated |
| `cdTime` | No | Specific time codes | Comma-separated |
| `cdTimeFrom` | No | Time code range start | Code or `min` |
| `cdTimeTo` | No | Time code range end | Code or `max` |
| `lvArea` | No | Area hierarchy levels | Hyphen-separated |
| `cdArea` | No | Specific area codes | Comma-separated |
| `cdAreaFrom` | No | Area code range start | Code or `min` |
| `cdAreaTo` | No | Area code range end | Code or `max` |
| `lvCat01`-`lvCat15` | No | Category hierarchy levels | Hyphen-separated |
| `cdCat01`-`cdCat15` | No | Specific category codes | Comma-separated |
| `cdCat01From`-`cdCat15From` | No | Category code range start | Code or `min` |
| `cdCat01To`-`cdCat15To` | No | Category code range end | Code or `max` |
| `startPosition` | No | Starting row for this sub-request | Integer |
| `limit` | No | Max records for this sub-request | Integer |

### Example statsDatasSpec Value

```json
[
  {
    "statsDataId": "0003448237",
    "lvArea": "2",
    "cdArea": "01000,13000",
    "cdTimeFrom": "2015000000",
    "cdTimeTo": "2020000000"
  },
  {
    "statsDataId": "0003448238",
    "cdCat01": "01",
    "limit": "5000"
  }
]
```

## Response Structure

The response groups data by `requestNo` (1-based index matching the order of objects in `statsDatasSpec`).

```
GET_STATS_DATAS
  RESULT
    STATUS                    -- 0=success, 2=partial (some sub-requests had no data)
    ERROR_MSG
    DATE
  PARAMETER_LIST
    PARAMETER (repeated)      -- one per sub-request
      @requestNo              -- 1-based index
      (echoed sub-request parameters)
  STATISTICAL_DATA_LIST
    TABLE_INF_LIST
      TABLE_INF (repeated)    -- one per sub-request
        @id                   -- statistics table ID
        @requestNo            -- correlates to PARAMETER
        STAT_NAME (@code)
        GOV_ORG (@code)
        STATISTICS_NAME
        TITLE
        ... (standard TABLE_INF fields)
    CLASS_INF_LIST
      CLASS_INF (repeated)    -- one per sub-request (when metaGetFlg=Y)
        @requestNo
        CLASS_OBJ (repeated)
          @id
          @name
          CLASS (repeated)
            @code
            @name
            @level
            @unit
            @parentCode
    DATA_INF_LIST
      DATA_INF (repeated)     -- one per sub-request
        @requestNo
        NOTE (repeated)
        ANNOTATION (repeated)
        VALUE (repeated)
          @tab
          @cat01 - @cat15
          @area
          @time
          @unit
          @annotation
          (numeric value)
```

### Correlating Results

Each sub-list (TABLE_INF_LIST, CLASS_INF_LIST, DATA_INF_LIST) contains elements tagged with `@requestNo`. Match elements across lists using this attribute:

- `requestNo=1` corresponds to the first object in `statsDatasSpec`
- `requestNo=2` corresponds to the second object, etc.

### Partial Success

If some sub-requests succeed and others fail:

- The overall `STATUS` in `RESULT` may be `2` (partial success) or `401` (sub-request error).
- Each sub-request's `DATA_INF` will either contain data or be empty depending on success.
- Check `ERROR_MSG` for details on which sub-requests failed.

## Limits

| Constraint | Limit |
|------------|-------|
| Total cells across all sub-requests | 100,000 |
| Code specifications per parameter | 100 values |

If the aggregate cell count exceeds 100,000, STATUS `400` is returned.

## Example

```bash
# Batch retrieve from two different tables
curl -X POST "https://api.e-stat.go.jp/rest/3.0/app/json/getStatsDatas" \
  -d "appId=YOUR_APP_ID" \
  -d 'statsDatasSpec=[{"statsDataId":"0003448237","lvArea":"2","cdArea":"13000"},{"statsDataId":"0003448238","cdCat01":"01"}]'

# Batch retrieve without metadata
curl -X POST "https://api.e-stat.go.jp/rest/3.0/app/json/getStatsDatas" \
  -d "appId=YOUR_APP_ID" \
  -d "metaGetFlg=N" \
  -d 'statsDatasSpec=[{"statsDataId":"0003448237","limit":"1000"},{"statsDataId":"0003448238","limit":"1000"}]'

# Batch retrieve in CSV format without section headers
curl -X POST "https://api.e-stat.go.jp/rest/3.0/app/getSimpleStatsDatas" \
  -d "appId=YOUR_APP_ID" \
  -d "sectionHeaderFlg=2" \
  -d 'statsDatasSpec=[{"statsDataId":"0003448237"},{"statsDataId":"0003448238"}]'

# Batch retrieve with mixed filtering per sub-request
curl -X POST "https://api.e-stat.go.jp/rest/3.0/app/json/getStatsDatas" \
  -d "appId=YOUR_APP_ID" \
  -d "replaceSpChar=3" \
  -d 'statsDatasSpec=[{"statsDataId":"0003448237","cdAreaFrom":"01000","cdAreaTo":"05000","cdTimeFrom":"2020000000"},{"statsDataId":"0003448238","lvCat01":"1","cdTime":"2020000000"}]'
```

## Usage Notes

- The `statsDatasSpec` parameter must be a valid JSON array string. Ensure proper URL encoding when sending via POST.
- Common parameters (`lang`, `metaGetFlg`, `replaceSpChar`, etc.) apply to ALL sub-requests uniformly. Per-sub-request overrides are not supported for these.
- Each sub-request can have its own `startPosition` and `limit`, but the 100,000 total cell limit applies across all sub-requests combined.
- Use this endpoint to reduce the number of API calls when you need data from multiple tables. Instead of N separate getStatsData calls, make one getStatsDatas call.
- The `requestNo` attribute is the key for correlating parameters, metadata, and data across the parallel response lists.
