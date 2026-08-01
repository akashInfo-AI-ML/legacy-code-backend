# Project ATLAS - Backend

FastAPI-based backend for analyzing legacy .NET applications with **AI-Enhanced Architecture Detection**.

## 🚀 What's New

### **AI-Powered Architecture Analysis**
- ✅ Analyzes **actual source code**, not just file names
- ✅ Identifies **current legacy architecture patterns**
- ✅ Recommends **modern architecture patterns**
- ✅ Detects 15+ architecture patterns with confidence scores
- ✅ Framework version detection (ASP.NET, Entity Framework)
- ✅ Anti-pattern and code smell detection
- ✅ Specific migration roadmaps

👉 **[Read Full Documentation](AI_ARCHITECTURE_ANALYSIS.md)**

---

## Setup & Run

### Prerequisites
- Python 3.8+
- pip
- Google Gemini API key (for AI analysis)

### Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure environment variables:
```bash
# Create .env file
cp .env.example .env

# Edit .env and add your Gemini API key
GEMINI_API_KEY=your-api-key-here
AI_ENABLED=True
```

3. Run the server:
```bash
python main.py
```

Server will start at `http://localhost:8000`

### API Endpoints

- **POST /upload** - Upload a .NET solution ZIP file
- **POST /scan/{project_id}** - Scan solution and extract code samples
- **GET /architecture/{project_id}** - Get architecture with detected patterns
- **POST /ai/analyze** - AI analysis with current + recommended architecture
- **GET /complete-analysis/{project_id}** - 🌟 **Get complete analysis** (all information in one call)
- **POST /impact** - Simulate impact of changes
- **GET /recommendations/{project_id}** - 🤖 **AI-powered** modernization recommendations
- **GET /projects** - List all analyzed projects

### Features

- 📁 **Legacy .NET Solution Analysis** - Scan and parse .NET Framework code
- 🔍 **Actual Code Extraction** - Extract real C# source code for analysis
- 🔗 **Dependency Graph Builder** - Build comprehensive dependency graphs
- 🎯 **Architecture Pattern Detection** - Identify 15+ patterns (MVC, Clean Architecture, etc.)
- 🤖 **AI-Powered Analysis** - Deep code understanding with Google Gemini
- 📊 **Current Architecture Detection** - Identify existing legacy patterns
- 🚀 **Modern Architecture Recommendations** - Suggest Clean Architecture, CQRS, etc.
- 💥 **Impact Analysis** - Simulate change impact on the system
- ⚠️ **Anti-Pattern Detection** - Find God Classes, circular dependencies, etc.
- 🎯 **AI-Generated Modernization Roadmap** - Personalized step-by-step migration plans
- ✨ **Smart Recommendations** - Quick wins, refactoring, and phased migration based on actual code

---

## Architecture Patterns Detected

### Legacy Patterns
- ASP.NET Web Forms
- Classic ASP.NET MVC
- Traditional N-Tier/3-Tier
- Table Module Pattern
- Active Record Pattern
- WCF Services

### Modern Patterns
- Clean Architecture
- Hexagonal Architecture
- CQRS
- Repository Pattern
- Dependency Injection
- Microservices Patterns
- Event-Driven Architecture

### Framework Detection
- Entity Framework (version detection)
- ASP.NET Identity
- Web API
- SignalR

---

## Quick Start Example

### Option 1: Get Everything in One Call (Recommended) 🌟

```bash
# 1. Upload legacy .NET solution
curl -X POST "http://localhost:8000/upload" \
  -F "file=@MyLegacyApp.zip"
# Returns: {"project_id": "uuid", ...}

# 2. Scan and extract code
curl -X POST "http://localhost:8000/scan/{project_id}"
# Returns: {"code_samples_extracted": 10, ...}

# 3. Get architecture with patterns
curl -X GET "http://localhost:8000/architecture/{project_id}"

# 4. Get COMPLETE analysis (everything in one response!)
curl -X GET "http://localhost:8000/complete-analysis/{project_id}"
# Returns: {
#   "current_architecture": {...},
#   "recommended_architecture": {...},
#   "business_capabilities": [...],
#   "quick_wins": [...],
#   "refactoring": [...],
#   "modernization_path": [...],
#   "effort_estimate": {...},
#   "migration_roadmap": {...},
#   "anti_patterns": [...],
#   "technical_debt": {...},
#   "summary": "..."
# }
```

### Option 2: Individual Endpoints

