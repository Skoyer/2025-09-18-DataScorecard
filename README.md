# Data Quality Scorecard PoC - Enhanced Version

Upload CSV/Excel files and get comprehensive XML quality analysis with detailed scoring and custom validation rules.

## New Features

### 1. Detailed Scoring System
- **scoring.txt**: Comprehensive breakdown of how the overall quality score was calculated
- Individual column scores based on multiple metrics (completeness, uniqueness, consistency, validity, accuracy)
- Configurable weights for different quality dimensions
- Custom rule penalties and adjustments

### 2. Iterative Analysis with XML Upload
- Upload both data files AND previous analysis XML files
- Custom validation rules are parsed from uploaded XML files and applied to new data
- Enables iterative improvement of data quality standards

### 3. Custom Validation Rules
Available rule types:
- **min_completeness**: Minimum required completeness percentage
- **min_uniqueness**: Minimum required uniqueness percentage  
- **required_column**: Column must be present in dataset
- **max_null_count**: Maximum allowed null values
- **data_type_validation**: Validate expected data types
- **range_validation**: Validate numeric ranges
- **pattern_validation**: Validate text patterns (regex)

### 4. Enhanced Output Files
Each analysis now generates:
- **analysis.xml**: Complete analysis with embedded GUID, timestamp, score, and custom rules
- **summary.txt**: LLM-generated human-readable summary
- **scoring.txt**: Detailed scoring methodology and breakdown

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Basic Analysis
1. Run the application: `python app.py`
2. Upload a CSV or Excel file
3. Download the generated analysis files

### Iterative Analysis with Custom Rules
1. Upload your data file and get initial analysis
2. Download the analysis.xml file
3. Edit the XML file to add custom validation rules (see `/rules` page for documentation)
4. Re-upload both your data file AND the modified XML file
5. Compare new scores with previous analysis

### Example Custom Rule in XML
```xml
<custom_rules>
  <rule type="min_completeness" column="email">
    <parameter name="threshold">0.95</parameter>
    <parameter name="penalty">15</parameter>
  </rule>
</custom_rules>
```

## Directory Structure
```
outputs/
├── dataset_name/
│   └── YYYYMMDDHHMMSS/
│       ├── analysis.xml
│       ├── summary.txt
│       └── scoring.txt
```

## API Endpoints
- `/` - Main upload page
- `/upload` - Handle file uploads (data + optional XML)
- `/download/<path>/<filename>` - Download generated files
- `/rules` - View custom rules documentation

## Custom Rules Documentation
Visit `/rules` in your browser to see complete documentation of available validation rules and how to add them to your XML files.

## Example Files
See `examples/sample_analysis_with_rules.xml` for a complete example of an analysis XML file with custom validation rules.