from pydantic import BaseModel
from typing import List, Optional, Dict, Any


class UploadResponse(BaseModel):
    project_id: str
    filename: str
    message: str


class ArchitectureResponse(BaseModel):
    project_id: str
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]
    layers: List[str]
    # Enhanced architecture analysis fields
    detected_patterns: Optional[List[Dict[str, Any]]] = []
    architectural_style: Optional[str] = "Unknown"
    framework_versions: Optional[Dict[str, Any]] = {}
    modernization_signals: Optional[Dict[str, Any]] = {}
    
    class Config:
        extra = "allow"  # Allow additional fields


class AnalysisRequest(BaseModel):
    project_id: str
    context: Optional[str] = None


class ImpactAnalysisRequest(BaseModel):
    project_id: str
    change_scope: str
    affected_modules: List[str]


class RecommendationsResponse(BaseModel):
    project_id: str
    quick_wins: List[Dict[str, Any]]
    refactoring: List[Dict[str, Any]]
    modernization_path: List[Dict[str, Any]]


class BusinessRulesResponse(BaseModel):
    project_id: str
    business_rules: List[Dict[str, Any]]
    summary: Dict[str, Any]
    rule_conflicts: List[Dict[str, Any]]
    externalization_candidates: List[Dict[str, Any]]


class EffortEstimateResponse(BaseModel):
    project_id: str
    story_points: Dict[str, Any]
    time_estimates: Dict[str, Any]
    cost_estimates: Dict[str, Any]
    risks: List[Dict[str, Any]]
    phase_breakdown: List[Dict[str, Any]]
    confidence_level: str


class MigrationRoadmapResponse(BaseModel):
    project_id: str
    strategy: Dict[str, Any]
    modernization_steps: List[Dict[str, Any]]
    technology_stack: Dict[str, Any]
    parallel_run_strategy: Dict[str, Any]
    rollback_plan: Dict[str, Any]
    success_metrics: Dict[str, Any]
    timeline: Dict[str, Any]


class CompleteAnalysisResponse(BaseModel):
    """Comprehensive analysis response with all information in one place"""
    project_id: str
    project_info: Dict[str, Any]
    
    # Architecture Analysis
    current_architecture: Optional[Dict[str, Any]] = None
    recommended_architecture: Optional[Dict[str, Any]] = None
    architecture_graph: Optional[Dict[str, Any]] = None
    detected_patterns: Optional[List[Dict[str, Any]]] = []
    
    # AI Analysis
    business_capabilities: Optional[List[Dict[str, Any]]] = []
    modules: Optional[List[Dict[str, Any]]] = []
    anti_patterns: Optional[List[Dict[str, Any]]] = []
    technical_debt: Optional[Dict[str, Any]] = None
    
    # Recommendations
    quick_wins: Optional[List[Dict[str, Any]]] = []
    refactoring: Optional[List[Dict[str, Any]]] = []
    modernization_path: Optional[List[Dict[str, Any]]] = []
    
    # Effort Estimation
    effort_estimate: Optional[Dict[str, Any]] = None
    
    # Impact Analysis
    impact_analysis: Optional[Dict[str, Any]] = None
    
    # Migration Roadmap
    migration_roadmap: Optional[Dict[str, Any]] = None
    
    # Summary
    summary: Optional[str] = None
    analysis_complete: bool = False
    
    class Config:
        extra = "allow"
