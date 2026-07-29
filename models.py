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


class AnalysisRequest(BaseModel):
    project_id: str
    context: Optional[str] = None


class ImpactAnalysisRequest(BaseModel):
    project_id: str
    change_scope: str
    affected_modules: List[str]


class HealthScoreResponse(BaseModel):
    project_id: str
    overall_score: float
    architecture_score: float
    complexity_score: float
    maintainability_score: float
    issues: List[Dict[str, Any]]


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
