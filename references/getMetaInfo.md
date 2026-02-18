# getMetaInfo (メタ情報取得)

Retrieve metadata (classification structure) for a specific statistics table. Returns the dimensional structure (tab, categories, area, time) needed to construct data filtering queries.

## URL

| Format | URL |
|--------|-----|
| XML    | `https://api.e-stat.go.jp/rest/3.0/app/getMetaInfo` |
| JSON   | `https://api.e-stat.go.jp/rest/3.0/app/json/getMetaInfo` |
| JSONP  | `https://api.e-stat.go.jp/rest/3.0/app/jsonp/getMetaInfo` |
| CSV    | `https://api.e-stat.go.jp/rest/3.0/app/getSimpleMetaInfo` |

**Method:** GET

## Parameters

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `appId` | Yes | Application ID | String |
| `statsDataId` | Yes | Statistics table ID (from TABLE_INF @id in getStatsList) | String |
| `lang` | No | Language | `J` (Japanese, default), `E` (English) |
| `explanationGetFlg` | No | Include explanations and annotations | `Y` (include, default), `N` (exclude) |
| `callback` | JSONP only | JSONP callback function name | String |

## Response Structure

```
GET_META_INFO
  RESULT
    STATUS
    ERROR_MSG
    DATE
  PARAMETER
    (echoed request parameters)
  METADATA_INF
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
      STATISTICS_NAME_SPEC
      TITLE_SPEC
      DESCRIPTION
    CLASS_INF
      CLASS_OBJ (repeated, one per dimension)
        @id                   -- dimension identifier (tab, cat01-cat15, area, time)
        @name                 -- dimension display name
        @description          -- dimension description (optional)
        CLASS (repeated, one per code in this dimension)
          @code               -- code identifier
          @name               -- display name
          @level              -- hierarchy depth level
          @unit               -- unit of measure (optional, primarily on tab items)
          @parentCode         -- parent code for hierarchical items (optional)
          @addInf             -- supplementary information (optional)
        EXPLANATION (@id)     -- explanation text (optional, when explanationGetFlg=Y)
```

### CLASS_OBJ Dimension IDs

| ID | Description |
|----|-------------|
| `tab` | Tabulation items (measures/indicators) |
| `cat01` - `cat15` | Category classifications (up to 15 dimensions) |
| `area` | Geographic area codes |
| `time` | Time period codes |

### CLASS Element Attributes

| Attribute | Description | Example |
|-----------|-------------|---------|
| `@code` | Unique code within the dimension | `01000` |
| `@name` | Human-readable name | `Hokkaido` |
| `@level` | Hierarchy level (1 = top) | `2` |
| `@unit` | Measurement unit | `Households`, `People` |
| `@parentCode` | Code of the parent element | `00000` |
| `@addInf` | Additional information | Supplementary notes |

## Example

```bash
# Get metadata for a statistics table
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getMetaInfo?appId=YOUR_APP_ID&statsDataId=0003448237"

# Get metadata without explanations
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getMetaInfo?appId=YOUR_APP_ID&statsDataId=0003448237&explanationGetFlg=N"

# Get metadata in English
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getMetaInfo?appId=YOUR_APP_ID&statsDataId=0003448237&lang=E"

# Get metadata in CSV format
curl "https://api.e-stat.go.jp/rest/3.0/app/getSimpleMetaInfo?appId=YOUR_APP_ID&statsDataId=0003448237"
```

## Usage Notes

- Always call getMetaInfo before getStatsData to understand the available dimensions (CLASS_OBJ ids) and their codes (CLASS codes). This tells you which `lv` and `cd` parameters are valid for filtering.
- The `@level` attribute indicates hierarchy depth. Use `lvArea`, `lvCat01`, etc. to filter by level.
- The `@parentCode` attribute reveals the tree structure. Higher-level codes aggregate child codes.
- The `@code` values from CLASS elements are used as values in `cdTab`, `cdCat01`, `cdArea`, `cdTime`, etc. parameters when calling getStatsData.
