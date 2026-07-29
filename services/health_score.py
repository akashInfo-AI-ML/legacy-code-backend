from typing import Dict, List, Any


class HealthScoreCalculator:
    """Calculate codebase health scores"""
    
    def calculate(self, architecture: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate various health metrics"""
        
        metrics = architecture.get("metrics", {})
        node_count = metrics.get("node_count", 0)
        density = metrics.get("density", 0)
        cyclic_complexity = metrics.get("cyclic_complexity", 0)
        
        # Calculate scores (0-100)
        architecture_score = max(0, 100 - (density * 100))
        complexity_score = max(0, 100 - (cyclic_complexity * 10))
        maintainability_score = max(0, 100 - (node_count * 2)) if node_count < 50 else 40
        
        overall_score = (architecture_score + complexity_score + maintainability_score) / 3
        
        issues = []
        if density > 0.5:
            issues.append({
                "severity": "high",
                "title": "High Coupling",
                "description": "Components are tightly coupled. Consider refactoring."
            })
        
        if cyclic_complexity > 0:
            issues.append({
                "severity": "medium",
                "title": "Circular Dependencies",
                "description": f"Found {cyclic_complexity} circular dependency paths."
            })
        
        if node_count > 20:
            issues.append({
                "severity": "medium",
                "title": "Large Codebase",
                "description": "Codebase has grown significantly. Consider decomposition."
            })
        
        return {
            "overall_score": round(overall_score, 2),
            "architecture_score": round(architecture_score, 2),
            "complexity_score": round(complexity_score, 2),
            "maintainability_score": round(maintainability_score, 2),
            "issues": issues,
            "trend": "stable"
        }