```bash
# 1. Upload legacy .NET solution
curl -X POST "http://localhost:8000/upload" \
  -F "file=@MyLegacyApp.zip"
# Returns: {"project_id": "uuid", ...}

# 2. Scan and extract code
curl -X POST "http://localhost:8000/scan/{project_id}"
# Returns: {"code_samples_extracted": 10, ...}

# 3. Get architecture with patterns
curl -X GET "http://localhost:8000/architecture/{project_id}"
# Returns: {
#   "detected_patterns": [{
#     "name": "ASP.NET MVC",
#     "confidence": 0.95
#   }],
#   ...
# }

# 4. AI analysis with recommendations
curl -X POST "http://localhost:8000/ai/analyze" \
  -H "Content-Type: application/json" \
  -d '{"project_id": "uuid", "context": "E-commerce app"}'
# Returns: {
#   "current_architecture": {...},
#   "recommended_architecture": {...},
#   ...
# }

# 5. Get AI-powered modernization recommendations
curl -X GET "http://localhost:8000/recommendations/{project_id}"
# Returns: {
#   "quick_wins": [...],
#   "refactoring": [...],
#   "modernization_path": [...]
# }
```

---

## AI-Powered Recommendations

The `/recommendations/{project_id}` endpoint now generates **personalized, AI-powered recommendations** based on your actual code!

### What You Get

**Quick Wins** - Low effort, high impact improvements (1-4 weeks)
```json
{
  "id": "qw1",
  "title": "Add Dependency Injection Container",
  "effort": "low",
  "impact": "high",
  "priority": "high",
  "description": "Replace direct instantiation with DI container...",
  "benefits": [
    "Easier unit testing",
    "Better separation of concerns"
  ],
  "steps": [
    "Add DI container package",
    "Register services in Startup",
    "Refactor constructors"
  ],
  "estimated_hours": 60,
  "risk": "low"
}
```

**Refactoring** - Medium to high effort improvements (4-12 weeks)
```json
{
  "id": "ref1",
  "title": "Extract Domain Layer",
  "effort": "high",
  "impact": "very_high",
  "priority": "high",
  "description": "Create a separate domain layer with business entities...",
  "estimated_weeks": 8,
  "dependencies": ["qw2"],
  "risk": "medium"
}
```

**Modernization Path** - Phased migration plan
```json
{
  "phase": 1,
  "title": "Foundation & Quick Wins",
  "duration_weeks": 4,
  "description": "Establish foundation for modernization...",
  "items": ["qw1", "qw2", "qw3"],
  "deliverables": [
    "DI container implemented",
    "EF Core migration completed"
  ],
  "success_criteria": [
    "All services use dependency injection",
    "Zero critical code warnings"
  ]
}
```

### How It Works

1. **Analyzes your actual code** - Not generic recommendations
2. **Based on detected patterns** - Knows your current architecture
3. **Considers technical debt** - Prioritizes based on anti-patterns found
4. **Realistic estimates** - Hours for quick wins, weeks for refactoring
5. **Dependency tracking** - Shows what to do first
6. **Phased approach** - Breaks migration into manageable phases

---

## Response Example

### AI Analysis Response

```json
{
  "current_architecture": {
    "pattern": "Traditional N-Tier Layered Architecture",
    "framework_version": ".NET Framework 4.7.2",
    "issues": [
      "Tight coupling between layers",
      "No dependency injection"
    ],
    "coupling": "high"
  },
  "recommended_architecture": {
    "pattern": "Clean Architecture with CQRS",
    "framework": ".NET 8 / ASP.NET Core",
    "benefits": [
      "Testable in isolation",
      "Independent of frameworks"
    ],
    "migration_steps": [
      "Extract domain entities",
      "Create application layer",
      "Implement repositories",
      "Add dependency injection"
    ]
  },
  "anti_patterns": [
    {
      "name": "God Class",
      "severity": "high",
      "description": "UserService has 25 methods"
    }
  ],
  "modernization_opportunities": [
    {
      "opportunity": "Migrate to .NET 8",
      "priority": "high",
      "effort": "8-12 weeks"
    }
  ]
}
```

---

## 🌟 Complete Analysis Endpoint

The `/complete-analysis/{project_id}` endpoint is your **one-stop solution** for getting all analysis results in a single API call.

### What You Get

This endpoint automatically runs all analyses if not already done and returns:

