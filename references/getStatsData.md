# getStatsData (統計データ取得)

Retrieve statistical data values from a specific statistics table or registered dataset. Supports extensive filtering by hierarchy level and code ranges across all dimensions.

## URL

| Format | URL |
|--------|-----|
| XML    | `https://api.e-stat.go.jp/rest/3.0/app/getStatsData` |
| JSON   | `https://api.e-stat.go.jp/rest/3.0/app/json/getStatsData` |
| JSONP  | `https://api.e-stat.go.jp/rest/3.0/app/jsonp/getStatsData` |
| CSV    | `https://api.e-stat.go.jp/rest/3.0/app/getSimpleStatsData` |

**Method:** GET

## Parameters

### Required Parameters

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `appId` | Yes | Application ID | String |
| `statsDataId` | One of these required | Statistics table ID | String |
| `dataSetId` | One of these required | Registered dataset ID | String |

`statsDataId` and `dataSetId` are mutually exclusive. Specify exactly one.

### Common Parameters

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `lang` | No | Language | `J` (Japanese, default), `E` (English) |
| `metaGetFlg` | No | Include metadata (CLASS_INF) in response | `Y` (include, default), `N` (exclude) |
| `cntGetFlg` | No | Return count only (no data) | `Y` (count only), `N` (return data, default) |
| `explanationGetFlg` | No | Include explanations | `Y` (include, default), `N` (exclude) |
| `annotationGetFlg` | No | Include annotations | `Y` (include, default), `N` (exclude) |
| `replaceSpChar` | No | How to handle special characters in values | `0` = keep as-is (default), `1` = replace with zero, `2` = replace with null, `3` = replace with NA |
| `startPosition` | No | Starting row number for pagination | Integer (1-based) |
| `limit` | No | Maximum records to return | Integer (default: 100,000) |
| `sectionHeaderFlg` | No | CSV section headers | `1` = include (default), `2` = skip |
| `callback` | JSONP only | JSONP callback function name | String |

### Filtering Parameters - Tab (表章事項)

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `lvTab` | No | Select tab hierarchy levels | Hyphen-separated levels, e.g., `1`, `1-2` |
| `cdTab` | No | Select specific tab codes | Comma-separated codes, e.g., `001,002` |
| `cdTabFrom` | No | Tab code range start | Single code or `min` |
| `cdTabTo` | No | Tab code range end | Single code or `max` |

### Filtering Parameters - Time (時間軸)

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `lvTime` | No | Select time hierarchy levels | Hyphen-separated levels |
| `cdTime` | No | Select specific time codes | Comma-separated codes |
| `cdTimeFrom` | No | Time code range start | Single code or `min` |
| `cdTimeTo` | No | Time code range end | Single code or `max` |

### Filtering Parameters - Area (地域)

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `lvArea` | No | Select area hierarchy levels | Hyphen-separated levels |
| `cdArea` | No | Select specific area codes | Comma-separated codes |
| `cdAreaFrom` | No | Area code range start | Single code or `min` |
| `cdAreaTo` | No | Area code range end | Single code or `max` |

### Filtering Parameters - Categories (分類事項 Cat01-Cat15)

For each category dimension N (01 through 15), the following parameters are available:

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `lvCat{NN}` | No | Select category hierarchy levels | Hyphen-separated levels |
| `cdCat{NN}` | No | Select specific category codes | Comma-separated codes |
| `cdCat{NN}From` | No | Category code range start | Single code or `min` |
| `cdCat{NN}To` | No | Category code range end | Single code or `max` |

Where `{NN}` is `01`, `02`, `03`, ... `15`.

### Filtering Rules

- `lv` (level) and `cd` (code) parameters for the same dimension can be combined. Both conditions are applied (AND logic).
- `cd` (specific codes) and `cdFrom`/`cdTo` (range) for the same dimension are mutually exclusive.
- `min` and `max` keywords refer to the minimum and maximum code values in that dimension.
- `min`/`max` cannot be combined with comma-separated multiple codes.
- Maximum 100 code values per parameter.
- Only specify filtering parameters for dimensions that exist in the target table (check with getMetaInfo first).

