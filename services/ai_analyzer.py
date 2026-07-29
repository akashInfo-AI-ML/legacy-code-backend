from typing import Dict, List, Any
import json
import os
import google.generativeai as genai


class AIAnalyzer:
    """AI-powered analysis using Google Gemini"""
    
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY", "")
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
        self.max_tokens = int(os.getenv("GEMINI_MAX_TOKENS", "4000"))
        self.temperature = float(os.getenv("GEMINI_TEMPERATURE", "0.3"))
        self.ai_enabled = os.getenv("AI_ENABLED", "True").lower() == "true"
        
        if self.ai_enabled and self.api_key and self.api_key != "your-gemini-api-key-here":
            try:
                genai.configure(api_key=self.api_key)
                
                # Configure generation parameters for better JSON output
                generation_config = {
                    "temperature": self.temperature,
                    "max_output_tokens": self.max_tokens,
                    "top_p": 0.95,
                    "top_k": 40,
                }
                
                # Try to set response mime type to JSON if supported
                try:
                    generation_config["response_mime_type"] = "application/json"
                except:
                    pass  # Not all model versions support this
                
                self.model = genai.GenerativeModel(
                    model_name=self.model_name,
                    generation_config=generation_config
                )
                print(f"✅ Google Gemini initialized: {self.model_name}")
            except Exception as e:
                print(f"❌ Failed to initialize Google Gemini: {str(e)}")
                self.model = None
        else:
            self.model = None
            print("⚠️ Warning: Google Gemini not configured. Using mock data.")
            print(f"   AI Enabled: {self.ai_enabled}")
            print(f"   API Key: {'✓' if self.api_key else '✗'}")
    
    def analyze(self, architecture: Dict[str, Any], context: str = None) -> Dict[str, Any]:
        """Extract business capabilities using AI"""
        
        if self.model is None:
            print("⚠️ AI model not available - returning mock data")
            return self._get_mock_analysis()
        
        if not self.ai_enabled:
            print("⚠️ AI disabled - returning mock data")
            return self._get_mock_analysis()
        
        try:
            # Prepare architecture data for AI
            arch_summary = self._prepare_architecture_summary(architecture)
            
            print(f"🤖 Calling Google Gemini API...")
            print(f"   Model: {self.model_name}")
            print(f"   Architecture components: {len(architecture.get('nodes', []))}")
            
            # Create the prompt
            system_instruction = """You are an expert software architect specializing in enterprise application analysis and modernization.

Your task is to analyze software architecture and extract:
1. Business capabilities - what business functions the system performs
2. Technical modules - how the system is organized
3. Architecture patterns - design patterns used
4. Technical debt - problems and risks
5. Modernization opportunities - how to improve the system

Provide concrete, specific insights based on the actual components and dependencies provided.
Always respond with valid JSON only."""

            prompt = self._create_analysis_prompt(arch_summary, context)
            full_prompt = f"{system_instruction}\n\n{prompt}"
            
            # Call Google Gemini API
            response = self.model.generate_content(full_prompt)
            
            # Parse response
            analysis_text = response.text
            print(f"✅ AI analysis received ({len(analysis_text)} chars)")
            
            # Clean and extract JSON from response
            analysis_text = self._clean_json_response(analysis_text)
            
            # Try to parse JSON
            try:
                analysis = json.loads(analysis_text)
                print(f"✅ JSON parsed successfully")
            except json.JSONDecodeError as json_err:
                print(f"❌ JSON parsing failed: {str(json_err)}")
                print(f"   Attempting to fix common JSON issues...")
                
                # Try to fix common JSON issues
                analysis_text = self._fix_json_issues(analysis_text)
                
                try:
                    analysis = json.loads(analysis_text)
                    print(f"✅ JSON fixed and parsed successfully")
                except json.JSONDecodeError:
                    print(f"❌ Could not fix JSON, using mock data")
                    return self._get_mock_analysis()
            
            # Validate and structure the response
            return self._structure_analysis(analysis)
            
        except Exception as e:
            print(f"❌ Error during AI analysis: {str(e)}")
            print(f"   Error type: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            print(f"   Falling back to mock analysis data")
            return self._get_mock_analysis()
    
    def _clean_json_response(self, text: str) -> str:
        """Clean and extract JSON from AI response"""
        # Remove markdown code blocks
        if "```json" in text:
            # Extract content between ```json and ```
            start = text.find("```json") + 7
            end = text.find("```", start)
            if end != -1:
                text = text[start:end].strip()
        elif "```" in text:
            # Extract content between ``` and ```
            start = text.find("```") + 3
            end = text.find("```", start)
            if end != -1:
                text = text[start:end].strip()
        
        # Remove any leading/trailing whitespace
        text = text.strip()
        
        # Find JSON object boundaries
        if not text.startswith("{"):
            # Try to find the first {
            start_idx = text.find("{")
            if start_idx != -1:
                text = text[start_idx:]
        
        if not text.endswith("}"):
            # Try to find the last }
            end_idx = text.rfind("}")
            if end_idx != -1:
                text = text[:end_idx + 1]
        
        return text
    
    def _fix_json_issues(self, text: str) -> str:
        """Attempt to fix common JSON formatting issues"""
        import re
        
        # Fix unterminated strings by adding closing quotes before newlines
        # This is a heuristic approach - may not work for all cases
        lines = text.split('\n')
        fixed_lines = []
        
        for line in lines:
            # Check if line has unbalanced quotes
            quote_count = line.count('"') - line.count('\\"')
            if quote_count % 2 != 0:
                # Odd number of quotes - try to fix
                # Add closing quote before comma or closing bracket
                line = re.sub(r'([^"]),\s*$', r'\1",', line)
                line = re.sub(r'([^"])\s*$', r'\1"', line)
            
            fixed_lines.append(line)
        
        text = '\n'.join(fixed_lines)
        
        # Remove trailing commas in arrays and objects
        text = re.sub(r',(\s*[}\]])', r'\1', text)
        
        # Fix common escape issues
        text = text.replace('\n', '\\n').replace('\r', '')
        
        return text
    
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
        """Create the analysis prompt for Gemini"""
        
        prompt = f"""You are an expert software architect analyzing a legacy application for modernization.

Analyze the following application architecture and provide a comprehensive analysis in JSON format.

CURRENT ARCHITECTURE:
{arch_summary}

Additional Context: {context if context else "Legacy .NET application requiring modernization assessment"}

Provide DETAILED analysis with:
1. Current architecture patterns and their issues
2. Recommended modern architecture (Clean Architecture, Microservices, etc.)
3. Specific refactoring steps
4. Technology upgrade paths

Please provide a JSON response with EXACTLY the following structure (do not add markdown formatting, just pure JSON):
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
    "current_architecture": {{
        "pattern": "Monolithic|Layered|N-Tier|etc",
        "description": "Description of current architecture",
        "layers": ["Layer1", "Layer2"],
        "issues": ["Issue1", "Issue2"],
        "coupling": "high|medium|low",
        "cohesion": "high|medium|low"
    }},
    "recommended_architecture": {{
        "pattern": "Clean Architecture|Microservices|Modular Monolith|etc",
        "description": "Description of recommended architecture",
        "layers": ["Layer1", "Layer2", "Layer3"],
        "benefits": ["Benefit1", "Benefit2"],
        "migration_steps": ["Step1", "Step2"]
    }},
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
6. Comparing current architecture with modern patterns

IMPORTANT INSTRUCTIONS:
- Return ONLY a valid JSON object
- Do NOT include any markdown formatting (no ```json or ``` tags)
- Do NOT include any explanatory text before or after the JSON
- Ensure all strings are properly escaped
- Ensure all quotes are properly closed
- Start your response with {{ and end with }}

Your entire response should be parseable by JSON.parse()."""
        return prompt
    
    def _structure_analysis(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and structure the AI response"""
        
        structured = {
            "capabilities": analysis.get("capabilities", []),
            "modules": analysis.get("modules", []),
            "current_architecture": analysis.get("current_architecture", {}),
            "recommended_architecture": analysis.get("recommended_architecture", {}),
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
                    "components": ["Repository", "DbContext"],
                    "purpose": "Database operations",
                    "technology": "Entity Framework"
                }
            ],
            "current_architecture": {
                "pattern": "Traditional N-Tier Layered Architecture",
                "description": "Classic 3-tier architecture with Presentation, Business Logic, and Data Access layers. Typical of legacy ASP.NET applications.",
                "layers": ["Presentation (Controllers)", "Business Logic (Services)", "Data Access (Repositories)", "Database"],
                "issues": [
                    "Tight coupling between layers",
                    "No clear separation of concerns",
                    "Business logic scattered across controllers and services",
                    "Direct database dependencies",
                    "Difficult to test in isolation",
                    "No domain-driven design"
                ],
                "coupling": "high",
                "cohesion": "low"
            },
            "recommended_architecture": {
                "pattern": "Clean Architecture with CQRS",
                "description": "Modern architecture with clear separation of concerns, following SOLID principles and domain-driven design patterns.",
                "layers": [
                    "Domain Layer (Entities, Value Objects, Domain Events)",
                    "Application Layer (Use Cases, Commands, Queries)",
                    "Infrastructure Layer (Repositories, External Services)",
                    "Presentation Layer (API Controllers, View Models)"
                ],
                "benefits": [
                    "Clear separation of concerns - each layer has single responsibility",
                    "Testability - easy to unit test business logic in isolation",
                    "Flexibility - can swap infrastructure without affecting domain",
                    "Maintainability - easier to understand and modify",
                    "Scalability - can scale individual components independently",
                    "Technology independence - domain doesn't depend on frameworks"
                ],
                "migration_steps": [
                    "1. Extract domain entities from data models",
                    "2. Create application layer with use cases/commands",
                    "3. Implement repository pattern with interfaces",
                    "4. Move business logic from controllers to application layer",
                    "5. Add dependency injection",
                    "6. Implement CQRS for complex operations",
                    "7. Add domain events for cross-cutting concerns"
                ]
            },
            "summary": "The application follows a traditional N-tier architecture common in legacy ASP.NET systems. While functional, it exhibits high coupling and low cohesion, making it difficult to test and maintain. Modernizing to Clean Architecture with CQRS would significantly improve testability, maintainability, and scalability while allowing for gradual migration.",
            "patterns_detected": [
                "MVC Pattern - Controllers handling HTTP requests",
                "Service Layer Pattern - Business logic in separate services",
                "Repository Pattern - Data access abstraction (though tightly coupled)",
                "Dependency Injection - Some use of DI container"
            ],
            "anti_patterns": [
                "God Objects - Controllers doing too much",
                "Anemic Domain Model - Models without behavior",
                "Service Locator - Direct service dependencies",
                "Shotgun Surgery - Changes require modifications in multiple places"
            ],
            "technical_debt": {
                "level": "medium",
                "areas": [
                    "Tight coupling between layers",
                    "Legacy .NET Framework (not .NET Core)",
                    "Limited automated test coverage",
                    "Mixed concerns in controllers",
                    "Direct database dependencies"
                ]
            },
            "modernization_opportunities": [
                "Migrate to .NET 8 LTS for better performance and support",
                "Implement Clean Architecture for better separation of concerns",
                "Add CQRS pattern for complex business operations",
                "Introduce domain-driven design principles",
                "Implement comprehensive test suite (unit, integration, E2E)",
                "Add API versioning and documentation (Swagger/OpenAPI)",
                "Containerize with Docker for better deployment",
                "Implement event-driven architecture for scalability"
            ]
        }
