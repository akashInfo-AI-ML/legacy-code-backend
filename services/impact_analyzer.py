from typing import Dict, List, Any


class ImpactAnalyzer:
    """Analyze impact of changes on the system"""
    
    def analyze(self, architecture: Dict[str, Any], change_scope: str, affected_modules: List[str]) -> Dict[str, Any]:
        """Calculate impact of proposed changes"""
        
        # Determine risk level based on affected modules
        if len(affected_modules) > 5:
            risk_level = "high"
            effort = "high"
        elif len(affected_modules) > 2:
            risk_level = "medium"
            effort = "medium"
        else:
            risk_level = "low"
            effort = "low"
        
        # Get affected services from architecture
        affected_services = []
        for node in architecture.get("nodes", []):
            for module in affected_modules:
                if module.lower() in node["label"].lower():
                    affected_services.append(node["label"])
        
        # Calculate dependencies
        dependencies = []
        for edge in architecture.get("edges", []):
            source_affected = any(m in edge["source"] for m in affected_modules)
            if source_affected:
                dependencies.append(edge["target"])
        
        return {
            "affected_services": list(set(affected_services)),
            "dependencies": list(set(dependencies)),
            "risk_level": risk_level,
            "estimated_effort": effort,
            "testing_scope": f"Test {len(affected_modules)} modules and {len(set(dependencies))} dependencies",
            "recommendations": [
                "Perform unit tests on affected modules",
                "Run integration tests",
                "Conduct regression testing",
                "Review API contracts"
            ] if risk_level != "low" else ["Standard testing procedures"]
        }
