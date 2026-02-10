# Product Requirements Document: DataLens — Data Quality Analyzer

## Overview

**Product Name:** DataLens
**Purpose:** A single-page web application that enables private equity firms to evaluate the quality of their data assets. Users upload CSV/Excel files, run an AI-powered analysis, and receive a visual dashboard of data quality scores, anomalies, and category-level breakdowns.
**Target User:** Private equity analysts, portfolio operations teams, due diligence professionals.

---

## Architecture

### Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React (Vite) with Tailwind CSS |
| Backend | Python FastAPI |
| File Handling | `pandas`, `openpyxl` for parsing uploads |
| AI Analysis | Mock/stubbed for now — returns realistic synthetic results |
| Charts | Recharts (React charting library) |

### Project Structure

```
datalens/
├── backend/
│   ├── main.py                  # FastAPI app entry point
│   ├── requirements.txt         # Python dependencies
│   ├── routers/
│   │   ├── projects.py          # CRUD for projects
│   │   ├── uploads.py           # File upload + preview
│   │   └── analysis.py          # Run analysis + return mock results
│   ├── models/
│   │   └── schemas.py           # Pydantic models
│   ├── services/
│   │   ├── file_parser.py       # CSV/Excel parsing + preview generation
│   │   └── mock_analyzer.py     # Mock AI analysis engine
│   └── data/                    # Temp storage for uploaded files
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   ├── index.html
│   ├── src/
│   │   ├── App.jsx              # Root layout: sidebar + main panel
│   │   ├── main.jsx             # Entry point
│   │   ├── api.js               # Axios/fetch wrapper for backend calls
│   │   ├── components/
│   │   │   ├── Sidebar.jsx              # Left panel: project list
│   │   │   ├── ProjectItem.jsx          # Individual project row
│   │   │   ├── MainPanel.jsx            # Right panel container with tabs
│   │   │   ├── UploadTab.jsx            # Tab 1: file upload + preview
│   │   │   ├── FilePreview.jsx          # Data table preview of uploaded file
│   │   │   ├── AnalysisTab.jsx          # Tab 2: analysis results dashboard
│   │   │   ├── ScoreCard.jsx            # Overall quality score (High/Med/Low)
│   │   │   ├── AnomalyBreakdown.jsx     # Chart: anomaly types
│   │   │   ├── CategoryQuality.jsx      # Chart: quality by data category
│   │   │   └── IssuesList.jsx           # Detailed issues table
│   │   └── styles/
│   │       └── index.css
└── README.md                    # Setup + run instructions
```

---

## Detailed Feature Specifications

### 1. Sidebar — Project List (Left Panel)

**Component:** `Sidebar.jsx`

**Behavior:**
- Displays a vertical list of projects with a header "Projects" at the top.
- Each project shows: project name, creation date, and a status indicator (dot or badge):
  - `gray` = Created, no analysis run yet
  - `blue` = File uploaded, ready to analyze
  - `green` = Analysis complete
  - `red` = Analysis found critical issues
- A "+ New Project" button at the top opens a simple modal or inline input to name a new project.
- Clicking a project selects it and loads its state into the Main Panel.
- The selected project is visually highlighted (e.g., light blue background, left border accent).
- Projects are stored in-memory on the backend (no database needed — use a Python dict or list).

**API Endpoints:**
- `GET /api/projects` — List all projects
- `POST /api/projects` — Create a new project `{ "name": "string" }`
- `GET /api/projects/{project_id}` — Get project details including upload/analysis state
- `DELETE /api/projects/{project_id}` — Delete a project

**Pydantic Schema:**
```python
class Project(BaseModel):
    id: str                    # UUID
    name: str
    created_at: datetime
    status: str                # "created" | "uploaded" | "analyzing" | "complete" | "critical"
    file_name: Optional[str]
    file_preview: Optional[dict]   # First N rows + column info
    analysis_result: Optional[dict]
```

---

### 2. Main Panel — Upload Tab (Tab 1)

**Component:** `UploadTab.jsx`

**Layout — two sections stacked vertically:**

#### Section A: File Upload Area
- Large drag-and-drop zone with dashed border, icon, and text: "Drag & drop a CSV or Excel file here, or click to browse"
- Accepted file types: `.csv`, `.xlsx`, `.xls`
- Max file size: 50MB (display error if exceeded)
- On successful upload, show: file name, file size, number of rows, number of columns
- A small "Remove" link to clear the upload and start over

