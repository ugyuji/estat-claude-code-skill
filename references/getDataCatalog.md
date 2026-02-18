# getDataCatalog (データカタログ情報取得)

Retrieve data catalog information. Returns metadata about available datasets and their downloadable resources (Excel, CSV, PDF, XML files and database access).

## URL

| Format | URL |
|--------|-----|
| XML    | `https://api.e-stat.go.jp/rest/3.0/app/getDataCatalog` |
| JSON   | `https://api.e-stat.go.jp/rest/3.0/app/json/getDataCatalog` |
| JSONP  | `https://api.e-stat.go.jp/rest/3.0/app/jsonp/getDataCatalog` |

**Method:** GET

Note: CSV format is not available for this endpoint.

## Parameters

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `appId` | Yes | Application ID | String |
| `lang` | No | Language | `J` (Japanese, default), `E` (English) |
| `surveyYears` | No | Survey reference year(s) | `yyyy`, `yyyymm`, `yyyymm-yyyymm` (range) |
| `openYears` | No | Publication year(s) | `yyyy`, `yyyymm`, `yyyymm-yyyymm` (range) |
| `statsField` | No | Statistics field classification | 2-digit (major) or 4-digit (minor) |
| `statsCode` | No | Statistics code | 5-digit (agency) or 8-digit (full code) |
| `searchWord` | No | Search keywords | Free text; supports `AND`, `OR`, `NOT` operators |
| `collectArea` | No | Geographic collection level | `1` = national, `2` = prefectural, `3` = municipal |
| `explanationGetFlg` | No | Include explanations | `Y` (include, default), `N` (exclude) |
| `dataType` | No | Filter by resource format type | Comma-separated: `XLS`, `CSV`, `PDF`, `XML`, `XLS_REP`, `DB` |
| `catalogId` | No | Specific catalog ID | String |
| `resourceId` | No | Specific resource ID | String |
| `startPosition` | No | Starting row number for pagination | Integer (1-based) |
| `limit` | No | Maximum records to return | Integer (default: 100) |
| `updatedDate` | No | Filter by last update date | `yyyy`, `yyyymm`, `yyyymmdd`, or range with `-` |
| `callback` | JSONP only | JSONP callback function name | String |

### dataType Values

| Value | Description |
|-------|-------------|
| `XLS` | Excel file |
| `CSV` | CSV file |
| `PDF` | PDF file |
| `XML` | XML file |
| `XLS_REP` | Excel report file |
| `DB` | Database (API) access |

When omitted, all data types are returned. Multiple types can be specified comma-separated (e.g., `CSV,DB`).

## Response Structure

```
GET_DATA_CATALOG
  RESULT
    STATUS
    ERROR_MSG
    DATE
  PARAMETER
    (echoed request parameters)
  DATA_CATALOG_LIST_INF
    NUMBER                    -- total count of matching catalogs
    RESULT_INF
      FROM_NUMBER
      TO_NUMBER
      NEXT_KEY                -- present only when more results exist
    DATA_CATALOG_INF (repeated)
      @id                     -- catalog ID (catalogId)
      DATASET
        STAT_NAME             -- survey name
        ORGANIZATION          -- responsible organization
        TITLE
          NAME                -- dataset title
          TABULATION          -- tabulation details
        DESCRIPTION           -- dataset description
        PUBLISHER             -- publishing entity
        CONTACT_POINT         -- contact information
        CREATOR               -- data creator
        RELEASE_DATE          -- initial publication date
        LAST_MODIFIED_DATE    -- last update date
        FREQUENCY_OF_UPDATE   -- update frequency
        LANDING_PAGE          -- URL to the dataset landing page
      RESOURCES
        RESOURCE (repeated)
          @id                 -- resource ID (resourceId)
          TITLE               -- resource title
          URL                 -- download URL
          DESCRIPTION         -- resource description
          FORMAT              -- file format (XLS, CSV, PDF, XML, XLS_REP, DB)
          RELEASE_DATE        -- resource publication date
          LAST_MODIFIED_DATE  -- resource last update date
          RESOURCE_LICENCE_ID -- license identifier
          LANGUAGE            -- resource language
```

## Example

```bash
# Browse all data catalogs (default limit: 100)
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getDataCatalog?appId=YOUR_APP_ID"

# Search for population-related catalogs with CSV and DB resources
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getDataCatalog?appId=YOUR_APP_ID&searchWord=population&dataType=CSV,DB"

# Get catalogs for a specific statistics code
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getDataCatalog?appId=YOUR_APP_ID&statsCode=00200521&limit=50"

# Get a specific catalog by ID
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getDataCatalog?appId=YOUR_APP_ID&catalogId=CATALOG_ID_HERE"

# Get catalogs updated in 2023
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getDataCatalog?appId=YOUR_APP_ID&updatedDate=2023"

# Paginate through catalogs
curl "https://api.e-stat.go.jp/rest/3.0/app/json/getDataCatalog?appId=YOUR_APP_ID&limit=20&startPosition=1"
```

## Usage Notes

- The default `limit` for this endpoint is 100 (unlike other endpoints which default to 100,000).
- Each `DATA_CATALOG_INF` entry represents a logical dataset that may have multiple physical resources (files) in different formats.
- The `RESOURCES` section lists all available downloads. Use `dataType` to filter by format.
- `DB` type resources indicate that the data is accessible through the e-Stat API (via getStatsData), not as a file download.
- The `URL` field in each `RESOURCE` provides a direct download link for file-based resources.
- Use `catalogId` and `resourceId` to retrieve specific catalog entries or resources when you already know their identifiers.
