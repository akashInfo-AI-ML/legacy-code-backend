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
    ImpactAnalysisRequest, RecommendationsResponse,
    BusinessRulesResponse, EffortEstimateResponse, MigrationRoadmapResponse,
    CompleteAnalysisResponse
)
from services.scanner import RoslynScanner
from services.graph_builder import DependencyGraphBuilder
from services.ai_analyzer import AIAnalyzer
from services.impact_analyzer import ImpactAnalyzer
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
    """Scan uploaded solution and extract code samples"""
    try:
        if project_id not in projects_db:
            raise HTTPException(status_code=404, detail="Project not found")
        
        project = projects_db[project_id]
        file_path = project["upload_path"]
        
        # Real scanning using enhanced scanner
        print(f"Scanning: {file_path}")
        scan_results = scanner.scan(file_path)
        
        # Extract code samples for AI analysis
        print(f"Extracting code samples for AI analysis...")
        
        # Determine directory to scan for code samples
        if file_path.endswith('.zip'):
            extract_dir = file_path.replace('.zip', '_extracted')
        elif file_path.endswith('.sln'):
            extract_dir = os.path.dirname(file_path)
        else:
            extract_dir = file_path if os.path.isdir(file_path) else os.path.dirname(file_path)
        
        code_samples = scanner.extract_code_samples(extract_dir, max_samples=10)
        print(f"✅ Extracted {len(code_samples)} code samples")
        
        project["status"] = "scanned"
        project["scan_results"] = scan_results
        project["code_samples"] = code_samples  # Store for AI analysis
        
        return {
            "project_id": project_id,
            "status": "scanned",
            "files_found": scan_results.get("total_files", 0),
            "classes": scan_results.get("total_classes", 0),
            "dependencies": len(scan_results.get("dependencies", [])),
            "code_samples_extracted": len(code_samples),
            "message": "Solution scanned successfully with code samples extracted for AI analysis"
        }
    except Exception as e:
        print(f"Scan error: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Scan failed: {str(e)}")


