from typing import Dict, List, Any
import json
import os
from openai import AzureOpenAI


class AIAnalyzer:
    """AI-powered analysis using Azure OpenAI"""
    
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY", "")
        self.endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "")
        self.deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")
        self.api_version = os.getenv("OPENAI_API_VERSION", "2024-02-15-preview")
        self.max_tokens = int(os.getenv("OPENAI_MAX_TOKENS", "4000"))
        self.temperature = float(os.getenv("OPENAI_TEMPERATURE", "0.3"))
        self.ai_enabled = os.getenv("AI_ENABLED", "True").lower() == "true"
        
        if self.ai_enabled and self.api_key and self.endpoint:
            try:
                self.client = AzureOpenAI(
                    api_key=self.api_key,
                    api_version=self.api_version,
                    azure_endpoint=self.endpoint
                )
                print(f"✅ Azure OpenAI initialized: {self.deployment}")
            except Exception as e:
                print(f"❌ Failed to initialize Azure OpenAI: {str(e)}")
                self.client = None
        else:
            self.client = None
            print("⚠️ Warning: Azure OpenAI not configured. Using mock data.")
            print(f"   AI Enabled: {self.ai_enabled}")
            print(f"   API Key: {'✓' if self.api_key else '✗'}")
            print(f"   Endpoint: {'✓' if self.endpoint else '✗'}")
    
    def analyze(self, architecture: Dict[str, Any], context: str = None) -> Dict[str, Any]:
        """Extract business capabilities using AI"""
        
        if self.client is None:
            print("⚠️ AI client not available - returning mock data")
            return self._get_mock_analysis()
        
        if not self.ai_enabled:
            print("⚠️ AI disabled - returning mock data")
            return self._get_mock_analysis()
        
        try:
            # Prepare architecture data for AI
            arch_summary = self._prepare_architecture_summary(architecture)
            
            print(f"🤖 Calling Azure OpenAI API...")
            print(f"   Deployment: {self.deployment}")
            print(f"   Architecture components: {len(architecture.get('nodes', []))}")
            
            # Create the prompt
            prompt = self._create_analysis_prompt(arch_summary, context)
            
            # Call Azure OpenAI API
            response = self.client.chat.completions.create(
                model=self.deployment,  # Azure uses deployment name
                messages=[
                    {
                        "role": "system",
                        "content": """You are an expert software architect specializing in enterprise application analysis and modernization.

Your task is to analyze software architecture and extract:
1. Business capabilities - what business functions the system performs
2. Technical modules - how the system is organized
3. Architecture patterns - design patterns used
4. Technical debt - problems and risks
5. Modernization opportunities - how to improve the system

Provide concrete, specific insights based on the actual components and dependencies provided."""
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                response_format={"type": "json_object"}
            )
            
            # Parse response
            analysis_text = response.choices[0].message.content
            print(f"✅ AI analysis completed ({len(analysis_text)} chars)")
            
            analysis = json.loads(analysis_text)
            
            # Validate and structure the response
            return self._structure_analysis(analysis)
            
        except Exception as e:
            print(f"❌ Error during AI analysis: {str(e)}")
            print(f"   Error type: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            return self._get_mock_analysis()
    
    def _prepare_architecture_summary(self, architecture: Dict[str, Any]) -> str:
        """Prepare a concise summary of the architecture for AI analysis"""
        
        nodes = architecture.get("nodes", [])
        edges = architecture.get("edges", [])
        metrics = architecture.get("metrics", {})
        
        summary = {
            "total_components": len(nodes),
            "total_dependencies": len(edges),
            "components_by_type": {},
            "key_components": [],
            "dependency_graph": [],
            "metrics": metrics
        }
        
        # Group by type
        for node in nodes:
            node_type = node.get("type", "Unknown")
            if node_type not in summary["components_by_type"]:
                summary["components_by_type"][node_type] = []
            summary["components_by_type"][node_type].append(node.get("label", node.get("id")))
        
        # Key components (first 20)
        summary["key_components"] = [
            {
                "name": node.get("label", node.get("id")),
                "type": node.get("type"),
                "namespace": node.get("namespace", "")
            }
            for node in nodes[:20]
        ]
        
        # Dependencies (first 30)
        summary["dependency_graph"] = [
            {
                "from": edge.get("source", "").split("/")[-1],
                "to": edge.get("target", "").split("/")[-1],
                "type": edge.get("type", "dependency")
            }
            for edge in edges[:30]
        ]
        
        return json.dumps(summary, indent=2)
    
    def _create_analysis_prompt(self, arch_summary: str, context: str = None) -> str:
        """Create the analysis prompt for OpenAI"""
        
        prompt = f"""Analyze the following .NET application architecture and provide a comprehensive analysis in JSON format.

Architecture Summary:
{arch_summary}

Additional Context: {context if context else "None provided"}

Please provide a JSON response with the following structure:
{{
    "capabilities": [
        {{
            "id": "bc1",
            "name": "Capability Name",
            "description": "Detailed description of the business capability",
            "modules": ["Module1", "Module2"],
            "criticality": "high|medium|low",
            "complexity": "high|medium|low"
        }}
    ],
    "modules": [
        {{
            "name": "Module/Layer Name",
            "components": ["Component1", "Component2"],
            "purpose": "Purpose of this module",
            "technology": "Technology stack used"
        }}
    ],
    "summary": "Executive summary of the architecture",
    "patterns_detected": ["Pattern1", "Pattern2"],
    "anti_patterns": ["AntiPattern1", "AntiPattern2"],
    "technical_debt": {{
        "level": "high|medium|low",
        "areas": ["Area1", "Area2"]
    }},
    "modernization_opportunities": ["Opportunity1", "Opportunity2"]
}}

Focus on:
1. Identifying business capabilities from the component structure
2. Understanding the layered architecture
3. Detecting design patterns and anti-patterns
4. Identifying technical debt and modernization opportunities
5. Assessing coupling and cohesion
"""
        return prompt
    
    def _structure_analysis(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and structure the AI response"""
        
        structured = {
            "capabilities": analysis.get("capabilities", []),
            "modules": analysis.get("modules", []),
            "summary": analysis.get("summary", "Analysis completed"),
            "patterns_detected": analysis.get("patterns_detected", []),
            "anti_patterns": analysis.get("anti_patterns", []),
            "technical_debt": analysis.get("technical_debt", {"level": "medium", "areas": []}),
            "modernization_opportunities": analysis.get("modernization_opportunities", [])
        }
        
        return structured
    
    def _get_mock_analysis(self) -> Dict[str, Any]:
        """Return mock analysis when AI is not available"""
        return {
            "capabilities": [
                {
                    "id": "bc1",
                    "name": "User Management",
                    "description": "Handle user registration, authentication, and profile management",
                    "modules": ["UserController", "UserService", "User"],
                    "criticality": "high",
                    "complexity": "medium"
                },
                {
                    "id": "bc2",
                    "name": "Data Persistence",
                    "description": "Manage data storage and retrieval using EntityFramework",
                    "modules": ["UserService"],
                    "criticality": "critical",
                    "complexity": "high"
                },
                {
                    "id": "bc3",
                    "name": "API Management",
                    "description": "REST API endpoints for client communication",
                    "modules": ["UserController"],
                    "criticality": "high",
                    "complexity": "medium"
                }
            ],
            "modules": [
                {
                    "name": "Presentation Layer",
                    "components": ["UserController"],
                    "purpose": "Handle HTTP requests and responses",
                    "technology": "ASP.NET MVC"
                },
                {
                    "name": "Business Logic Layer",
                    "components": ["UserService"],
                    "purpose": "Core business logic and operations",
                    "technology": ".NET Framework"
                },
                {
                    "name": "Data Access Layer",
                    "components": ["User Model"],
                    "purpose": "Data models and Entity Framework mappings",
                    "technology": "Entity Framework"
                }
            ],
            "summary": "Legacy ASP.NET application with 3-tier architecture. Tight coupling observed. Ready for microservices migration.",
            "patterns_detected": ["MVC", "Layered Architecture", "Repository Pattern"],
            "anti_patterns": ["Tight Coupling", "Monolithic Design"],
            "technical_debt": {
                "level": "medium",
                "areas": ["Legacy dependencies", "Tight coupling", "Limited test coverage"]
            },
            "modernization_opportunities": [
                "Migrate to .NET Core/.NET 8",
                "Extract microservices",
                "Implement CQRS pattern",
                "Add comprehensive API documentation"
            ]
        }
