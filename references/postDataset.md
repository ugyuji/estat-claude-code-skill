# postDataset (データセット登録)

Register, update, or delete a dataset definition. A dataset saves a combination of a statistics table ID and filtering conditions for reuse with getStatsData.

## URL

| Format | URL |
|--------|-----|
| XML    | `https://api.e-stat.go.jp/rest/3.0/app/postDataset` |
| JSON   | `https://api.e-stat.go.jp/rest/3.0/app/json/postDataset` |
| JSONP  | `https://api.e-stat.go.jp/rest/3.0/app/jsonp/postDataset` |

**Method:** POST
**Content-Type:** `application/x-www-form-urlencoded`

Note: CSV format is not available for this endpoint.

## Parameters

### Core Parameters

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `appId` | Yes | Application ID | String |
| `dataSetId` | No | Dataset ID. Auto-generated if omitted on new registration. | Max 30 chars; alphanumeric, `-`, `_`, `.`, `@` |
| `statsDataId` | Required for new registration | Statistics table ID to associate | String |
| `dataSetName` | No | Display name for the dataset | Max 256 full-width characters |
| `processMode` | No | Operation mode | `E` = register/update (default), `D` = delete |
| `openSpecified` | No | Visibility setting | `0` = private (default), `1` = public |
| `lang` | No | Language | `J` (Japanese, default), `E` (English) |
| `callback` | JSONP only | JSONP callback function name | String |

### Filtering Parameters (Narrowing Conditions)

These define the data subset saved in the dataset. Same filtering parameters as getStatsData.

#### Tab (表章事項)

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `lvTab` | No | Tab hierarchy levels | Hyphen-separated levels |
| `cdTab` | No | Specific tab codes | Comma-separated codes |
| `cdTabFrom` | No | Tab code range start | Single code or `min` |
| `cdTabTo` | No | Tab code range end | Single code or `max` |

#### Time (時間軸)

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `lvTime` | No | Time hierarchy levels | Hyphen-separated levels |
| `cdTime` | No | Specific time codes | Comma-separated codes |
| `cdTimeFrom` | No | Time code range start | Single code or `min` |
| `cdTimeTo` | No | Time code range end | Single code or `max` |

#### Area (地域)

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `lvArea` | No | Area hierarchy levels | Hyphen-separated levels |
| `cdArea` | No | Specific area codes | Comma-separated codes |
| `cdAreaFrom` | No | Area code range start | Single code or `min` |
| `cdAreaTo` | No | Area code range end | Single code or `max` |

#### Categories (分類事項 Cat01-Cat15)

For each category N (`01` through `15`):

| Parameter | Required | Description | Valid Values |
|-----------|----------|-------------|--------------|
| `lvCat{NN}` | No | Category hierarchy levels | Hyphen-separated levels |
| `cdCat{NN}` | No | Specific category codes | Comma-separated codes |
| `cdCat{NN}From` | No | Category code range start | Single code or `min` |
| `cdCat{NN}To` | No | Category code range end | Single code or `max` |

## Response Structure

```
POST_DATASET
  RESULT
    STATUS
    ERROR_MSG
    DATE
  PARAMETER
    (echoed request parameters)
  DATASET_INF
    @id                       -- dataset ID (assigned or auto-generated)
```

### On Delete (processMode=D)

```
POST_DATASET
  RESULT
    STATUS                    -- 0 on success
    ERROR_MSG
    DATE
```

## Process Modes

| Mode | Behavior |
|------|----------|
| `E` (default) | If `dataSetId` does not exist, creates a new dataset. If it exists, updates the existing dataset. |
| `D` | Deletes the dataset identified by `dataSetId`. |

### Registration Notes

- When `dataSetId` is omitted during registration (`processMode=E`), a unique ID is auto-generated and returned in the response.
- `statsDataId` is required for new registrations but optional for updates (the existing association is preserved).
- When updating, only the specified filtering parameters are replaced. Unspecified parameters retain their previous values.
- If auto-generation of `dataSetId` fails (unlikely), STATUS `303` is returned.

## Example

```bash
# Register a new dataset with filtering conditions
curl -X POST "https://api.e-stat.go.jp/rest/3.0/app/json/postDataset" \
  -d "appId=YOUR_APP_ID" \
  -d "statsDataId=0003448237" \
  -d "dataSetName=Tokyo+Population+2020" \
  -d "lvArea=2" \
  -d "cdArea=13000" \
  -d "cdTimeFrom=2020000000" \
  -d "cdTimeTo=2020000000" \
  -d "openSpecified=0"

# Register with a custom dataset ID
curl -X POST "https://api.e-stat.go.jp/rest/3.0/app/json/postDataset" \
  -d "appId=YOUR_APP_ID" \
  -d "dataSetId=my-population-dataset-01" \
  -d "statsDataId=0003448237" \
  -d "dataSetName=Custom+Dataset" \
  -d "cdArea=01000,13000,27000"

# Update an existing dataset's filtering conditions
curl -X POST "https://api.e-stat.go.jp/rest/3.0/app/json/postDataset" \
  -d "appId=YOUR_APP_ID" \
  -d "dataSetId=my-population-dataset-01" \
  -d "cdArea=01000,13000,27000,40000"

# Make a dataset public
curl -X POST "https://api.e-stat.go.jp/rest/3.0/app/json/postDataset" \
  -d "appId=YOUR_APP_ID" \
  -d "dataSetId=my-population-dataset-01" \
  -d "openSpecified=1"

# Delete a dataset
curl -X POST "https://api.e-stat.go.jp/rest/3.0/app/json/postDataset" \
  -d "appId=YOUR_APP_ID" \
  -d "dataSetId=my-population-dataset-01" \
  -d "processMode=D"
```