#### Section B: Data Preview
- Renders after upload completes
- Shows a scrollable HTML table of the first 20 rows of the uploaded data
- Column headers displayed in bold with the detected data type shown below each header in small gray text (e.g., `string`, `number`, `date`, `boolean`)
- Total row count and column count shown above the table
- A prominent "Run Analysis" button below the preview table
  - Button is disabled until a file is uploaded
  - On click: sends request to backend, shows a loading spinner, and auto-switches to the Analysis tab when complete

**API Endpoints:**
- `POST /api/projects/{project_id}/upload` — Multipart file upload. Returns preview data.
- Response:
```json
{
  "file_name": "revenue_data.csv",
  "file_size_bytes": 245000,
  "row_count": 1523,
  "column_count": 14,
  "columns": [
    { "name": "Company", "dtype": "string", "sample_values": ["Acme Corp", "Beta LLC"] },
    { "name": "Revenue_Q1", "dtype": "number", "sample_values": [1200000, 850000] },
    { "name": "Date", "dtype": "date", "sample_values": ["2024-01-15", "2024-02-20"] }
  ],
  "preview_rows": [
    { "Company": "Acme Corp", "Revenue_Q1": 1200000, "Date": "2024-01-15", ... },
    ...
  ]
}
```

---

### 3. Main Panel — Analysis Tab (Tab 2)

**Component:** `AnalysisTab.jsx`

**This tab is the core of the product.** It displays the results of the mock AI analysis. The tab should only be accessible after an analysis has been run (otherwise show a disabled state with message: "Upload a file and run analysis to see results").

**Trigger:**
- `POST /api/projects/{project_id}/analyze` — Kicks off analysis. Returns mock results.

**The Analysis Tab has four sections, laid out as a dashboard grid:**

---

#### Section 1: Overall Data Quality Scorecard

**Component:** `ScoreCard.jsx`

**Layout:** A prominent card at the top spanning full width.

**Content:**
- Large circular gauge or radial progress indicator showing an overall quality score from 0–100
- Score label with color coding:
  - 80–100: "High Quality" — green
  - 50–79: "Medium Quality" — amber/yellow
  - 0–49: "Low Quality" — red
- Below the gauge: 3 mini stat cards in a row:
  - **Total Records Analyzed:** e.g., "1,523 rows"
  - **Issues Found:** e.g., "237 issues"
  - **Critical Issues:** e.g., "12 critical"
- A small text summary: "Analysis completed in 3.2 seconds. 84.4% of records passed all quality checks."

**Mock Data Range:** Score should vary between 45–92 depending on randomized mock. Use a seed based on project_id for consistency.

---

#### Section 2: Anomaly Type Breakdown

**Component:** `AnomalyBreakdown.jsx`

**Layout:** Card with a horizontal bar chart and a summary table side by side.

**Anomaly Types (hardcoded categories for mock):**
| Anomaly Type | Description | Icon |
|---|---|---|
| Missing Values | Required fields with null/empty values | ⚠️ |
| Duplicate Records | Rows that appear to be duplicates | 🔁 |
| Format Inconsistencies | Dates in wrong format, inconsistent casing, etc. | 🔤 |
| Outliers | Numeric values far outside expected range | 📊 |
| Misclassified Data | Values in wrong columns or categories | 🏷️ |
| Referential Gaps | Foreign key references that don't resolve | 🔗 |
| Stale Data | Records with timestamps older than expected | ⏰ |

**Chart:** Horizontal bar chart (Recharts `BarChart` with `layout="vertical"`) showing count of each anomaly type. Bars color-coded by severity.

**Table:** Below or beside the chart. Columns: `Anomaly Type`, `Count`, `% of Total Issues`, `Severity` (High/Medium/Low badge).

**Mock Data:** Generate random counts for each anomaly type. Missing Values and Outliers should generally have the highest counts to feel realistic.

---

#### Section 3: Data Category Quality Rankings

**Component:** `CategoryQuality.jsx`

**Layout:** Card with a table and a grouped bar chart.

**Purpose:** Show data quality broken down by business categories that PE firms care about. Each category gets its own quality score.

**Categories (hardcoded for mock):**
| Category | Description |
|---|---|
| Revenue | Top-line revenue figures, MRR, ARR |
| COGS / Cost of Goods Sold | Direct costs tied to revenue |
| Operating Expenses | SG&A, R&D, marketing spend |
| Headcount & HR | Employee data, compensation, turnover |
| Facilities & Real Estate | Lease data, property costs, square footage |
| Customer Data | Customer lists, churn, LTV, segmentation |
| Debt & Capital Structure | Loan terms, interest rates, covenants |
| Working Capital | AR, AP, inventory turnover |

**Chart:** Grouped bar chart or a stacked horizontal bar chart. Each category has a quality score bar (0–100) and an issue count bar. Color code the quality score bar using the same High/Med/Low scheme.

