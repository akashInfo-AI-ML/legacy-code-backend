from typing import Dict, List, Any
import os
import google.generativeai as genai
import json


class EffortEstimator:
    """Estimate migration and modernization effort"""
    
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY", "")
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
        self.ai_enabled = os.getenv("AI_ENABLED", "True").lower() == "true"
        
        # Base complexity factors
        self.complexity_weights = {
            "lines_of_code": 0.001,  # Per line
            "files": 0.5,            # Per file
            "classes": 1.0,          # Per class
            "dependencies": 2.0,     # Per dependency
            "circular_deps": 5.0,    # Per circular dependency
            "coupling": 10.0         # Coupling factor multiplier
        }
        
        if self.ai_enabled and self.api_key and self.api_key != "your-gemini-api-key-here":
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel(
                    model_name=self.model_name,
                    generation_config={
                        "temperature": 0.3,
                        "max_output_tokens": 4000,
                    }
                )
                print(f"✅ Effort Estimator initialized with {self.model_name}")
            except Exception as e:
                print(f"❌ Failed to initialize Gemini for Effort Estimation: {str(e)}")
                self.model = None
        else:
            self.model = None
            print("⚠️ Warning: Effort Estimator using calculation-based estimates")
    
    def estimate(self, 
                 scan_results: Dict[str, Any], 
                 architecture: Dict[str, Any],
                 health_score: Dict[str, Any],
                 ai_analysis: Dict[str, Any] = None) -> Dict[str, Any]:
        """Estimate effort for migration and modernization"""
        
        # Calculate base metrics
        metrics = self._calculate_base_metrics(scan_results, architecture, health_score)
        
        # Calculate story points
        story_points = self._calculate_story_points(metrics, ai_analysis)
        
        # Calculate time estimates
        time_estimates = self._calculate_time_estimates(story_points)
        
        # Calculate cost estimates
        cost_estimates = self._calculate_cost_estimates(time_estimates)
        
        # Assess risks
        risks = self._assess_risks(metrics, health_score, ai_analysis)
        
        # Generate breakdown by phase
        phase_breakdown = self._generate_phase_breakdown(metrics, story_points)
        
        # Get AI-enhanced estimates if available
        if self.model and self.ai_enabled and ai_analysis:
            ai_estimates = self._get_ai_enhanced_estimates(metrics, ai_analysis)
            if ai_estimates:
                return self._merge_estimates(story_points, time_estimates, cost_estimates, risks, phase_breakdown, ai_estimates)
        
        return {
            "story_points": story_points,
            "time_estimates": time_estimates,
            "cost_estimates": cost_estimates,
            "risks": risks,
            "phase_breakdown": phase_breakdown,
            "confidence_level": self._calculate_confidence(metrics),
            "methodology": "hybrid"  # Calculation + AI
        }
    
    def _calculate_base_metrics(self, scan_results: Dict[str, Any], 
                                 architecture: Dict[str, Any],
                                 health_score: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate base complexity metrics"""
        
        total_files = scan_results.get("total_files", 0)
        total_classes = scan_results.get("total_classes", 0)
        total_dependencies = len(scan_results.get("dependencies", []))
        
        arch_metrics = architecture.get("metrics", {})
        nodes = len(architecture.get("nodes", []))
        edges = len(architecture.get("edges", []))
        layers = len(architecture.get("layers", []))
        
        # Calculate lines of code (estimate if not available)
        total_loc = sum(f.get("lines_of_code", 0) for f in scan_results.get("files", []))
        if total_loc == 0:
            total_loc = total_files * 200  # Estimate 200 lines per file
        
        # Get health scores
        overall_health = health_score.get("overall_score", 50)
        complexity_score = health_score.get("complexity_score", 50)
        maintainability_score = health_score.get("maintainability_score", 50)
        
        return {
            "total_files": total_files,
            "total_classes": total_classes,
            "total_dependencies": total_dependencies,
            "total_loc": total_loc,
            "nodes": nodes,
            "edges": edges,
            "layers": layers,
            "density": arch_metrics.get("density", 0),
            "cyclic_complexity": arch_metrics.get("cyclic_complexity", 0),
            "overall_health": overall_health,
            "complexity_score": complexity_score,
            "maintainability_score": maintainability_score
        }
    
    def _calculate_story_points(self, metrics: Dict[str, Any], ai_analysis: Dict[str, Any] = None) -> Dict[str, Any]:
        """Calculate story points for different activities"""
        
        # Base complexity score (0-100)
        base_complexity = (
            metrics["total_files"] * self.complexity_weights["files"] +
            metrics["total_classes"] * self.complexity_weights["classes"] +
            metrics["total_dependencies"] * self.complexity_weights["dependencies"] +
            metrics["cyclic_complexity"] * self.complexity_weights["circular_deps"] +
            metrics["density"] * self.complexity_weights["coupling"]
        )
        
        # Health penalty (lower health = more effort)
        health_factor = 2.0 - (metrics["overall_health"] / 100)  # 1.0 to 2.0
        
        adjusted_complexity = base_complexity * health_factor
        
        # Story points breakdown
        analysis_points = max(5, int(adjusted_complexity * 0.1))
        refactoring_points = max(8, int(adjusted_complexity * 0.3))
        testing_points = max(5, int(adjusted_complexity * 0.2))
        migration_points = max(13, int(adjusted_complexity * 0.25))
        documentation_points = max(3, int(adjusted_complexity * 0.05))
        
        total_points = analysis_points + refactoring_points + testing_points + migration_points + documentation_points
        
        return {
            "total_story_points": total_points,
            "breakdown": {
                "analysis_and_planning": analysis_points,
                "code_refactoring": refactoring_points,
                "testing_and_qa": testing_points,
                "migration_execution": migration_points,
                "documentation": documentation_points
            },
            "complexity_factor": round(health_factor, 2),
            "base_complexity_score": round(base_complexity, 2)
        }
    
    def _calculate_time_estimates(self, story_points: Dict[str, Any]) -> Dict[str, Any]:
        """Convert story points to time estimates"""
        
        # Velocity assumptions (story points per sprint)
        # Small team: 20 SP/sprint, Medium team: 40 SP/sprint, Large team: 60 SP/sprint
        sprint_duration_weeks = 2
        
        total_sp = story_points["total_story_points"]
        
        scenarios = {
            "small_team": {
                "team_size": "3-4 developers",
                "velocity": 20,
                "sprints": max(1, round(total_sp / 20)),
                "weeks": 0,
                "months": 0
            },
            "medium_team": {
                "team_size": "5-7 developers",
                "velocity": 40,
                "sprints": max(1, round(total_sp / 40)),
                "weeks": 0,
                "months": 0
            },
            "large_team": {
                "team_size": "8-12 developers",
                "velocity": 60,
                "sprints": max(1, round(total_sp / 60)),
                "weeks": 0,
                "months": 0
            }
        }
        
        for scenario in scenarios.values():
            scenario["weeks"] = scenario["sprints"] * sprint_duration_weeks
            scenario["months"] = round(scenario["weeks"] / 4.33, 1)
        
        return {
            "scenarios": scenarios,
            "recommended": "medium_team",
            "assumptions": {
                "sprint_duration": f"{sprint_duration_weeks} weeks",
                "daily_capacity": "6 productive hours/day",
                "buffer": "20% for unknowns and risks"
            }
        }
    
    def _calculate_cost_estimates(self, time_estimates: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate cost estimates"""
        
        # Average rates (USD per hour)
        rates = {
            "junior_developer": 50,
            "mid_developer": 85,
            "senior_developer": 120,
            "architect": 150,
            "qa_engineer": 70
        }
        
        # Team composition percentages
        team_compositions = {
            "small_team": {
                "junior_developer": 0.25,
                "mid_developer": 0.50,
                "senior_developer": 0.15,
                "architect": 0.05,
                "qa_engineer": 0.05
            },
            "medium_team": {
                "junior_developer": 0.20,
                "mid_developer": 0.40,
                "senior_developer": 0.25,
                "architect": 0.10,
                "qa_engineer": 0.05
            },
            "large_team": {
                "junior_developer": 0.15,
                "mid_developer": 0.35,
                "senior_developer": 0.30,
                "architect": 0.10,
                "qa_engineer": 0.10
            }
        }
        
        cost_scenarios = {}
        
        for scenario_name, scenario_data in time_estimates["scenarios"].items():
            weeks = scenario_data["weeks"]
            hours_per_week = 40
            total_hours = weeks * hours_per_week
            
            # Calculate blended rate
            composition = team_compositions[scenario_name]
            blended_rate = sum(rates[role] * pct for role, pct in composition.items())
            
            base_cost = total_hours * blended_rate
            contingency = base_cost * 0.20  # 20% buffer
            total_cost = base_cost + contingency
            
            cost_scenarios[scenario_name] = {
                "base_cost": round(base_cost, 2),
                "contingency": round(contingency, 2),
                "total_cost": round(total_cost, 2),
                "cost_per_week": round(total_cost / weeks, 2) if weeks > 0 else 0,
                "blended_rate": round(blended_rate, 2)
            }
        
        return {
            "currency": "USD",
            "scenarios": cost_scenarios,
            "assumptions": {
                "rates": rates,
                "contingency": "20%",
                "includes": ["Development", "Testing", "Architecture", "Project Management"]
            }
        }
    
    def _assess_risks(self, metrics: Dict[str, Any], 
                      health_score: Dict[str, Any],
                      ai_analysis: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Assess project risks"""
        
        risks = []
        
        # Technical complexity risks
        if metrics["complexity_score"] < 50:
            risks.append({
                "category": "technical",
                "severity": "high",
                "title": "High Code Complexity",
                "description": "Complex code structure may require extensive refactoring",
                "impact": "30-50% effort increase",
                "mitigation": "Plan incremental refactoring sprints, allocate senior developers"
            })
        
        # Dependency risks
        if metrics["total_dependencies"] > 50:
            risks.append({
                "category": "dependencies",
                "severity": "medium",
                "title": "High Dependency Count",
                "description": "Many external dependencies may have compatibility issues",
                "impact": "20-30% effort increase",
                "mitigation": "Audit dependencies early, plan for library upgrades"
            })
        
        # Circular dependency risks
        if metrics["cyclic_complexity"] > 5:
            risks.append({
                "category": "architecture",
                "severity": "high",
                "title": "Circular Dependencies",
                "description": "Circular dependencies will complicate refactoring",
                "impact": "40-60% effort increase",
                "mitigation": "Break circular dependencies before migration, use dependency inversion"
            })
        
        # Low health score risks
        if metrics["overall_health"] < 40:
            risks.append({
                "category": "quality",
                "severity": "critical",
                "title": "Poor Code Health",
                "description": "Low code health indicates significant technical debt",
                "impact": "50-100% effort increase",
                "mitigation": "Address critical issues first, consider rewrite for worst modules"
            })
        
        # Size risks
        if metrics["total_files"] > 200:
            risks.append({
                "category": "scope",
                "severity": "medium",
                "title": "Large Codebase",
                "description": "Large codebase increases migration complexity",
                "impact": "Plan for extended timeline",
                "mitigation": "Phase migration, prioritize critical components"
            })
        
        # Knowledge risks
        risks.append({
            "category": "knowledge",
            "severity": "medium",
            "title": "Business Logic Documentation",
            "description": "Legacy code may lack adequate documentation",
            "impact": "20-40% effort increase",
            "mitigation": "Engage original developers, document as you go, add comprehensive tests"
        })
        
        return risks
    
    def _generate_phase_breakdown(self, metrics: Dict[str, Any], story_points: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate phased migration breakdown"""
        
        total_sp = story_points["total_story_points"]
        
        phases = [
            {
                "phase": 1,
                "name": "Discovery & Assessment",
                "story_points": story_points["breakdown"]["analysis_and_planning"],
                "percentage": round((story_points["breakdown"]["analysis_and_planning"] / total_sp) * 100, 1),
                "activities": [
                    "Complete architecture analysis",
                    "Extract business rules",
                    "Identify technical debt",
                    "Create migration strategy",
                    "Set up development environment"
                ],
                "deliverables": [
                    "Architecture documentation",
                    "Business rules catalog",
                    "Migration roadmap",
                    "Risk assessment"
                ]
            },
            {
                "phase": 2,
                "name": "Foundation & Refactoring",
                "story_points": story_points["breakdown"]["code_refactoring"],
                "percentage": round((story_points["breakdown"]["code_refactoring"] / total_sp) * 100, 1),
                "activities": [
                    "Break circular dependencies",
                    "Refactor high-complexity modules",
                    "Implement design patterns",
                    "Improve code structure",
                    "Add unit tests"
                ],
                "deliverables": [
                    "Refactored codebase",
                    "Unit test suite",
                    "Code quality metrics"
                ]
            },
            {
                "phase": 3,
                "name": "Migration Execution",
                "story_points": story_points["breakdown"]["migration_execution"],
                "percentage": round((story_points["breakdown"]["migration_execution"] / total_sp) * 100, 1),
                "activities": [
                    "Migrate to modern framework",
                    "Update dependencies",
                    "Implement new features",
                    "Performance optimization",
                    "Security hardening"
                ],
                "deliverables": [
                    "Migrated application",
                    "Updated dependencies",
                    "Performance benchmarks"
                ]
            },
            {
                "phase": 4,
                "name": "Testing & Quality Assurance",
                "story_points": story_points["breakdown"]["testing_and_qa"],
                "percentage": round((story_points["breakdown"]["testing_and_qa"] / total_sp) * 100, 1),
                "activities": [
                    "Integration testing",
                    "End-to-end testing",
                    "Performance testing",
                    "Security testing",
                    "User acceptance testing"
                ],
                "deliverables": [
                    "Test reports",
                    "Bug fixes",
                    "Quality certification"
                ]
            },
            {
                "phase": 5,
                "name": "Documentation & Knowledge Transfer",
                "story_points": story_points["breakdown"]["documentation"],
                "percentage": round((story_points["breakdown"]["documentation"] / total_sp) * 100, 1),
                "activities": [
                    "Create technical documentation",
                    "Document architecture",
                    "Create user guides",
                    "Train development team",
                    "Knowledge transfer sessions"
                ],
                "deliverables": [
                    "Technical documentation",
                    "Architecture diagrams",
                    "Training materials",
                    "Runbooks"
                ]
            }
        ]
        
        return phases
    
    def _calculate_confidence(self, metrics: Dict[str, Any]) -> str:
        """Calculate confidence level of estimates"""
        
        # Confidence based on health score and completeness of data
        health = metrics["overall_health"]
        
        if health > 70 and metrics["total_files"] > 0:
            return "high"
        elif health > 50:
            return "medium"
        else:
            return "low"
    
    def _get_ai_enhanced_estimates(self, metrics: Dict[str, Any], ai_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Get AI-enhanced effort estimates"""
        
        try:
            prompt = f"""You are an expert software project estimator. Based on the following analysis, provide effort adjustment recommendations.

Metrics:
{json.dumps(metrics, indent=2)}

AI Analysis Summary:
{ai_analysis.get('summary', 'N/A')}

Technical Debt:
{json.dumps(ai_analysis.get('technical_debt', {}), indent=2)}

Provide JSON response with:
{{
    "effort_multiplier": 1.0-2.0 (adjustment factor),
    "rationale": "Why this multiplier",
    "key_challenges": ["Challenge 1", "Challenge 2"],
    "recommendations": ["Recommendation 1", "Recommendation 2"]
}}

Return ONLY valid JSON."""
            
            response = self.model.generate_content(prompt)
            result_text = response.text
            
            if result_text.startswith("```json"):
                result_text = result_text.replace("```json", "").replace("```", "").strip()
            
            return json.loads(result_text)
            
        except Exception as e:
            print(f"❌ Error getting AI estimates: {str(e)}")
            return None
    
    def _merge_estimates(self, story_points, time_estimates, cost_estimates, risks, phase_breakdown, ai_estimates):
        """Merge calculation-based and AI-enhanced estimates"""
        
        multiplier = ai_estimates.get("effort_multiplier", 1.0)
        
        # Adjust story points
        adjusted_sp = {
            "total_story_points": int(story_points["total_story_points"] * multiplier),
            "breakdown": {k: int(v * multiplier) for k, v in story_points["breakdown"].items()},
            "complexity_factor": story_points["complexity_factor"],
            "ai_adjustment": multiplier
        }
        
        return {
            "story_points": adjusted_sp,
            "time_estimates": time_estimates,
            "cost_estimates": cost_estimates,
            "risks": risks,
            "phase_breakdown": phase_breakdown,
            "ai_insights": {
                "effort_multiplier": multiplier,
                "rationale": ai_estimates.get("rationale", ""),
                "key_challenges": ai_estimates.get("key_challenges", []),
                "recommendations": ai_estimates.get("recommendations", [])
            },
            "confidence_level": "high",
            "methodology": "hybrid"
        }
