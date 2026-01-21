# CRM Automation System

A full-stack portfolio demo showcasing multi-platform CRM automation with mock APIs, workflow engine, and React dashboard.

## Features

- **Multi-Platform CRM Integration**: Mock integrations with Zoho CRM and GoHighLevel
- **Workflow Automation Engine**: Event-driven workflows with triggers, conditions, and actions
- **Bidirectional Data Sync**: Sync leads between platforms with conflict resolution
- **Modern React Dashboard**: Real-time metrics, charts, and activity feeds
- **RESTful API**: FastAPI backend with comprehensive endpoints

## Tech Stack

### Backend
- Python 3.11+
- FastAPI
- SQLAlchemy + SQLite
- Pydantic

### Frontend
- React 18
- Tailwind CSS
- React Query (TanStack Query)
- Recharts
- React Router

## Project Structure

```
crm-automation-system/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entry
│   │   ├── database.py          # SQLite setup
│   │   ├── models/              # Data models
│   │   ├── mock_apis/           # Mock CRM APIs
│   │   ├── workflows/           # Workflow engine
│   │   ├── sync/                # Sync pipeline
│   │   └── routers/             # API endpoints
│   ├── requirements.txt
│   └── seed_data.py             # Demo data generator
├── frontend/
│   ├── src/
│   │   ├── components/          # React components
│   │   ├── pages/               # Page components
│   │   ├── api/                 # API client
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- npm or yarn

### Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Seed demo data (optional)
python seed_data.py

# Start the server
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

### Frontend Setup

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The dashboard will be available at `http://localhost:5173`

## API Documentation

Once the backend is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Key Endpoints

#### Leads
- `GET /api/leads` - List all leads
- `POST /api/leads` - Create a new lead
- `PUT /api/leads/{id}` - Update a lead
- `POST /api/leads/{id}/score` - Calculate lead score

#### Workflows
- `GET /api/workflows` - List workflows
- `POST /api/workflows` - Create workflow
- `PUT /api/workflows/{id}/toggle` - Toggle active status
- `POST /api/workflows/{id}/execute` - Manually execute

#### Sync
- `POST /api/sync/run` - Run sync operation
- `POST /api/sync/bidirectional` - Bidirectional sync
- `GET /api/sync/logs` - Get sync history
- `GET /api/sync/status` - Current sync status

#### Dashboard
- `GET /api/dashboard/metrics` - Key metrics
- `GET /api/dashboard/pipeline` - Pipeline data
- `GET /api/dashboard/activity` - Recent activity

## Workflow Engine

The workflow engine supports:

### Trigger Types
- `lead_created` - When a new lead is created
- `lead_updated` - When a lead is modified
- `score_threshold` - When score crosses a threshold
- `status_changed` - When lead status changes
- `time_based` - For stale lead detection

### Actions
- `update_status` - Change lead status
- `update_score` - Modify lead score
- `assign_owner` - Assign lead to owner
- `add_tag` / `remove_tag` - Manage tags
- `send_email` - Send templated email
- `sync_to_platform` - Push to CRM
- `create_task` - Create follow-up task
- `notify` - Send internal notification

### Default Workflows
1. **Lead Scoring** - Auto-score based on profile
2. **New Lead Welcome** - Send welcome email
3. **Hot Lead Alert** - Notify when score > 80
4. **Qualified Lead Processing** - Process qualified leads
5. **Stale Lead Reactivation** - Re-engage inactive leads

## Sync Pipeline

Features:
- Bidirectional sync between platforms
- Conflict resolution strategies:
  - Last Write Wins
  - Source Wins
  - Target Wins
  - Merge
  - Manual Review
- Retry logic with exponential backoff
- Detailed sync logging

## Dashboard

The dashboard provides:
- Key metrics (total leads, conversion rate, hot leads)
- Sales pipeline visualization
- Conversion funnel chart
- Leads by source pie chart
- Score distribution histogram
- Real-time activity feed
- Sync status and controls

## Portfolio Highlights

This project demonstrates:
- **API Design**: RESTful endpoints with FastAPI
- **System Integration**: Multi-platform data orchestration
- **Automation Logic**: Event-driven workflow engine
- **Data Consistency**: Sync pipelines with conflict resolution
- **Modern Frontend**: React + Tailwind dashboard
- **Full-Stack Skills**: Python backend + JavaScript frontend

## License

MIT