**Table below chart:** Columns: `Category`, `Quality Score`, `Records`, `Issues`, `Top Issue Type`, `Trend` (↑ improving or ↓ degrading — mock this randomly).

**Mock Data:** Revenue and Customer Data should generally score higher. Facilities and Working Capital should score lower to create a realistic distribution.

---

#### Section 4: Detailed Issues List

**Component:** `IssuesList.jsx`

**Layout:** A scrollable, sortable table at the bottom.

**Columns:**
| Column | Description |
|---|---|
| Severity | High (red) / Medium (amber) / Low (gray) badge |
| Category | Which data category (Revenue, COGS, etc.) |
| Anomaly Type | Missing Values, Outliers, etc. |
| Column Name | Which column in the uploaded file |
| Row Range | e.g., "Rows 45–52" or "Row 118" |
| Description | Human-readable issue description |
| Recommendation | Suggested fix |

**Features:**
- Sortable by any column (click column header)
- Filterable by Severity and Category using dropdowns above the table
- Paginated: 20 rows per page
- Show total issue count in header: "Showing 1–20 of 237 issues"

**Mock Data:** Generate 30–80 mock issues with realistic descriptions. Examples:
- "Missing values in 'Revenue_Q1' for rows 45–52. 8 records affected."
- "Outlier detected: 'Operating_Expense' value of $45.2M in row 118 is 12.3x the column median."
- "Date format inconsistency in 'Close_Date': 15 records use MM/DD/YYYY while 1,508 use YYYY-MM-DD."
- "Potential duplicate: Rows 203 and 204 share identical values across 11 of 14 columns."
- "Stale data: 23 records in 'Customer_Segment' have timestamps older than 18 months."

**Recommendations (examples):**
- "Review and fill missing Revenue_Q1 values. Consider imputing from Q2 data or flagging for manual review."
- "Verify the $45.2M operating expense entry. This may be a data entry error (extra zero)."
- "Standardize date format to YYYY-MM-DD across all records."

---

## Backend Mock Analysis Engine

**File:** `services/mock_analyzer.py`

**Purpose:** Generates realistic-looking analysis results without running any actual AI model. This will be replaced later with real ML/AI analysis.

**Implementation Notes:**
- Use `random.seed(hash(project_id))` to generate consistent results per project (same project always gets same results).
- Parse the actual uploaded file with pandas to extract real column names, row counts, and data types. Use these real metadata in the mock output so it feels authentic.
- Generate anomaly counts proportional to the actual dataset size.
- Distribute issues across the hardcoded PE categories by mapping uploaded column names to categories using simple keyword matching:
  - Columns containing "rev", "sales", "mrr", "arr" → Revenue
  - Columns containing "cost", "cogs", "expense" → COGS or Operating Expenses
  - Columns containing "employee", "head", "salary", "comp" → Headcount & HR
  - Columns containing "lease", "rent", "sqft", "property" → Facilities
  - Columns containing "customer", "churn", "ltv", "segment" → Customer Data
  - Columns containing "debt", "loan", "interest", "covenant" → Debt & Capital
  - Columns containing "ar", "ap", "inventory", "receivable", "payable" → Working Capital
  - Unmatched columns → assign to a "General / Uncategorized" bucket
- Generate issue descriptions that reference actual column names from the uploaded file.

**Response Schema:**
```json
{
  "project_id": "uuid",
  "analyzed_at": "2025-02-08T14:30:00Z",
  "duration_seconds": 3.2,
  "overall_score": 72,
  "overall_rating": "Medium",
  "total_records": 1523,
  "total_issues": 237,
  "critical_issues": 12,
  "pass_rate": 84.4,
  "anomaly_breakdown": [
    {
      "type": "Missing Values",
      "count": 89,
      "percentage": 37.6,
      "severity": "High"
    },
    ...
  ],
  "category_scores": [
    {
      "category": "Revenue",
      "score": 91,
      "rating": "High",
      "record_count": 312,
      "issue_count": 8,
      "top_issue": "Format Inconsistencies",
      "trend": "improving"
    },
    ...
  ],
  "issues": [
    {
      "id": "issue-001",
      "severity": "High",
      "category": "Revenue",
      "anomaly_type": "Missing Values",
      "column_name": "Revenue_Q1",
      "row_range": "Rows 45–52",
      "description": "Missing values in 'Revenue_Q1' for rows 45–52. 8 records affected.",
      "recommendation": "Review and fill missing values. Consider imputing from adjacent quarters."
    },
    ...
  ]
}
```

---

