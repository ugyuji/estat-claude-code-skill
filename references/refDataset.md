# refDataset (データセット参照)

Reference registered datasets. Can list all accessible datasets or retrieve details of a specific dataset including its narrowing conditions.

## URL

| Format | URL |
|--------|-----|
| XML    | `https://api.e-stat.go.jp/rest/3.0/app/refDataset` |
| JSON   | `https://api.e-stat.go.jp/rest/3.0/app/json/refDataset` |
| JSONP  | `https://api.e-stat.go.jp/rest/3.0/app/jsonp/refDataset` |

**Method:** GET

Note: CSV format is not available for this endpoint.

## Parameters

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `appId` | Yes | Application ID | String |
| `dataSetId` | No | Specific dataset ID to retrieve. If omitted, lists all accessible datasets. | String |
| `lang` | No | Language | `J` (Japanese, default), `E` (English) |
| `collectArea` | No | Filter datasets by geographic collection level | `1` = national, `2` = prefectural, `3` = municipal |
| `explanationGetFlg` | No | Include explanations | `Y` (include, default), `N` (exclude) |
| `callback` | JSONP only | JSONP callback function name | String |

## Response Structure

The response structure differs depending on whether `dataSetId` is specified.

### Without dataSetId (List All Datasets)

```
GET_DATASET_LIST
  RESULT
    STATUS
    ERROR_MSG
    DATE
  PARAMETER
    (echoed request parameters)
  DATASET_LIST_INF
    NUMBER                    -- total count of accessible datasets
    RESULT_INF
      FROM_NUMBER
      TO_NUMBER
      NEXT_KEY                -- present only when more results exist
    DATASET_INF (repeated)    -- one per dataset
      @id                     -- dataset ID
      DATASET_NAME            -- display name
      PUBLIC_STATE            -- visibility (private/public)
      RESULT_INF
        TOTAL_NUMBER          -- total data cells in this dataset
      TABLE_INF (@id)         -- associated statistics table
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
```

### With dataSetId (Single Dataset Detail)

```
REF_DATASET
  RESULT
    STATUS
    ERROR_MSG
    DATE
  PARAMETER
    (echoed request parameters)
  DATASET_INF
    @id                       -- dataset ID
    DATASET_NAME              -- display name
    PUBLIC_STATE              -- visibility
    RESULT_INF
      TOTAL_NUMBER            -- total data cells
    TABLE_INF (@id)           -- associated statistics table
      (same fields as above)
    NARROWING_COND            -- saved filtering conditions
      LEVEL_TAB_COND          -- lvTab value
      CODE_TAB_SELECT         -- cdTab value
      CODE_TAB_FROM           -- cdTabFrom value
      CODE_TAB_TO             -- cdTabTo value
      LEVEL_TIME_COND         -- lvTime value
      CODE_TIME_SELECT        -- cdTime value
      CODE_TIME_FROM          -- cdTimeFrom value
      CODE_TIME_TO            -- cdTimeTo value
      LEVEL_AREA_COND         -- lvArea value
      CODE_AREA_SELECT        -- cdArea value
      CODE_AREA_FROM          -- cdAreaFrom value
      CODE_AREA_TO            -- cdAreaTo value
      LEVEL_CAT01_COND        -- lvCat01 value
      CODE_CAT01_SELECT       -- cdCat01 value
      CODE_CAT01_FROM         -- cdCat01From value
      CODE_CAT01_TO           -- cdCat01To value
      ... (through Cat15)
    CLASS_INF                 -- metadata for the associated table
      CLASS_OBJ (repeated)
        @id
        @name
        CLASS (repeated)
          @code
          @name
          @level
          @unit
          @parentCode
```

### NARROWING_COND Field Mapping

| Response Field | Corresponds To |
|----------------|----------------|
| `LEVEL_TAB_COND` | `lvTab` |
| `CODE_TAB_SELECT` | `cdTab` |
| `CODE_TAB_FROM` | `cdTabFrom` |
| `CODE_TAB_TO` | `cdTabTo` |
| `LEVEL_TIME_COND` | `lvTime` |
| `CODE_TIME_SELECT` | `cdTime` |
| `CODE_TIME_FROM` | `cdTimeFrom` |
| `CODE_TIME_TO` | `cdTimeTo` |
| `LEVEL_AREA_COND` | `lvArea` |
| `CODE_AREA_SELECT` | `cdArea` |
| `CODE_AREA_FROM` | `cdAreaFrom` |
| `CODE_AREA_TO` | `cdAreaTo` |
| `LEVEL_CAT{NN}_COND` | `lvCat{NN}` |
| `CODE_CAT{NN}_SELECT` | `cdCat{NN}` |
| `CODE_CAT{NN}_FROM` | `cdCat{NN}From` |
| `CODE_CAT{NN}_TO` | `cdCat{NN}To` |

## Example

```bash
# List all accessible datasets
curl "https://api.e-stat.go.jp/rest/3.0/app/json/refDataset?appId=YOUR_APP_ID"

# List datasets filtered by collection area (national only)
curl "https://api.e-stat.go.jp/rest/3.0/app/json/refDataset?appId=YOUR_APP_ID&collectArea=1"

# Get details of a specific dataset
curl "https://api.e-stat.go.jp/rest/3.0/app/json/refDataset?appId=YOUR_APP_ID&dataSetId=my-population-dataset-01"

# Get dataset details without explanations
curl "https://api.e-stat.go.jp/rest/3.0/app/json/refDataset?appId=YOUR_APP_ID&dataSetId=my-population-dataset-01&explanationGetFlg=N"
```

## Usage Notes

- Use the list mode (without `dataSetId`) to discover all datasets you have access to, including public datasets shared by other users.
- Use the detail mode (with `dataSetId`) to inspect the exact narrowing conditions saved in a dataset before using it with getStatsData.
- The `NARROWING_COND` section in the detail response shows all the filtering parameters that were set when the dataset was registered via postDataset.
- Empty narrowing condition fields mean no filter was applied for that dimension.