@app.get("/architecture/{project_id}", response_model=ArchitectureResponse)
def get_architecture(project_id: str):
    """Get architecture and dependency graph with detected patterns"""
    try:
        if project_id not in projects_db:
            raise HTTPException(status_code=404, detail="Project not found")
        
        project = projects_db[project_id]
        
        if not project.get("scan_results"):
            raise HTTPException(status_code=400, detail="Project not scanned yet")
        
        # Build dependency graph (includes pattern detection)
        graph_data = graph_builder.build_graph(project["scan_results"])
        
        project["architecture"] = graph_data
        
        # Extract architecture patterns for response
        arch_patterns = graph_data.get("architecture_patterns", {})
        
        return ArchitectureResponse(
            project_id=project_id,
            nodes=graph_data.get("nodes", []),
            edges=graph_data.get("edges", []),
            layers=graph_data.get("layers", []),
            # Include additional architecture insights
            **{
                "detected_patterns": arch_patterns.get("detected_patterns", []),
                "architectural_style": arch_patterns.get("architectural_style", "Unknown"),
                "framework_versions": arch_patterns.get("framework_versions", {}),
                "modernization_signals": arch_patterns.get("modernization_signals", {})
            }
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/ai/analyze")
def ai_analyze(request: AnalysisRequest):
    """Extract business capabilities and architecture analysis using AI with actual code"""
    try:
        if request.project_id not in projects_db:
            raise HTTPException(status_code=404, detail="Project not found")
        
        project = projects_db[request.project_id]
        
        if not project.get("architecture"):
            raise HTTPException(status_code=400, detail="Architecture not analyzed yet")
        
        # Get code samples if available
        code_samples = project.get("code_samples", [])
        
        print(f"🔍 Starting AI analysis...")
        print(f"   Architecture nodes: {len(project['architecture'].get('nodes', []))}")
        print(f"   Code samples: {len(code_samples)}")
        
        # AI analysis with actual code samples
        analysis = ai_analyzer.analyze(
            architecture=project["architecture"],
            context=request.context,
            code_samples=code_samples  # Pass actual code to AI
        )
        
        project["ai_analysis"] = analysis
        
        # Return comprehensive analysis including current and recommended architecture
        return {
            "project_id": request.project_id,
            "current_architecture": analysis.get("current_architecture", {}),
            "recommended_architecture": analysis.get("recommended_architecture", {}),
            "business_capabilities": analysis.get("capabilities", []),
            "modules": analysis.get("modules", []),
            "patterns_detected": analysis.get("patterns_detected", []),
            "anti_patterns": analysis.get("anti_patterns", []),
            "technical_debt": analysis.get("technical_debt", {}),
            "modernization_opportunities": analysis.get("modernization_opportunities", []),
            "summary": analysis.get("summary", "")
        }
    except Exception as e:
        print(f"❌ AI Analysis error: {str(e)}")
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
        
        # Get additional context for AI analysis
        code_samples = project.get("code_samples", [])
        ai_analysis = project.get("ai_analysis")
        
        # Impact analysis with AI
        impact = impact_analyzer.analyze(
            architecture=project["architecture"],
            change_scope=request.change_scope,
            affected_modules=request.affected_modules,
            ai_analysis=ai_analysis,
            code_samples=code_samples
        )
        
        project["impact_analysis"] = impact
        
        return {
            "project_id": request.project_id,
            "affected_services": impact.get("affected_services", []),
            "risk_level": impact.get("risk_level", "medium"),
            "risk_assessment": impact.get("risk_assessment", {}),
            "dependencies": impact.get("dependencies", []),
            "dependency_chain": impact.get("dependency_chain", []),
            "estimated_effort": impact.get("estimated_effort", "medium"),
            "testing_scope": impact.get("testing_scope", {}),
            "recommendations": impact.get("recommendations", []),
            "rollback_strategy": impact.get("rollback_strategy", {}),
            "deployment_strategy": impact.get("deployment_strategy", {})
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/recommendations/{project_id}", response_model=RecommendationsResponse)
def get_recommendations(project_id: str):
    """Get AI-powered modernization recommendations based on actual code analysis"""
    try:
        if project_id not in projects_db:
            raise HTTPException(status_code=404, detail="Project not found")
        
        project = projects_db[project_id]
        
        if not project.get("architecture"):
            raise HTTPException(status_code=400, detail="Architecture not analyzed yet. Please run /architecture/{project_id} first")
        
        print(f"🎯 Generating AI-powered recommendations for project {project_id}...")
        
        # Get AI analysis if available (for better recommendations)
        ai_analysis = project.get("ai_analysis")
        code_samples = project.get("code_samples", [])
        
        # Generate AI-powered recommendations
        recommendations = ai_analyzer.generate_recommendations(
            architecture=project["architecture"],
            ai_analysis=ai_analysis,
            code_samples=code_samples
        )
        
        print(f"✅ Generated {len(recommendations.get('quick_wins', []))} quick wins")
        print(f"✅ Generated {len(recommendations.get('refactoring', []))} refactoring recommendations")
        print(f"✅ Generated {len(recommendations.get('modernization_path', []))} phases")
        
        project["recommendations"] = recommendations
        
        return RecommendationsResponse(
            project_id=project_id,
            quick_wins=recommendations.get("quick_wins", []),
            refactoring=recommendations.get("refactoring", []),
            modernization_path=recommendations.get("modernization_path", [])
        )
    except Exception as e:
        print(f"❌ Recommendations error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/complete-analysis/{project_id}", response_model=CompleteAnalysisResponse)
def get_complete_analysis(project_id: str):
    """
    Get complete analysis report with all information in one response:
    - Current and recommended architecture
    - AI analysis (capabilities, patterns, anti-patterns)
    - Recommendations (quick wins, refactoring, migration path)
    - Effort estimation
    - Impact analysis
    - Migration roadmap
    """
    try:
        if project_id not in projects_db:
            raise HTTPException(status_code=404, detail="Project not found")
        
        project = projects_db[project_id]
        
        print(f"📊 Generating complete analysis for project {project_id}...")
        
        # Ensure architecture is analyzed
        if not project.get("architecture"):
            raise HTTPException(
                status_code=400, 
                detail="Architecture not analyzed yet. Please run POST /scan/{project_id} and GET /architecture/{project_id} first"
            )
        
        # Get or generate AI analysis
        ai_analysis = project.get("ai_analysis")
        if not ai_analysis:
            print("🤖 Running AI analysis...")
            code_samples = project.get("code_samples", [])
            ai_analysis = ai_analyzer.analyze(
                architecture=project["architecture"],
                context=None,
                code_samples=code_samples
            )
            project["ai_analysis"] = ai_analysis
        
        # Get or generate recommendations
        recommendations = project.get("recommendations")
        if not recommendations:
            print("💡 Generating recommendations...")
            code_samples = project.get("code_samples", [])
            recommendations = ai_analyzer.generate_recommendations(
                architecture=project["architecture"],
                ai_analysis=ai_analysis,
                code_samples=code_samples
            )
            project["recommendations"] = recommendations
        
        # Get or generate effort estimate
        effort_estimate = project.get("effort_estimate")
        if not effort_estimate:
            print("⏱️ Calculating effort estimate...")
            effort_estimate = effort_estimator.estimate(
                scan_results=project["scan_results"],
                architecture=project["architecture"],
                ai_analysis=ai_analysis
            )
            project["effort_estimate"] = effort_estimate
        
        # Get or generate migration roadmap
        migration_roadmap = project.get("migration_roadmap")
        if not migration_roadmap:
            print("🗺️ Generating migration roadmap...")
            business_rules = project.get("business_rules")
            if not business_rules:
                code_samples = project.get("code_samples", [])
                business_rules = business_rules_extractor.extract(
                    scan_results=project["scan_results"],
                    architecture=project["architecture"],
                    code_samples=code_samples
                )
                project["business_rules"] = business_rules
            
            migration_roadmap = migration_roadmap_generator.generate(
                architecture=project["architecture"],
                ai_analysis=ai_analysis,
                business_rules=business_rules,
                effort_estimate=effort_estimate
            )
            project["migration_roadmap"] = migration_roadmap
        
        # Get architecture graph data
        architecture = project["architecture"]
        architecture_patterns = architecture.get("architecture_patterns", {})
        
        print("✅ Complete analysis ready!")
        
        # Build comprehensive response
        return CompleteAnalysisResponse(
            project_id=project_id,
            project_info={
                "filename": project.get("filename"),
                "uploaded_at": project.get("created_at"),
                "status": project.get("status"),
                "files_count": project.get("scan_results", {}).get("total_files", 0),
                "classes_count": project.get("scan_results", {}).get("total_classes", 0)
            },
            
            # Architecture
            current_architecture=ai_analysis.get("current_architecture"),
            recommended_architecture=ai_analysis.get("recommended_architecture"),
            architecture_graph={
                "nodes": architecture.get("nodes", []),
                "edges": architecture.get("edges", []),
                "layers": architecture.get("layers", []),
                "metrics": architecture.get("metrics", {})
            },
            detected_patterns=architecture_patterns.get("detected_patterns", []),
            
            # AI Analysis
            business_capabilities=ai_analysis.get("capabilities", []),
            modules=ai_analysis.get("modules", []),
            anti_patterns=ai_analysis.get("anti_patterns", []),
            technical_debt=ai_analysis.get("technical_debt"),
            
            # Recommendations
            quick_wins=recommendations.get("quick_wins", []),
            refactoring=recommendations.get("refactoring", []),
            modernization_path=recommendations.get("modernization_path", []),
            
            # Effort Estimation
            effort_estimate={
                "story_points": effort_estimate.get("story_points", {}),
                "time_estimates": effort_estimate.get("time_estimates", {}),
                "cost_estimates": effort_estimate.get("cost_estimates", {}),
                "total_estimated_effort": recommendations.get("total_estimated_effort", {}),
                "confidence_level": effort_estimate.get("confidence_level", "medium")
            },
            
            # Migration Roadmap
            migration_roadmap={
                "strategy": migration_roadmap.get("strategy", {}),
                "modernization_steps": migration_roadmap.get("modernization_steps", []),
                "technology_stack": migration_roadmap.get("technology_stack", {}),
                "timeline": migration_roadmap.get("timeline", {})
            },
            
            # Summary
            summary=ai_analysis.get("summary", "Complete analysis available"),
            analysis_complete=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Complete analysis error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Complete analysis failed: {str(e)}")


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
        
        # Extract business rules with actual code
        code_samples = project.get("code_samples", [])
        business_rules = business_rules_extractor.extract(
            scan_results=project["scan_results"],
            architecture=project["architecture"],
            code_samples=code_samples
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
        
        # Calculate effort estimate
        effort_estimate = effort_estimator.estimate(
            scan_results=project["scan_results"],
            architecture=project["architecture"],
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
        
        if not project.get("business_rules"):
            code_samples = project.get("code_samples", [])
            business_rules = business_rules_extractor.extract(
                scan_results=project["scan_results"],
                architecture=project["architecture"],
                code_samples=code_samples
            )
            project["business_rules"] = business_rules
        
        if not project.get("effort_estimate"):
            effort_estimate = effort_estimator.estimate(
                scan_results=project["scan_results"],
                architecture=project["architecture"],
                ai_analysis=project.get("ai_analysis")
            )
            project["effort_estimate"] = effort_estimate
        
        # Generate migration roadmap
        roadmap = migration_roadmap_generator.generate(
            architecture=project["architecture"],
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
