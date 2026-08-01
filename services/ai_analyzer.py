from typing import Dict, List, Any
import json
import os
import google.generativeai as genai


class AIAvnalyzer:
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
    
    def analyze(self, architecture: Dict[str, Any], context: str = None, code_samples: List[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Extract business capabilities and architecture analysis using AI
        
        Args:
            architecture: Architecture graph data
            context: Optional context string
            code_samples: Optional list of actual code samples for deeper analysis
        """
        
        if self.model is None:
            print("⚠️ AI model not available - returning mock data")
            return self._get_mock_analysis()
        
        if not self.ai_enabled:
            print("⚠️ AI disabled - returning mock data")
            return self._get_mock_analysis()
        
        try:
            # Prepare architecture data for AI
            arch_summary = self._prepare_architecture_summary(architecture)
            
            # Prepare code samples if provided
            code_context = self._prepare_code_samples(code_samples) if code_samples else None
            
            print(f"🤖 Calling Google Gemini API...")
            print(f"   Model: {self.model_name}")
            print(f"   Architecture components: {len(architecture.get('nodes', []))}")
            if code_samples:
                print(f"   Code samples: {len(code_samples)}")
            
            # Create the prompt with code samples
            system_instruction = """You are an expert software architect specializing in enterprise application analysis and modernization.

Your task is to analyze software architecture AND actual source code to:
1. IDENTIFY the CURRENT architecture pattern used (e.g., N-Tier, MVC, Web Forms, etc.)
2. RECOMMEND a MODERN architecture pattern (e.g., Clean Architecture, Microservices, etc.)
3. Extract business capabilities - what business functions the system performs
4. Identify technical debt and anti-patterns
5. Provide specific modernization steps

You will be given:
- Architecture graph with components and dependencies
- ACTUAL SOURCE CODE samples from the legacy application

Analyze the REAL CODE to understand patterns, not just component names.
Always respond with valid JSON only."""

            prompt = self._create_enhanced_analysis_prompt(arch_summary, code_context, context)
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
    
    def _prepare_code_samples(self, code_samples: List[Dict[str, str]]) -> str:
        """Prepare code samples for AI analysis"""
        if not code_samples:
            return None
        
        code_context = "=== ACTUAL SOURCE CODE SAMPLES ===\n\n"
        
        for i, sample in enumerate(code_samples[:8], 1):  # Limit to 8 samples
            code_context += f"--- Sample {i}: {sample.get('file_path', 'Unknown')} ---\n"
            code_context += f"File Type: {sample.get('file_type', 'unknown')}\n"
            code_context += f"Code:\n{sample.get('code', '')}\n\n"
        
        return code_context
    
    def _create_enhanced_analysis_prompt(self, arch_summary: str, code_context: str = None, user_context: str = None) -> str:
        """Create enhanced analysis prompt with actual code"""
        
        prompt = f"""You are analyzing a LEGACY .NET application for modernization.

ARCHITECTURE OVERVIEW:
{arch_summary}

"""
        
        if code_context:
            prompt += f"""{code_context}

"""
        
        prompt += f"""Additional Context: {user_context if user_context else "Legacy .NET application requiring modernization assessment"}

Your task is to:
1. **IDENTIFY THE CURRENT ARCHITECTURE** used in this legacy application by analyzing the actual code
2. **RECOMMEND A MODERN ARCHITECTURE** suitable for migration
3. Identify business capabilities and modules
4. Detect technical debt and anti-patterns
5. Provide specific modernization roadmap

IMPORTANT: Analyze the ACTUAL CODE provided above, not just component names!

Provide a JSON response with EXACTLY the following structure:

{{
    "current_architecture": {{
        "pattern": "Detected pattern name (e.g., Traditional N-Tier, ASP.NET MVC, Web Forms, etc.)",
        "description": "Detailed description of the CURRENT architecture based on actual code analysis",
        "layers": ["List of layers detected in current architecture"],
        "framework_version": "Detected .NET Framework version",
        "issues": [
            "Issue 1 found in current architecture",
            "Issue 2 found in current architecture"
        ],
        "coupling": "high|medium|low",
        "cohesion": "high|medium|low",
        "evidence_from_code": [
            "Specific code evidence 1",
            "Specific code evidence 2"
        ]
    }},
    "recommended_architecture": {{
        "pattern": "Recommended modern pattern (e.g., Clean Architecture, Microservices, Modular Monolith, etc.)",
        "description": "Detailed description of recommended architecture",
        "layers": ["Layer 1", "Layer 2", "Layer 3"],
        "benefits": [
            "Benefit 1 of recommended architecture",
            "Benefit 2 of recommended architecture"
        ],
        "migration_complexity": "high|medium|low",
        "migration_steps": [
            "Step 1 for migration",
            "Step 2 for migration",
            "Step 3 for migration"
        ],
        "technology_stack": {{
            "framework": "Recommended framework",
            "patterns": ["Pattern 1", "Pattern 2"],
            "tools": ["Tool 1", "Tool 2"]
        }}
    }},
    "capabilities": [
        {{
            "id": "bc1",
            "name": "Business Capability Name",
            "description": "What this capability does based on code analysis",
            "modules": ["Module1", "Module2"],
            "criticality": "high|medium|low",
            "complexity": "high|medium|low"
        }}
    ],
    "modules": [
        {{
            "name": "Module Name",
            "components": ["Component1", "Component2"],
            "purpose": "Purpose of this module",
            "technology": "Technology used",
            "modernization_priority": "high|medium|low"
        }}
    ],
    "patterns_detected": [
        "Design Pattern 1 found in code",
        "Design Pattern 2 found in code"
    ],
    "anti_patterns": [
        {{
            "name": "Anti-pattern name",
            "description": "Description with code evidence",
            "severity": "high|medium|low",
            "impact": "Impact on system"
        }}
    ],
    "technical_debt": {{
        "level": "high|medium|low",
        "areas": ["Debt area 1", "Debt area 2"],
        "estimated_effort": "Effort to address in weeks"
    }},
    "modernization_opportunities": [
        {{
            "opportunity": "Modernization opportunity",
            "benefit": "Expected benefit",
            "effort": "Implementation effort",
            "priority": "high|medium|low"
        }}
    ],
    "summary": "Executive summary of current vs recommended architecture"
}}

CRITICAL INSTRUCTIONS:
- Base your analysis on ACTUAL CODE provided, not assumptions
- CLEARLY identify the CURRENT legacy architecture pattern
- CLEARLY recommend a MODERN architecture pattern
- Provide SPECIFIC evidence from the code samples
- Return ONLY valid JSON (no markdown, no explanations outside JSON)
- Start response with {{ and end with }}
- Ensure all strings are properly escaped"""
        
        return prompt
    
    def _create_analysis_prompt(self, arch_summary: str, context: str = None) -> str:
        """Create the analysis prompt for Gemini (fallback without code samples)"""
        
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
    
    def generate_recommendations(self, architecture: Dict[str, Any], ai_analysis: Dict[str, Any] = None, code_samples: List[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Generate AI-powered modernization recommendations based on architecture analysis
        
        Args:
            architecture: Architecture graph data with detected patterns
            ai_analysis: Optional existing AI analysis results
            code_samples: Optional code samples for deeper analysis
        """
        
        if self.model is None or not self.ai_enabled:
            print("⚠️ AI model not available - returning mock recommendations")
            return self._get_mock_recommendations()
        
        try:
            # Prepare context for AI
            current_arch = ai_analysis.get("current_architecture", {}) if ai_analysis else {}
            recommended_arch = ai_analysis.get("recommended_architecture", {}) if ai_analysis else {}
            patterns = architecture.get("architecture_patterns", {})
            
            context_data = {
                "current_architecture": current_arch.get("pattern", "Unknown"),
                "detected_patterns": patterns.get("detected_patterns", []),
                "framework_versions": patterns.get("framework_versions", {}),
                "anti_patterns": ai_analysis.get("anti_patterns", []) if ai_analysis else [],
                "technical_debt": ai_analysis.get("technical_debt", {}) if ai_analysis else {},
                "modernization_signals": patterns.get("modernization_signals", {})
            }
            
            print(f"🤖 Generating AI-powered recommendations...")
            print(f"   Current Architecture: {context_data['current_architecture']}")
            
            # Create prompt for recommendations
            prompt = self._create_recommendations_prompt(context_data, recommended_arch, code_samples)
            
            # Call Google Gemini API
            response = self.model.generate_content(prompt)
            
            # Parse response
            recommendations_text = response.text
            print(f"✅ AI recommendations received ({len(recommendations_text)} chars)")
            
            # Clean and extract JSON
            recommendations_text = self._clean_json_response(recommendations_text)
            
            # Try to parse JSON
            try:
                recommendations = json.loads(recommendations_text)
                print(f"✅ Recommendations JSON parsed successfully")
            except json.JSONDecodeError as json_err:
                print(f"❌ JSON parsing failed: {str(json_err)}")
                print(f"   Attempting to fix JSON issues...")
                
                recommendations_text = self._fix_json_issues(recommendations_text)
                
                try:
                    recommendations = json.loads(recommendations_text)
                    print(f"✅ JSON fixed and parsed successfully")
                except json.JSONDecodeError:
                    print(f"❌ Could not fix JSON, using mock recommendations")
                    return self._get_mock_recommendations()
            
            return self._structure_recommendations(recommendations)
            
        except Exception as e:
            print(f"❌ Error generating recommendations: {str(e)}")
            import traceback
            traceback.print_exc()
            print(f"   Falling back to mock recommendations")
            return self._get_mock_recommendations()
    
    def _create_recommendations_prompt(self, context_data: Dict[str, Any], recommended_arch: Dict[str, Any], code_samples: List[Dict[str, str]] = None) -> str:
        """Create prompt for generating recommendations"""
        
        prompt = f"""You are an expert software architect creating a PRACTICAL modernization roadmap for a legacy .NET application.

CURRENT STATE:
- Architecture: {context_data.get('current_architecture', 'Unknown')}
- Framework: {json.dumps(context_data.get('framework_versions', {}), indent=2)}
- Detected Patterns: {json.dumps([p.get('name') for p in context_data.get('detected_patterns', [])], indent=2)}
- Anti-Patterns: {json.dumps([a.get('name') for a in context_data.get('anti_patterns', [])[:5]], indent=2)}
- Technical Debt Level: {context_data.get('technical_debt', {}).get('level', 'Unknown')}
- Modernization Priority: {context_data.get('modernization_signals', {}).get('priority', 'Unknown')}

RECOMMENDED ARCHITECTURE:
{json.dumps(recommended_arch, indent=2) if recommended_arch else "To be determined based on analysis"}

Generate SPECIFIC, ACTIONABLE recommendations in three categories:

1. QUICK WINS - Low effort, high impact improvements (1-4 weeks each)
2. REFACTORING - Medium to high effort improvements (4-12 weeks each)  
3. MODERNIZATION PATH - Phased migration plan with timeline

Return a JSON response with EXACTLY this structure:

{{
    "quick_wins": [
        {{
            "id": "qw1",
            "title": "Short descriptive title",
            "effort": "low|medium|high",
            "impact": "low|medium|high|very_high",
            "priority": "high|medium|low",
            "description": "Detailed description of what to do and why",
            "benefits": ["Benefit 1", "Benefit 2"],
            "steps": ["Step 1", "Step 2"],
            "estimated_hours": 40,
            "risk": "low|medium|high"
        }}
    ],
    "refactoring": [
        {{
            "id": "ref1",
            "title": "Refactoring title",
            "effort": "medium|high|very_high",
            "impact": "medium|high|very_high",
            "priority": "high|medium|low",
            "description": "What to refactor and why",
            "benefits": ["Benefit 1", "Benefit 2"],
            "steps": ["Step 1", "Step 2"],
            "estimated_weeks": 8,
            "dependencies": ["qw1"],
            "risk": "medium|high"
        }}
    ],
    "modernization_path": [
        {{
            "phase": 1,
            "title": "Phase name",
            "duration_weeks": 4,
            "description": "What happens in this phase",
            "items": ["qw1", "qw2"],
            "deliverables": ["Deliverable 1", "Deliverable 2"],
            "success_criteria": ["Criterion 1", "Criterion 2"]
        }}
    ],
    "total_estimated_effort": {{
        "quick_wins_hours": 120,
        "refactoring_weeks": 24,
        "total_timeline_months": 6
    }},
    "priority_order": ["qw1", "qw2", "ref1", "ref2"],
    "key_recommendations": [
        "Most important recommendation 1",
        "Most important recommendation 2"
    ]
}}

IMPORTANT GUIDELINES:
- Base recommendations on ACTUAL detected patterns and anti-patterns
- Make recommendations SPECIFIC to the current architecture
- Prioritize based on technical debt and modernization signals
- Include realistic effort estimates
- Consider dependencies between items
- Focus on practical, achievable improvements
- Return ONLY valid JSON (no markdown, no explanations outside JSON)

Your entire response must be valid JSON starting with {{ and ending with }}"""
        
        return prompt
    
    def _structure_recommendations(self, recommendations: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and structure recommendations response"""
        
        structured = {
            "quick_wins": recommendations.get("quick_wins", []),
            "refactoring": recommendations.get("refactoring", []),
            "modernization_path": recommendations.get("modernization_path", []),
            "total_estimated_effort": recommendations.get("total_estimated_effort", {}),
            "priority_order": recommendations.get("priority_order", []),
            "key_recommendations": recommendations.get("key_recommendations", [])
        }
        
        return structured
    
    def _get_mock_recommendations(self) -> Dict[str, Any]:
        """Return mock recommendations when AI is not available"""
        return {
            "quick_wins": [
                {
                    "id": "qw1",
                    "title": "Enable Code Analysis & Fix Critical Warnings",
                    "effort": "low",
                    "impact": "medium",
                    "priority": "high",
                    "description": "Enable static code analysis tools (Roslyn analyzers) and fix critical warnings to improve code quality immediately",
                    "benefits": [
                        "Identify potential bugs early",
                        "Improve code maintainability",
                        "Establish quality baseline"
                    ],
                    "steps": [
                        "Add Roslyn analyzers NuGet packages",
                        "Configure ruleset for critical warnings",
                        "Fix top 10 critical issues",
                        "Add pre-commit hooks"
                    ],
                    "estimated_hours": 40,
                    "risk": "low"
                },
                {
                    "id": "qw2",
                    "title": "Add Dependency Injection Container",
                    "effort": "low",
                    "impact": "high",
                    "priority": "high",
                    "description": "Replace direct instantiation with DI container to improve testability and decouple dependencies",
                    "benefits": [
                        "Easier unit testing",
                        "Better separation of concerns",
                        "Flexible dependency management"
                    ],
                    "steps": [
                        "Add DI container (Microsoft.Extensions.DependencyInjection)",
                        "Register services in Startup",
                        "Refactor constructors to use injection",
                        "Remove direct 'new' instantiations"
                    ],
                    "estimated_hours": 60,
                    "risk": "low"
                },
                {
                    "id": "qw3",
                    "title": "Migrate to Entity Framework Core",
                    "effort": "medium",
                    "impact": "high",
                    "priority": "medium",
                    "description": "Upgrade from EF 6 to EF Core for better performance, cross-platform support, and modern features",
                    "benefits": [
                        "Better performance",
                        "Cross-platform compatibility",
                        "Active development and support"
                    ],
                    "steps": [
                        "Install EF Core packages",
                        "Update DbContext configuration",
                        "Migrate entity configurations",
                        "Test all database operations"
                    ],
                    "estimated_hours": 80,
                    "risk": "medium"
                }
            ],
            "refactoring": [
                {
                    "id": "ref1",
                    "title": "Implement Repository Pattern Properly",
                    "effort": "medium",
                    "impact": "high",
                    "priority": "high",
                    "description": "Create proper repository interfaces and implementations to abstract data access and enable testing",
                    "benefits": [
                        "Testable data access layer",
                        "Separation of concerns",
                        "Easier to swap data sources"
                    ],
                    "steps": [
                        "Define repository interfaces in domain layer",
                        "Implement repositories in infrastructure",
                        "Add unit of work pattern",
                        "Update services to use repositories"
                    ],
                    "estimated_weeks": 4,
                    "dependencies": ["qw2"],
                    "risk": "medium"
                },
                {
                    "id": "ref2",
                    "title": "Extract Domain Layer",
                    "effort": "high",
                    "impact": "very_high",
                    "priority": "high",
                    "description": "Create a separate domain layer with business entities, value objects, and domain logic following DDD principles",
                    "benefits": [
                        "Clear business logic separation",
                        "Technology-independent domain",
                        "Better testability and maintainability"
                    ],
                    "steps": [
                        "Create Domain project/folder",
                        "Extract entities from data models",
                        "Identify and create value objects",
                        "Move business logic to domain",
                        "Define domain interfaces"
                    ],
                    "estimated_weeks": 8,
                    "dependencies": ["ref1"],
                    "risk": "medium"
                },
                {
                    "id": "ref3",
                    "title": "Implement CQRS Pattern",
                    "effort": "high",
                    "impact": "high",
                    "priority": "medium",
                    "description": "Separate read and write operations using CQRS to optimize performance and scalability",
                    "benefits": [
                        "Optimized read/write operations",
                        "Better scalability",
                        "Clearer separation of concerns"
                    ],
                    "steps": [
                        "Install MediatR library",
                        "Create Commands and Queries",
                        "Implement handlers",
                        "Update controllers to use mediator"
                    ],
                    "estimated_weeks": 6,
                    "dependencies": ["ref2"],
                    "risk": "medium"
                }
            ],
            "modernization_path": [
                {
                    "phase": 1,
                    "title": "Foundation & Quick Wins",
                    "duration_weeks": 4,
                    "description": "Establish foundation for modernization with quick wins and immediate improvements",
                    "items": ["qw1", "qw2", "qw3"],
                    "deliverables": [
                        "DI container implemented",
                        "EF Core migration completed",
                        "Code analysis enabled"
                    ],
                    "success_criteria": [
                        "All services use dependency injection",
                        "EF Core working in production",
                        "Zero critical code warnings"
                    ]
                },
                {
                    "phase": 2,
                    "title": "Architecture Refactoring",
                    "duration_weeks": 12,
                    "description": "Refactor to proper layered architecture with repository pattern and domain layer",
                    "items": ["ref1", "ref2"],
                    "deliverables": [
                        "Repository pattern implemented",
                        "Domain layer extracted",
                        "Business logic separated"
                    ],
                    "success_criteria": [
                        "80% unit test coverage of domain layer",
                        "No direct database dependencies in business logic",
                        "All repositories have interfaces"
                    ]
                },
                {
                    "phase": 3,
                    "title": "Advanced Patterns & Optimization",
                    "duration_weeks": 8,
                    "description": "Implement advanced patterns like CQRS and optimize for performance",
                    "items": ["ref3"],
                    "deliverables": [
                        "CQRS implemented for complex operations",
                        "Performance optimizations applied",
                        "Comprehensive test suite"
                    ],
                    "success_criteria": [
                        "50% improvement in read operation performance",
                        "All business operations use commands/queries",
                        "Integration tests passing"
                    ]
                },
                {
                    "phase": 4,
                    "title": "Migration to .NET 8",
                    "duration_weeks": 8,
                    "description": "Migrate the entire application to .NET 8 and ASP.NET Core",
                    "items": [],
                    "deliverables": [
                        ".NET 8 migration completed",
                        "ASP.NET Core implementation",
                        "Production deployment"
                    ],
                    "success_criteria": [
                        "Application running on .NET 8",
                        "All tests passing",
                        "Performance meets or exceeds baseline"
                    ]
                }
            ],
            "total_estimated_effort": {
                "quick_wins_hours": 180,
                "refactoring_weeks": 18,
                "total_timeline_months": 8
            },
            "priority_order": ["qw2", "qw1", "qw3", "ref1", "ref2", "ref3"],
            "key_recommendations": [
                "Start with dependency injection (qw2) as it enables everything else",
                "Migrate to EF Core early (qw3) to avoid dual maintenance",
                "Focus on domain layer extraction (ref2) as the foundation for clean architecture",
                "Plan .NET 8 migration as final step after architecture is solid"
            ]
        }