✅ **Current Architecture** - Detected legacy architecture pattern  
✅ **Recommended Architecture** - Modern architecture suggestion  
✅ **Architecture Graph** - Nodes, edges, layers, and metrics  
✅ **Detected Patterns** - All patterns found with confidence scores  
✅ **Business Capabilities** - Business functions identified  
✅ **Modules** - System modules and components  
✅ **Anti-Patterns** - Code smells and architectural issues  
✅ **Technical Debt** - Areas needing improvement  
✅ **Quick Wins** - Low effort, high impact improvements  
✅ **Refactoring Tasks** - Medium to high effort improvements  
✅ **Modernization Path** - Phased migration plan  
✅ **Effort Estimate** - Story points, time, and cost estimates  
✅ **Migration Roadmap** - Complete migration strategy  
✅ **Summary** - Executive summary  

### Example Response

```json
{
  "project_id": "uuid",
  "project_info": {
    "filename": "MyLegacyApp.zip",
    "files_count": 150,
    "classes_count": 85
  },
  "current_architecture": {
    "pattern": "Traditional N-Tier Layered Architecture",
    "framework_version": ".NET Framework 4.7.2",
    "layers": ["Presentation", "Business Logic", "Data Access"],
    "issues": ["Tight coupling", "No DI"],
    "coupling": "high"
  },
  "recommended_architecture": {
    "pattern": "Clean Architecture with CQRS",
    "framework": ".NET 8 / ASP.NET Core",
    "migration_steps": [
      "Extract domain entities",
      "Create application layer",
      "Implement repositories",
      "Add dependency injection"
    ]
  },
  "detected_patterns": [
    {
      "name": "ASP.NET MVC",
      "confidence": 0.95,
      "evidence": ["Found 15 controllers", "Found 23 views"]
    }
  ],
  "business_capabilities": [...],
  "anti_patterns": [
    {
      "name": "God Class",
      "severity": "high",
      "description": "UserService has 25 methods"
    }
  ],
  "technical_debt": {
    "level": "high",
    "areas": ["Tight coupling", "No tests", "SQL in business logic"]
  },
  "quick_wins": [
    {
      "title": "Add Dependency Injection",
      "effort": "low",
      "impact": "high",
      "estimated_hours": 60
    }
  ],
  "modernization_path": [
    {
      "phase": 1,
      "title": "Foundation & Quick Wins",
      "duration_weeks": 4,
      "deliverables": ["DI implemented", "Tests added"]
    }
  ],
  "effort_estimate": {
    "time_estimates": {
      "total_weeks": 24,
      "total_months": 6
    },
    "cost_estimates": {
      "development_cost": 240000,
      "total_cost": 300000
    }
  },
  "migration_roadmap": {
    "strategy": {...},
    "modernization_steps": [...],
    "timeline": {...}
  },
  "summary": "Legacy N-Tier application. Recommended migration to Clean Architecture on .NET 8.",
  "analysis_complete": true
}
```

### Benefits

**Before (Multiple Calls):**
```bash
# Call 5+ endpoints separately
/architecture/{id}
/ai/analyze
/recommendations/{id}
/effort-estimate/{id}
/migration-roadmap/{id}
```

**After (Single Call):**
```bash
# One endpoint, everything included
/complete-analysis/{id}
```

✅ **Faster** - Single HTTP request  
✅ **Simpler** - No need to orchestrate multiple calls  
✅ **Complete** - Automatically runs missing analyses  
✅ **Consistent** - All data from same analysis run  
✅ **Efficient** - Reuses cached results when available  

### When to Use

- **Frontend dashboards** - Load everything at once
- **Reports** - Generate comprehensive analysis reports
- **Initial assessment** - Get complete picture quickly
- **Automation** - Simplify integration with CI/CD

---

## Documentation

- **API Documentation** - http://localhost:8000/docs (Swagger UI)
- **OpenAPI Spec** - http://localhost:8000/openapi.json

---

## Technology Stack

- **FastAPI** - Modern Python web framework
- **Google Gemini** - AI for code analysis
- **NetworkX** - Dependency graph analysis
- **Pydantic** - Data validation
- **Python 3.8+** - Runtime environment

---

## Project Structure

```
backend/
├── main.py                    # FastAPI application
├── models.py                  # Pydantic models
├── requirements.txt           # Python dependencies
├── services/
│   ├── scanner.py            # Code scanner + code extraction
│   ├── graph_builder.py      # Dependency graph + pattern integration
│   ├── ai_analyzer.py        # AI analysis with code samples
│   ├── architecture_detector.py  # NEW: Pattern detection engine
│   ├── impact_analyzer.py    # Impact analysis
│   ├── business_rules_extractor.py  # Business rules extraction
│   ├── effort_estimator.py   # Effort estimation
│   ├── migration_roadmap.py  # Migration roadmap generation
│   └── ...
└── uploads/                   # Uploaded solutions
```

