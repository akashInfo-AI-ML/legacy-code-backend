# Project ATLAS - Backend

FastAPI-based backend for analyzing legacy .NET applications.

## Setup & Run

### Prerequisites
- Python 3.8+
- pip

### Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the server:
```bash
python main.py
```

Server will start at `http://localhost:8000`

### API Endpoints

- **POST /upload** - Upload a .NET solution file
- **POST /scan/{project_id}** - Scan the uploaded solution
- **GET /architecture/{project_id}** - Get architecture and dependency graph
- **POST /ai/analyze** - Extract business capabilities using AI
- **POST /impact** - Simulate impact of changes
- **GET /health/{project_id}** - Get codebase health score
- **GET /recommendations/{project_id}** - Get modernization recommendations
- **GET /projects** - List all analyzed projects

### Features

- 📁 **Legacy .NET Solution Analysis** - Scan and parse .NET Framework code
- 🔗 **Dependency Graph Builder** - Build comprehensive dependency graphs
- 🤖 **AI-Powered Analysis** - Extract business capabilities and patterns
- 💥 **Impact Analysis** - Simulate change impact on the system
- 📊 **Health Scoring** - Calculate codebase health metrics
- 🎯 **Modernization Recommendations** - Suggest refactoring and migration strategies

