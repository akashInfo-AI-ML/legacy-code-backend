from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import os
import uuid
from datetime import datetime
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from models import (
    UploadResponse, ArchitectureResponse, AnalysisRequest, 
    ImpactAnalysisRequest, HealthScoreResponse, RecommendationsResponse,
    BusinessRulesResponse, EffortEstimateResponse, MigrationRoadmapResponse
)
from services.scanner import RoslynScanner
from services.graph_builder import DependencyGraphBuilder
from services.ai_analyzer import AIAnalyzer
from services.impact_analyzer import ImpactAnalyzer
from services.health_score import HealthScoreCalculator
from services.business_rules_extractor import BusinessRulesExtractor
from services.effort_estimator import EffortEstimator
from services.migration_roadmap import MigrationRoadmapGenerator

# Configuration from environment
APP_NAME = os.getenv("APP_NAME", "Project ATLAS API")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
DEBUG = os.getenv("DEBUG", "True").lower() == "true"
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
MAX_UPLOAD_SIZE = int(os.getenv("MAX_UPLOAD_SIZE", "104857600"))  # 100MB default

app = FastAPI(
    title=APP_NAME, 
    version=APP_VERSION,
    description="AI-powered platform to analyze legacy ASP.NET/.NET Framework applications"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
scanner = RoslynScanner()
graph_builder = DependencyGraphBuilder()
ai_analyzer = AIAnalyzer()
impact_analyzer = ImpactAnalyzer()
health_calculator = HealthScoreCalculator()
business_rules_extractor = BusinessRulesExtractor()
effort_estimator = EffortEstimator()
migration_roadmap_generator = MigrationRoadmapGenerator()

# Storage for POC (in production, use proper database)
projects_db = {}
os.makedirs(UPLOAD_DIR, exist_ok=True)


@app.get("/")
def read_root():
    return {
        "message": APP_NAME,
        "version": APP_VERSION,
        "status": "running",
        "ai_enabled": os.getenv("AI_ENABLED", "True").lower() == "true"
    }


@app.post("/upload", response_model=UploadResponse)
async def upload_solution(file: UploadFile = File(...)):
    """Upload a .NET solution file or ZIP"""
    try:
        # Validate file size
        content = await file.read()
        if len(content) > MAX_UPLOAD_SIZE:
            raise HTTPException(status_code=400, detail=f"File too large. Max size: {MAX_UPLOAD_SIZE} bytes")
        
        # Validate file type
        supported_extensions = ['.zip', '.sln', '.cs']
        if not any(file.filename.endswith(ext) for ext in supported_extensions):
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file type. Supported: {', '.join(supported_extensions)}"
            )
        
        project_id = str(uuid.uuid4())
        file_path = os.path.join(UPLOAD_DIR, f"{project_id}_{file.filename}")
        
        # Save file
        with open(file_path, "wb") as f:
            f.write(content)
        
        projects_db[project_id] = {
            "id": project_id,
            "filename": file.filename,
            "upload_path": file_path,
            "created_at": datetime.now().isoformat(),
            "status": "uploaded",
            "file_size": len(content),
            "analysis": None
        }
        
        return UploadResponse(
            project_id=project_id,
            filename=file.filename,
            message=f"Solution uploaded successfully. Size: {len(content)} bytes"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Upload failed: {str(e)}")


@app.post("/scan/{project_id}")
def scan_solution(project_id: str):
    """Scan uploaded solution"""
    try:
        if project_id not in projects_db:
            raise HTTPException(status_code=404, detail="Project not found")
        
        project = projects_db[project_id]
        file_path = project["upload_path"]
        
        # Real scanning using enhanced scanner
        print(f"Scanning: {file_path}")
        scan_results = scanner.scan(file_path)
        
        project["status"] = "scanned"
        project["scan_results"] = scan_results
        
        return {
            "project_id": project_id,
            "status": "scanned",
            "files_found": scan_results.get("total_files", 0),
            "classes": scan_results.get("total_classes", 0),
            "dependencies": len(scan_results.get("dependencies", [])),
            "message": "Solution scanned successfully"
        }
    except Exception as e:
        print(f"Scan error: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Scan failed: {str(e)}")


@app.get("/architecture/{project_id}", response_model=ArchitectureResponse)
def get_architecture(project_id: str):
    """Get architecture and dependency graph"""
    try:
        if project_id not in projects_db:
            raise HTTPException(status_code=404, detail="Project not found")
        
        project = projects_db[project_id]
        
        if not project.get("scan_results"):
            raise HTTPException(status_code=400, detail="Project not scanned yet")
        
        # Build dependency graph
        graph_data = graph_builder.build_graph(project["scan_results"])
        
        project["architecture"] = graph_data
        
        return ArchitectureResponse(
            project_id=project_id,
            nodes=graph_data.get("nodes", []),
            edges=graph_data.get("edges", []),
            layers=graph_data.get("layers", [])
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/ai/analyze")
def ai_analyze(request: AnalysisRequest):
    """Extract business capabilities using AI"""
    try:
        if request.project_id not in projects_db:
            raise HTTPException(status_code=404, detail="Project not found")
        
        project = projects_db[request.project_id]
        
        if not project.get("architecture"):
            raise HTTPException(status_code=400, detail="Architecture not analyzed yet")
        
        # AI analysis
        analysis = ai_analyzer.analyze(
            architecture=project["architecture"],
            context=request.context
        )
        
        project["ai_analysis"] = analysis
        
        return {
            "project_id": request.project_id,
            "business_capabilities": analysis.get("capabilities", []),
            "modules": analysis.get("modules", []),
            "summary": analysis.get("summary", "")
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/impact")
def impact_analysis(request: ImpactAnalysisRequest):
    """Simulate impact of changes"""
    try:
        if request.project_id not in projects_db:
            raise HTTPException(status_code=404, detail="Project not found")
        
        project = projects_db[request.project_id]
        
        if not project.get("architecture"):
            raise HTTPException(status_code=400, detail="Architecture not analyzed yet")
        
        # Impact analysis
        impact = impact_analyzer.analyze(
            architecture=project["architecture"],
            change_scope=request.change_scope,
            affected_modules=request.affected_modules
        )
        
        project["impact_analysis"] = impact
        
        return {
            "project_id": request.project_id,
            "affected_services": impact.get("affected_services", []),
            "risk_level": impact.get("risk_level", "medium"),
            "dependencies": impact.get("dependencies", []),
            "estimated_effort": impact.get("estimated_effort", "medium")
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/health/{project_id}", response_model=HealthScoreResponse)
def get_health_score(project_id: str):
    """Get codebase health score"""
    try:
        if project_id not in projects_db:
            raise HTTPException(status_code=404, detail="Project not found")
        
        project = projects_db[project_id]
        
        if not project.get("architecture"):
            raise HTTPException(status_code=400, detail="Architecture not analyzed yet")
        
        # Calculate health score
        health = health_calculator.calculate(project["architecture"])
        
        project["health_score"] = health
        
        return HealthScoreResponse(
            project_id=project_id,
            overall_score=health.get("overall_score", 50),
            architecture_score=health.get("architecture_score", 50),
            complexity_score=health.get("complexity_score", 50),
            maintainability_score=health.get("maintainability_score", 50),
            issues=health.get("issues", [])
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/recommendations/{project_id}", response_model=RecommendationsResponse)
def get_recommendations(project_id: str):
    """Get modernization recommendations"""
    try:
        if project_id not in projects_db:
            raise HTTPException(status_code=404, detail="Project not found")
        
        project = projects_db[project_id]
        
        if not project.get("architecture"):
            raise HTTPException(status_code=400, detail="Architecture not analyzed yet")
        
        # Generate recommendations
        recommendations = {
            "quick_wins": [
                {
                    "id": "qw1",
                    "title": "Migrate to Entity Framework Core",
                    "effort": "medium",
                    "impact": "high",
                    "description": "Move from legacy EF to EF Core for better performance"
                }
            ],
            "refactoring": [
                {
                    "id": "ref1",
                    "title": "Extract Microservices",
                    "effort": "high",
                    "impact": "very_high",
                    "description": "Break monolith into independent services"
                }
            ],
            "modernization_path": [
                {
                    "phase": 1,
                    "title": "Assessment & Quick Wins",
                    "duration": "4 weeks",
                    "items": ["qw1"]
                },
                {
                    "phase": 2,
                    "title": "Core Migration",
                    "duration": "12 weeks",
                    "items": ["ref1"]
                }
            ]
        }
        
        project["recommendations"] = recommendations
        
        return RecommendationsResponse(
            project_id=project_id,
            quick_wins=recommendations.get("quick_wins", []),
            refactoring=recommendations.get("refactoring", []),
            modernization_path=recommendations.get("modernization_path", [])
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


        raise HTTPException(status_code=400, detail=str(e))


@app.get("/business-rules/{project_id}", response_model=BusinessRulesResponse)
def get_business_rules(project_id: str):
    """Extract business rules from code"""
    try:
        if project_id not in projects_db:
            raise HTTPException(status_code=404, detail="Project not found")
        
        project = projects_db[project_id]
        
        if not project.get("scan_results"):
            raise HTTPException(status_code=400, detail="Project not scanned yet")
        
        if not project.get("architecture"):
            raise HTTPException(status_code=400, detail="Architecture not analyzed yet")
        
        # Extract business rules
        business_rules = business_rules_extractor.extract(
            scan_results=project["scan_results"],
            architecture=project["architecture"]
        )
        
        project["business_rules"] = business_rules
        
        return BusinessRulesResponse(
            project_id=project_id,
            business_rules=business_rules.get("business_rules", []),
            summary=business_rules.get("summary", {}),
            rule_conflicts=business_rules.get("rule_conflicts", []),
            externalization_candidates=business_rules.get("externalization_candidates", [])
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/effort-estimate/{project_id}", response_model=EffortEstimateResponse)
def get_effort_estimate(project_id: str):
    """Get effort estimation for migration"""
    try:
        if project_id not in projects_db:
            raise HTTPException(status_code=404, detail="Project not found")
        
        project = projects_db[project_id]
        
        if not project.get("scan_results"):
            raise HTTPException(status_code=400, detail="Project not scanned yet")
        
        if not project.get("architecture"):
            raise HTTPException(status_code=400, detail="Architecture not analyzed yet")
        
        if not project.get("health_score"):
            # Calculate health score if not already done
            health = health_calculator.calculate(project["architecture"])
            project["health_score"] = health
        
        # Calculate effort estimate
        effort_estimate = effort_estimator.estimate(
            scan_results=project["scan_results"],
            architecture=project["architecture"],
            health_score=project["health_score"],
            ai_analysis=project.get("ai_analysis")
        )
        
        project["effort_estimate"] = effort_estimate
        
        return EffortEstimateResponse(
            project_id=project_id,
            story_points=effort_estimate.get("story_points", {}),
            time_estimates=effort_estimate.get("time_estimates", {}),
            cost_estimates=effort_estimate.get("cost_estimates", {}),
            risks=effort_estimate.get("risks", []),
            phase_breakdown=effort_estimate.get("phase_breakdown", []),
            confidence_level=effort_estimate.get("confidence_level", "medium")
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/migration-roadmap/{project_id}", response_model=MigrationRoadmapResponse)
def get_migration_roadmap(project_id: str):
    """Get detailed migration roadmap"""
    try:
        if project_id not in projects_db:
            raise HTTPException(status_code=404, detail="Project not found")
        
        project = projects_db[project_id]
        
        if not project.get("architecture"):
            raise HTTPException(status_code=400, detail="Architecture not analyzed yet")
        
        if not project.get("health_score"):
            health = health_calculator.calculate(project["architecture"])
            project["health_score"] = health
        
        if not project.get("business_rules"):
            business_rules = business_rules_extractor.extract(
                scan_results=project["scan_results"],
                architecture=project["architecture"]
            )
            project["business_rules"] = business_rules
        
        if not project.get("effort_estimate"):
            effort_estimate = effort_estimator.estimate(
                scan_results=project["scan_results"],
                architecture=project["architecture"],
                health_score=project["health_score"],
                ai_analysis=project.get("ai_analysis")
            )
            project["effort_estimate"] = effort_estimate
        
        # Generate migration roadmap
        roadmap = migration_roadmap_generator.generate(
            architecture=project["architecture"],
            health_score=project["health_score"],
            business_rules=project["business_rules"],
            effort_estimate=project["effort_estimate"],
            ai_analysis=project.get("ai_analysis")
        )
        
        project["migration_roadmap"] = roadmap
        
        return MigrationRoadmapResponse(
            project_id=project_id,
            strategy=roadmap.get("strategy", {}),
            modernization_steps=roadmap.get("modernization_steps", []),
            technology_stack=roadmap.get("technology_stack", {}),
            parallel_run_strategy=roadmap.get("parallel_run_strategy", {}),
            rollback_plan=roadmap.get("rollback_plan", {}),
            success_metrics=roadmap.get("success_metrics", {}),
            timeline=roadmap.get("timeline", {})
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/projects")
def list_projects():
    """List all projects"""
    return {
        "projects": [
            {
                "id": p["id"],
                "filename": p["filename"],
                "status": p["status"],
                "created_at": p["created_at"]
            }
            for p in projects_db.values()
        ]
    }


if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    
    print(f"Starting {APP_NAME} v{APP_VERSION}")
    print(f"Server running at http://{host}:{port}")
    print(f"AI Analysis: {'Enabled' if os.getenv('AI_ENABLED', 'True').lower() == 'true' else 'Disabled'}")
    print(f"OpenAI API Key: {'Configured' if os.getenv('OPENAI_API_KEY') and os.getenv('OPENAI_API_KEY') != 'your-openai-api-key-here' else 'Not Configured (using mock data)'}")
    
    # Disable auto-reload to prevent server restart when files are uploaded
    uvicorn.run("main:app", host=host, port=port, reload=False)