## Response Structure

```
GET_STATS_DATA
  RESULT
    STATUS
    ERROR_MSG
    DATE
  PARAMETER
    (echoed request parameters)
  STATISTICAL_DATA
    RESULT_INF
      TOTAL_NUMBER            -- total matching data cells
      FROM_NUMBER             -- first row in this response
      TO_NUMBER               -- last row in this response
      NEXT_KEY                -- next startPosition (only when more data exists)
    TABLE_INF (@id)
      STAT_NAME (@code)
      GOV_ORG (@code)
      STATISTICS_NAME
      TITLE
      CYCLE
      SURVEY_DATE
      OPEN_DATE
      SMALL_AREA
      COLLECT_AREA
      MAIN_CATEGORY (@code)
      SUB_CATEGORY (@code)
      OVERALL_TOTAL_NUMBER
      UPDATED_DATE
    CLASS_INF                 -- only when metaGetFlg=Y
      CLASS_OBJ (repeated)
        @id                   -- dimension ID (tab, cat01-15, area, time)
        @name                 -- dimension name
        CLASS (repeated)
          @code
          @name
          @level
          @unit               -- optional
          @parentCode         -- optional
    DATA_INF
      NOTE (repeated)         -- special character definitions
        @char                 -- the special character
        (text content)        -- meaning of the character
      ANNOTATION (repeated)   -- annotation definitions
        (annotation text)
      VALUE (repeated)        -- data values
        @tab                  -- tab code
        @cat01 - @cat15       -- category codes (only present dimensions)
        @area                 -- area code
        @time                 -- time code
        @unit                 -- unit of measure
        @annotation           -- annotation mark (optional)
        (text content)        -- numeric value
```

### VALUE Element

Each `VALUE` element represents a single data cell. Attributes identify which codes from each dimension apply. The text content is the numeric value.

Example:
```xml
<VALUE tab="006" cat01="000" area="00000" time="2012000000" unit="Households">28547900</VALUE>
```

Only attributes for dimensions present in the table are included. The `@annotation` attribute appears only when the value has an associated annotation.

### Special Characters in Values

Some values contain special characters instead of numbers (e.g., `-`, `*`, `x`, `...`). The `NOTE` elements define their meanings. Use `replaceSpChar` to control handling:

| replaceSpChar | Behavior |
|---------------|----------|
| `0` | Keep special characters as-is (default) |
| `1` | Replace with `0` |
| `2` | Replace with empty/null |
| `3` | Replace with `NA` |

## Example

```bash
# Get all data from a statistics table
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getStatsData?appId=YOUR_APP_ID&statsDataId=0003448237"

# Get data filtered by area (prefectural level only)
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getStatsData?appId=YOUR_APP_ID&statsDataId=0003448237&lvArea=2"

# Get data for specific prefectures and time range
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getStatsData?appId=YOUR_APP_ID&statsDataId=0003448237&cdArea=01000,13000,27000&cdTimeFrom=2015000000&cdTimeTo=2020000000"

# Get data without metadata, replacing special chars with NA
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getStatsData?appId=YOUR_APP_ID&statsDataId=0003448237&metaGetFlg=N&replaceSpChar=3"

# Get count only (no data values)
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getStatsData?appId=YOUR_APP_ID&statsDataId=0003448237&cntGetFlg=Y"

# Get CSV data without section headers
curl "https://api.e-stat.go.jp/rest/3.0/app/getSimpleStatsData?appId=YOUR_APP_ID&statsDataId=0003448237&sectionHeaderFlg=2"

# Paginate through large datasets
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getStatsData?appId=YOUR_APP_ID&statsDataId=0003448237&limit=10000&startPosition=1"
# Then use NEXT_KEY value for subsequent requests
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getStatsData?appId=YOUR_APP_ID&statsDataId=0003448237&limit=10000&startPosition=10001"
```
