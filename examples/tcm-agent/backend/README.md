# TCM Agent Backend Module

This directory contains backend-related components for the TCM Agent system.

## Structure

```
backend/
├── __init__.py          # Re-exports all backend components
├── model_manager.py     # Model configuration and initialization
├── reports.py           # REST API endpoints for report management
└── tools/               # TCM Agent tool functions
    ├── __init__.py
    ├── health_report_tools.py  # Health report generation tools
    └── tcm_tools.py            # Traditional Chinese Medicine tools
```

## Components

### FilesystemBackend

The `FilesystemBackend` from deepagents already writes to physical disk by default (when `virtual_mode=False`, which is the default). This means:

- ✅ Files created by agents are persisted to disk immediately
- ✅ Files survive across server restarts
- ✅ Reports can be accessed via the `/api/reports` endpoints

**Usage:**
```python
from backend import FilesystemBackend

backend = FilesystemBackend(root_dir="./patients/patient_001")
```

### Model Manager

Handles model configuration loading and initialization:

- Multiple model providers (OpenRouter, Anthropic, OpenAI, Google Gemini, Evolink, etc.)
- Configuration-driven model selection
- Subagent-specific model configuration

**Usage:**
```python
from backend import load_model_config, create_model_from_config

config = load_model_config("model_config.yaml")
model = create_model_from_config(config, "evolink")
```

### Reports API

RESTful endpoints for managing health reports:

- `GET /api/reports/` - List all reports for all patients
- `GET /api/reports/{patient_id}` - List reports for a specific patient
- `GET /api/reports/{patient_id}/{report_name}` - Get report content
- `GET /api/reports/{patient_id}/{report_name}/download` - Download report file

**Example Usage:**
```bash
# List all reports
curl http://localhost:8000/api/reports/

# Get specific report
curl http://localhost:8000/api/reports/api_patient/report.md

# Download report
curl -O http://localhost:8000/api/reports/api_patient/report.md/download
```

### Backend Tools

Tool functions used by the TCM Agent:

#### Health Report Tools (`tools/health_report_tools.py`)

- `calculate_yuanqi_index`: Calculate vitality index (0-1000)
- `analyze_bazi_health`: Bazi (Eight Characters) health analysis
- `analyze_facial_diagnosis`: Facial diagnosis analysis
- `analyze_tongue_diagnosis`: Tongue diagnosis analysis
- `analyze_palm_diagnosis`: Palm diagnosis analysis
- `assess_health_risks`: 16-item health risk assessment
- `determine_body_constitution`: TCM body constitution determination

#### TCM Tools (`tools/tcm_tools.py`)

- `search_herb_kg`: Search herb knowledge graph
- `check_incompatibility`: Check herb incompatibility
- `query_acupoint`: Query acupoint information
- `search_tcm_literature`: Search TCM literature

**Usage:**
```python
from backend.tools.health_report_tools import calculate_yuanqi_index, analyze_tongue_diagnosis
from backend.tools.tcm_tools import search_herb_kg

# Calculate vitality index
index = calculate_yuanqi_index(gender="male", age=35, symptoms=["fatigue"])

# Analyze tongue image
result = analyze_tongue_diagnosis(image_path="tongue.jpg")

# Search herb information
herb_info = search_herb_kg(herb_name="黄芪")
```

## File Persistence

All files created by the agent (health reports, diagnosis files, prescriptions, etc.) are automatically persisted to disk in the following structure:

```
patients/
└── {patient_id}/
    ├── health_report/
    │   └── report.md
    ├── diagnosis/
    │   └── report.md
    └── prescription/
        └── plan.md
```

## Security

The reports API includes security checks to prevent path traversal attacks:

- All file paths are validated to ensure they remain within the patients directory
- Absolute and relative path traversal attempts are blocked
- Only `.md` files in the `health_report` directory are accessible
