# getStatsList (統計表情報取得)

Search and retrieve a list of statistics tables matching specified criteria.

## URL

| Format | URL |
|--------|-----|
| XML    | `https://api.e-stat.go.jp/rest/3.0/app/getStatsList` |
| JSON   | `https://api.e-stat.go.jp/rest/3.0/app/json/getStatsList` |
| JSONP  | `https://api.e-stat.go.jp/rest/3.0/app/jsonp/getStatsList` |
| CSV    | `https://api.e-stat.go.jp/rest/3.0/app/getSimpleStatsList` |

**Method:** GET

## Parameters

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `appId` | Yes | Application ID | String |
| `lang` | No | Language | `J` (Japanese, default), `E` (English) |
| `surveyYears` | No | Survey reference year(s) | `yyyy`, `yyyymm`, `yyyymm-yyyymm` (range) |
| `openYears` | No | Publication year(s) | `yyyy`, `yyyymm`, `yyyymm-yyyymm` (range) |
| `statsField` | No | Statistics field classification | 2-digit (major category) or 4-digit (minor category) |
| `statsCode` | No | Statistics code | 5-digit (government agency) or 8-digit (full code) |
| `searchWord` | No | Search keywords in table titles | Free text; supports `AND`, `OR`, `NOT` operators |
| `searchKind` | No | Type of statistics to search | `1` = statistics tables (default), `2` = small-area/mesh statistics |
| `collectArea` | No | Geographic collection level | `1` = national, `2` = prefectural, `3` = municipal |
| `explanationGetFlg` | No | Include explanations/annotations | `Y` (include, default), `N` (exclude) |
| `statsNameList` | No | Return survey names only | `Y` = survey name list only (no table details) |
| `startPosition` | No | Starting row number for pagination | Integer (1-based) |
| `limit` | No | Maximum records to return | Integer (default: 100,000) |
| `updatedDate` | No | Filter by last update date | `yyyy`, `yyyymm`, `yyyymmdd`, or range with `-` |
| `callback` | JSONP only | JSONP callback function name | String |

### Search Keyword Operators

| Operator | Usage | Example |
|----------|-------|---------|
| `AND` | Both terms must match | `population AND census` |
| `OR` | Either term matches | `income OR salary` |
| `NOT` | Exclude term | `population NOT estimate` |

## Response Structure

```
GET_STATS_LIST
  RESULT
    STATUS
    ERROR_MSG
    DATE
  PARAMETER
    (echoed request parameters)
  DATALIST_INF
    NUMBER                    -- total count of matching tables
    RESULT_INF
      FROM_NUMBER
      TO_NUMBER
      NEXT_KEY                -- present only when more results exist
    TABLE_INF (repeated)      -- one per matching table
      @id                     -- statistics table ID (statsDataId)
      STAT_NAME (@code)       -- survey name and code
      GOV_ORG (@code)         -- government organization and code
      STATISTICS_NAME         -- full statistics name
      TITLE                   -- table title
      CYCLE                   -- publication cycle
      SURVEY_DATE             -- survey reference date
      OPEN_DATE               -- publication date
      SMALL_AREA              -- small area flag
      COLLECT_AREA            -- collection area level
      MAIN_CATEGORY (@code)   -- main category
      SUB_CATEGORY (@code)    -- sub-category
      OVERALL_TOTAL_NUMBER    -- total data cells
      UPDATED_DATE            -- last update date
      STATISTICS_NAME_SPEC    -- tabulation details (optional)
      TITLE_SPEC              -- table category, name, explanation (optional)
      DESCRIPTION             -- explanations per tabulation level (optional)
```

### statsNameList=Y Response

When `statsNameList=Y`, the response returns only survey names instead of full table details:

```
GET_STATS_LIST
  RESULT
  PARAMETER
  DATALIST_INF
    NUMBER
    LIST_INF (repeated)
      STAT_NAME (@code)
      GOV_ORG (@code)
```

## Example

```bash
# Search for population-related statistics tables
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getStatsList?appId=YOUR_APP_ID&searchWord=population&lang=E&limit=10"

# List tables for a specific survey code
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getStatsList?appId=YOUR_APP_ID&statsCode=00200521&limit=50"

# Search with date range filter
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getStatsList?appId=YOUR_APP_ID&surveyYears=202001-202312&searchWord=labor"

# Get CSV format
curl "https://api.e-stat.go.jp/rest/3.0/app/getSimpleStatsList?appId=YOUR_APP_ID&searchWord=census&limit=20"
```
