from typing import Dict, List, Any
import os
import google.generativeai as genai
import json


class ImpactAnalyzer:
    """Analyze impact of changes on the system using AI"""
    
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY", "")
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
        self.ai_enabled = os.getenv("AI_ENABLED", "True").lower() == "true"
        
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
                print(f"✅ Impact Analyzer initialized with {self.model_name}")
            except Exception as e:
                print(f"❌ Failed to initialize Gemini for Impact Analysis: {str(e)}")
                self.model = None
        else:
            self.model = None
            print("⚠️ Warning: Impact Analyzer using template-based approach")
    
    def analyze(self, 
                architecture: Dict[str, Any], 
                change_scope: str, 
                affected_modules: List[str],
                ai_analysis: Dict[str, Any] = None,
                code_samples: List[Dict[str, str]] = None) -> Dict[str, Any]:
        """Calculate impact of proposed changes"""
        
        # Try AI-based analysis first if available
        if self.model and self.ai_enabled:
            try:
                print("🤖 Analyzing change impact using AI...")
                ai_impact = self._analyze_with_ai(
                    architecture=architecture,
                    change_scope=change_scope,
                    affected_modules=affected_modules,
                    ai_analysis=ai_analysis,
                    code_samples=code_samples
                )
                if ai_impact:
                    print("✅ AI-powered impact analysis complete!")
                    return ai_impact
            except Exception as e:
                print(f"⚠️ AI analysis failed: {str(e)}, falling back to template-based approach")
        
        # Fallback to template-based analysis
        print("📋 Using template-based impact analysis...")
        return self._analyze_template_based(architecture, change_scope, affected_modules)
    
    def _analyze_with_ai(self,
                         architecture: Dict[str, Any],
                         change_scope: str,
                         affected_modules: List[str],
                         ai_analysis: Dict[str, Any] = None,
                         code_samples: List[Dict[str, str]] = None) -> Dict[str, Any]:
        """Analyze impact using AI"""
        
        prompt = self._create_impact_prompt(
            architecture, change_scope, affected_modules, ai_analysis, code_samples
        )
        
        try:
            response = self.model.generate_content(prompt)
            impact_text = response.text
            
            # Clean and parse JSON
            impact_text = impact_text.strip()
            if impact_text.startswith("```json"):
                impact_text = impact_text[7:]
            if impact_text.startswith("```"):
                impact_text = impact_text[3:]
            if impact_text.endswith("```"):
                impact_text = impact_text[:-3]
            impact_text = impact_text.strip()
            
            impact_data = json.loads(impact_text)
            return self._structure_impact_analysis(impact_data)
            
        except json.JSONDecodeError as e:
            print(f"⚠️ JSON parsing error in impact analysis: {str(e)}")
            return None
        except Exception as e:
            print(f"⚠️ AI impact analysis error: {str(e)}")
            return None
    
    def _create_impact_prompt(self,
                              architecture: Dict[str, Any],
                              change_scope: str,
                              affected_modules: List[str],
                              ai_analysis: Dict[str, Any] = None,
                              code_samples: List[Dict[str, str]] = None) -> str:
        """Create comprehensive prompt for impact analysis"""
        
        # Prepare architecture context
        nodes = architecture.get("nodes", [])
        edges = architecture.get("edges", [])
        layers = architecture.get("layers", [])
        metrics = architecture.get("metrics", {})
        patterns = architecture.get("architecture_patterns", {})
        
        # Find dependencies of affected modules
        direct_dependencies = []
        indirect_dependencies = []
        for edge in edges:
            if any(module.lower() in edge.get("source", "").lower() for module in affected_modules):
                direct_dependencies.append(edge.get("target"))
                # Find dependencies of dependencies
                for edge2 in edges:
                    if edge.get("target", "").lower() in edge2.get("source", "").lower():
                        indirect_dependencies.append(edge2.get("target"))
        
        # Prepare code samples context
        code_context = ""
        if code_samples:
            relevant_samples = [
                s for s in code_samples
                if any(module.lower() in s.get("file_path", "").lower() for module in affected_modules)
            ][:3]  # Limit to 3 most relevant
            
            if relevant_samples:
                code_context = "\n## Code Samples for Affected Modules\n\n"
                for idx, sample in enumerate(relevant_samples, 1):
                    code_context += f"### {sample.get('file_path', 'Unknown')}\n"
                    code_context += f"```csharp\n{sample.get('content', '')[:1000]}\n```\n\n"
        
        # Prepare AI analysis context
        ai_context = ""
        if ai_analysis:
            ai_context = f"""
## AI Architecture Analysis
Current Architecture: {ai_analysis.get('current_architecture', {}).get('pattern', 'Unknown')}
Recommended Architecture: {ai_analysis.get('recommended_architecture', {}).get('pattern', 'Unknown')}
Anti-Patterns: {json.dumps(ai_analysis.get('anti_patterns', []), indent=2)}
"""
        
        prompt = f"""You are an expert software architect specializing in impact analysis for legacy .NET applications.

Analyze the impact of the following proposed change on the system.

## Proposed Change
**Scope**: {change_scope}
**Affected Modules**: {', '.join(affected_modules)}

## Architecture Overview
Total Components: {len(nodes)}
Total Dependencies: {len(edges)}
Layers: {', '.join([layer.get('name', '') for layer in layers])}
Complexity Metrics:
  - Cyclic Complexity: {metrics.get('cyclic_complexity', 0)}
  - Density: {metrics.get('density', 0)}
  - Modularity: {metrics.get('modularity', 0)}

Detected Patterns: {json.dumps(patterns.get('detected_patterns', []), indent=2)}
Anti-Patterns: {json.dumps(patterns.get('anti_patterns', []), indent=2)}

## Dependency Analysis
Direct Dependencies (Components that depend on affected modules):
{json.dumps(list(set(direct_dependencies))[:10], indent=2)}

Indirect Dependencies (2nd level):
{json.dumps(list(set(indirect_dependencies))[:10], indent=2)}

{ai_context}

{code_context}

## Instructions
Provide a comprehensive impact analysis for this change. Analyze:

1. **Affected Services**: Which specific services/components will be impacted
2. **Dependency Chain**: What other components will be affected through dependencies
3. **Risk Assessment**: Overall risk level and specific risk factors
4. **Testing Scope**: What needs to be tested
5. **Effort Estimation**: How much work is required
6. **Rollback Strategy**: How to safely rollback if needed
7. **Recommendations**: Specific actions to mitigate risks

Consider:
- Direct and indirect dependencies
- Circular dependencies that may cause issues
- Layer violations
- Anti-patterns that may complicate the change
- Data migration needs
- API contract changes
- Database schema changes

Provide response in this EXACT JSON format:
{{
  "affected_services": [
    {{
      "name": "Service/Component Name",
      "impact_level": "high|medium|low",
      "reason": "Why this is affected",
      "specific_concerns": ["Concern 1", "Concern 2"]
    }}
  ],
  "dependency_chain": [
    {{
      "component": "Component Name",
      "relationship": "direct|indirect",
      "impact": "Description of how it's impacted"
    }}
  ],
  "risk_assessment": {{
    "overall_risk_level": "critical|high|medium|low",
    "risk_factors": [
      {{
        "factor": "Risk factor name",
        "severity": "high|medium|low",
        "description": "Detailed description",
        "mitigation": "How to mitigate this risk"
      }}
    ],
    "likelihood_of_issues": "high|medium|low",
    "blast_radius": "Description of potential impact scope"
  }},
  "testing_scope": {{
    "unit_tests": ["Component 1", "Component 2"],
    "integration_tests": ["Integration scenario 1", "Integration scenario 2"],
    "regression_tests": ["Critical flow 1", "Critical flow 2"],
    "performance_tests": ["Performance concern 1"],
    "estimated_test_effort": "X person-days"
  }},
  "effort_estimate": {{
    "development_effort": "X person-days",
    "testing_effort": "X person-days",
    "deployment_effort": "X person-days",
    "total_effort": "X person-days",
    "confidence_level": "high|medium|low",
    "effort_breakdown": [
      {{
        "task": "Task description",
        "effort": "X hours/days"
      }}
    ]
  }},
  "rollback_strategy": {{
    "difficulty": "easy|moderate|difficult",
    "steps": ["Step 1", "Step 2"],
    "data_concerns": ["Data concern 1"],
    "time_required": "X hours"
  }},
  "recommendations": [
    {{
      "priority": "high|medium|low",
      "category": "testing|deployment|architecture|data",
      "recommendation": "Specific actionable recommendation",
      "rationale": "Why this is important"
    }}
  ],
  "deployment_strategy": {{
    "approach": "blue-green|canary|rolling|big-bang",
    "rationale": "Why this approach",
    "phases": [
      {{
        "phase": "Phase name",
        "description": "What happens in this phase",
        "duration": "Estimated time"
      }}
    ]
  }},
  "data_migration": {{
    "required": true|false,
    "complexity": "high|medium|low",
    "approach": "Description of data migration approach",
    "rollback_plan": "How to rollback data changes"
  }}
}}

Return ONLY valid JSON, no markdown formatting."""
        
        return prompt
    
    def _structure_impact_analysis(self, impact_data: Dict[str, Any]) -> Dict[str, Any]:
        """Structure and validate impact analysis response"""
        
        return {
            "affected_services": impact_data.get("affected_services", []),
            "dependency_chain": impact_data.get("dependency_chain", []),
            "risk_assessment": impact_data.get("risk_assessment", {}),
            "risk_level": impact_data.get("risk_assessment", {}).get("overall_risk_level", "medium"),
            "testing_scope": impact_data.get("testing_scope", {}),
            "effort_estimate": impact_data.get("effort_estimate", {}),
            "estimated_effort": impact_data.get("effort_estimate", {}).get("total_effort", "medium"),
            "rollback_strategy": impact_data.get("rollback_strategy", {}),
            "recommendations": impact_data.get("recommendations", []),
            "deployment_strategy": impact_data.get("deployment_strategy", {}),
            "data_migration": impact_data.get("data_migration", {}),
            "analysis_method": "ai_powered"
        }
    
    def _analyze_template_based(self, 
                                 architecture: Dict[str, Any], 
                                 change_scope: str, 
                                 affected_modules: List[str]) -> Dict[str, Any]:
        """Fallback template-based analysis"""
        
        # Determine risk level based on affected modules
        if len(affected_modules) > 5:
            risk_level = "high"
            effort = "15-20 person-days"
        elif len(affected_modules) > 2:
            risk_level = "medium"
            effort = "8-12 person-days"
        else:
            risk_level = "low"
            effort = "3-5 person-days"
        
        # Get affected services from architecture
        affected_services = []
        for node in architecture.get("nodes", []):
            for module in affected_modules:
                if module.lower() in node["label"].lower():
                    affected_services.append({
                        "name": node["label"],
                        "impact_level": risk_level,
                        "reason": f"Part of {module} module",
                        "specific_concerns": ["Needs testing", "Check dependencies"]
                    })
        
        # Calculate dependencies
        dependencies = []
        dependency_chain = []
        for edge in architecture.get("edges", []):
            source_affected = any(m.lower() in edge.get("source", "").lower() for m in affected_modules)
            if source_affected:
                target = edge.get("target", "")
                dependencies.append(target)
                dependency_chain.append({
                    "component": target,
                    "relationship": "direct",
                    "impact": f"Depends on changed module {edge.get('source', '')}"
                })
        
        return {
            "affected_services": affected_services if affected_services else [
                {"name": m, "impact_level": risk_level, "reason": "Directly modified", "specific_concerns": []}
                for m in affected_modules
            ],
            "dependency_chain": dependency_chain,
            "dependencies": list(set(dependencies)),  # For backward compatibility
            "risk_level": risk_level,
            "risk_assessment": {
                "overall_risk_level": risk_level,
                "risk_factors": [
                    {
                        "factor": "Module Count",
                        "severity": risk_level,
                        "description": f"{len(affected_modules)} modules affected",
                        "mitigation": "Thorough testing required"
                    }
                ],
                "likelihood_of_issues": risk_level,
                "blast_radius": f"{len(affected_modules)} modules + {len(set(dependencies))} dependencies"
            },
            "testing_scope": {
                "unit_tests": affected_modules,
                "integration_tests": [f"Test integration with {d}" for d in list(set(dependencies))[:5]],
                "regression_tests": ["Critical user flows"],
                "performance_tests": ["Load testing if applicable"],
                "estimated_test_effort": f"{len(affected_modules) * 2} person-days"
            },
            "effort_estimate": {
                "development_effort": effort,
                "testing_effort": f"{len(affected_modules) * 2} person-days",
                "deployment_effort": "1-2 person-days",
                "total_effort": effort,
                "confidence_level": "medium"
            },
            "estimated_effort": effort,
            "rollback_strategy": {
                "difficulty": "moderate",
                "steps": [
                    "Revert code changes",
                    "Restore previous version",
                    "Verify system stability"
                ],
                "data_concerns": ["Check for data changes"],
                "time_required": "2-4 hours"
            },
            "recommendations": [
                {
                    "priority": "high",
                    "category": "testing",
                    "recommendation": "Perform unit tests on affected modules",
                    "rationale": "Ensure changes don't break existing functionality"
                },
                {
                    "priority": "high",
                    "category": "testing",
                    "recommendation": "Run integration tests",
                    "rationale": "Verify interactions with dependent components"
                },
                {
                    "priority": "medium",
                    "category": "testing",
                    "recommendation": "Conduct regression testing",
                    "rationale": "Ensure no unintended side effects"
                },
                {
                    "priority": "medium",
                    "category": "deployment",
                    "recommendation": "Review API contracts",
                    "rationale": "Ensure backward compatibility"
                }
            ] if risk_level != "low" else [
                {
                    "priority": "medium",
                    "category": "testing",
                    "recommendation": "Standard testing procedures",
                    "rationale": "Low-risk change requires basic validation"
                }
            ],
            "deployment_strategy": {
                "approach": "rolling" if risk_level == "low" else "canary",
                "rationale": f"{risk_level.capitalize()} risk requires {'gradual' if risk_level != 'low' else 'standard'} rollout",
                "phases": [
                    {"phase": "Development", "description": "Implement changes", "duration": effort},
                    {"phase": "Testing", "description": "Comprehensive testing", "duration": f"{len(affected_modules) * 2} person-days"},
                    {"phase": "Deployment", "description": "Gradual rollout", "duration": "1-2 days"}
                ]
            },
            "data_migration": {
                "required": False,
                "complexity": "low",
                "approach": "No data migration expected for code changes",
                "rollback_plan": "Standard version rollback"
            },
            "analysis_method": "template_based"
        }