## API Endpoint Summary

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/projects` | List all projects |
| `POST` | `/api/projects` | Create a new project |
| `GET` | `/api/projects/{id}` | Get project with current state |
| `DELETE` | `/api/projects/{id}` | Delete a project |
| `POST` | `/api/projects/{id}/upload` | Upload CSV/Excel file |
| `POST` | `/api/projects/{id}/analyze` | Run mock analysis |
| `GET` | `/api/projects/{id}/analysis` | Get analysis results |

---

## UI/UX Specifications

### Layout

```
┌──────────────────────────────────────────────────────────────┐
│  DataLens                                          [user]    │
├────────────┬─────────────────────────────────────────────────┤
│            │                                                 │
│  PROJECTS  │   [ Upload ]  [ Analysis ]                      │
│            │  ─────────────────────────────────────────────── │
│ + New      │                                                 │
│            │   Tab Content Area                              │
│ ► Project1 │                                                 │
│   Project2 │   (Upload tab: drag-drop zone + preview table)  │
│   Project3 │   (Analysis tab: scorecard + charts + issues)   │
│            │                                                 │
│            │                                                 │
│            │                                                 │
├────────────┴─────────────────────────────────────────────────┤
│  Footer: DataLens v0.1                                       │
└──────────────────────────────────────────────────────────────┘
```

### Design System

- **Font:** Inter or system sans-serif
- **Primary Color:** `#2563EB` (blue-600) — for accents, selected states, primary buttons
- **Background:** `#F9FAFB` (gray-50) for main area, `#FFFFFF` for cards
- **Sidebar Background:** `#1E293B` (slate-800) — dark sidebar
- **Sidebar Text:** `#E2E8F0` (slate-200)
- **Border Radius:** `8px` for cards, `6px` for buttons
- **Shadows:** `shadow-sm` on cards for subtle depth
- **Score Colors:**
  - High: `#16A34A` (green-600)
  - Medium: `#D97706` (amber-600)
  - Low: `#DC2626` (red-600)

### Responsive Behavior

- Sidebar: fixed width 280px on desktop. Collapsible to icon-only (48px) on smaller screens.
- Main panel: flex-grow to fill remaining space.
- Minimum supported width: 1024px (this is a desktop-first analytics tool).

---

## State Management

Use React `useState` and `useContext` (or prop drilling given the small app size). No Redux needed.

**Key State:**
```javascript
{
  projects: [],                    // List of all projects
  selectedProjectId: null,         // Currently selected project
  activeTab: "upload",             // "upload" | "analysis"
  uploadState: {
    isUploading: false,
    preview: null,                 // Preview data from backend
    error: null
  },
  analysisState: {
    isAnalyzing: false,
    results: null,                 // Full analysis results from backend
    error: null
  }
}
```

---

## Setup & Run Instructions

Include a `README.md` in the root with:

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**requirements.txt:**
```
fastapi>=0.104.0
uvicorn>=0.24.0
python-multipart>=0.0.6
pandas>=2.1.0
openpyxl>=3.1.0
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend dev server runs on `http://localhost:5173` and proxies API calls to `http://localhost:8000`.

**vite.config.js** should include:
```javascript
server: {
  proxy: {
    '/api': 'http://localhost:8000'
  }
}
```

---

## Error Handling

- File upload: Show inline error for wrong file type, oversized file, or parse failure.
- Analysis: Show error state in Analysis tab if backend returns error. Include "Retry" button.
- Network errors: Show a toast notification for connection failures.
- Empty states: Every section should have a meaningful empty state (not just blank space).

---

## Future Enhancements (Out of Scope for v0.1)

- Replace mock analyzer with real AI/ML model (LLM-based analysis, statistical anomaly detection)
- Persistent storage (PostgreSQL or SQLite)
- User authentication
- Export analysis results to PDF
- Comparison view: compare two analysis runs side by side
- Webhook/API integration for automated uploads
- Collaborative annotations on issues
- Historical trend tracking across multiple analysis runs per project

---

## Acceptance Criteria

1. User can create, select, and delete projects in the sidebar.
2. User can upload a CSV or Excel file and see a preview of the first 20 rows with column types.
3. User can click "Run Analysis" and see a loading state while mock analysis runs.
4. Analysis tab displays all four sections: scorecard, anomaly breakdown, category quality, and issues list.
5. Charts render correctly using Recharts with appropriate colors and labels.
6. Issues list is sortable and filterable.
7. Mock data feels realistic and references actual column names from the uploaded file.
8. Backend runs with `uvicorn` and frontend runs with `npm run dev` with no additional configuration.
9. CORS is configured on the backend to allow frontend dev server requests.
10. USER can start both backend and frontend servers using npm start script that concurrently runs node and fastapi from package.json in root folder