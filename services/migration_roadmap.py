from typing import Dict, List, Any
import os
import google.generativeai as genai
import json
from datetime import datetime, timedelta


class MigrationRoadmapGenerator:
    """Generate detailed migration roadmap"""
    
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
                print(f"✅ Migration Roadmap Generator initialized with {self.model_name}")
            except Exception as e:
                print(f"❌ Failed to initialize Gemini for Roadmap: {str(e)}")
                self.model = None
        else:
            self.model = None
            print("⚠️ Warning: Migration Roadmap Generator using template-based approach")
    
    def generate(self,
                 architecture: Dict[str, Any],
                 business_rules: Dict[str, Any],
                 effort_estimate: Dict[str, Any],
                 ai_analysis: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate comprehensive migration roadmap"""
        
        # Try AI-based generation first if available
        if self.model and self.ai_enabled:
            try:
                print("🤖 Generating migration roadmap with AI...")
                ai_roadmap = self._generate_with_ai(
                    architecture=architecture,
                    business_rules=business_rules,
                    effort_estimate=effort_estimate,
                    ai_analysis=ai_analysis
                )
                if ai_roadmap:
                    print("✅ AI-generated migration roadmap ready!")
                    return ai_roadmap
            except Exception as e:
                print(f"⚠️ AI generation failed: {str(e)}, falling back to template-based approach")
        
        # Fallback to template-based generation
        print("📋 Generating migration roadmap with templates...")
        return self._generate_template_based(architecture, business_rules, effort_estimate, ai_analysis)
    
    def _generate_with_ai(self,
                          architecture: Dict[str, Any],
                          business_rules: Dict[str, Any],
                          effort_estimate: Dict[str, Any],
                          ai_analysis: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate migration roadmap using AI"""
        
        prompt = self._create_roadmap_prompt(architecture, business_rules, effort_estimate, ai_analysis)
        
        try:
            response = self.model.generate_content(prompt)
            roadmap_text = response.text
            
            # Clean and parse JSON
            roadmap_text = roadmap_text.strip()
            if roadmap_text.startswith("```json"):
                roadmap_text = roadmap_text[7:]
            if roadmap_text.startswith("```"):
                roadmap_text = roadmap_text[3:]
            if roadmap_text.endswith("```"):
                roadmap_text = roadmap_text[:-3]
            roadmap_text = roadmap_text.strip()
            
            roadmap_data = json.loads(roadmap_text)
            
            # Validate and structure the response
            return self._structure_ai_roadmap(roadmap_data)
            
        except json.JSONDecodeError as e:
            print(f"⚠️ JSON parsing error in AI roadmap: {str(e)}")
            return None
        except Exception as e:
            print(f"⚠️ AI roadmap generation error: {str(e)}")
            return None
    
    def _create_roadmap_prompt(self,
                               architecture: Dict[str, Any],
                               business_rules: Dict[str, Any],
                               effort_estimate: Dict[str, Any],
                               ai_analysis: Dict[str, Any] = None) -> str:
        """Create prompt for AI roadmap generation"""
        
        # Prepare architecture summary
        arch_summary = {
            "detected_patterns": architecture.get("architecture_patterns", {}).get("detected_patterns", []),
            "layers": architecture.get("layers", []),
            "node_count": len(architecture.get("nodes", [])),
            "complexity": architecture.get("metrics", {}).get("cyclic_complexity", 0),
            "anti_patterns": architecture.get("architecture_patterns", {}).get("anti_patterns", [])
        }
        
        # Prepare current and recommended architecture
        current_arch = ai_analysis.get("current_architecture", {}) if ai_analysis else {}
        recommended_arch = ai_analysis.get("recommended_architecture", {}) if ai_analysis else {}
        
        # Prepare business rules summary
        business_summary = {
            "total_rules": len(business_rules.get("business_rules", [])),
            "externalizable": len(business_rules.get("externalization_candidates", [])),
            "critical_rules": [r for r in business_rules.get("business_rules", []) if r.get("criticality") == "high"]
        }
        
        # Prepare effort summary
        effort_summary = {
            "total_weeks": effort_estimate.get("time_estimates", {}).get("scenarios", {}).get("medium_team", {}).get("weeks", 20),
            "story_points": effort_estimate.get("story_points", {}).get("total", 0),
            "risks": effort_estimate.get("risks", [])
        }
        
        prompt = f"""You are an expert software architect specializing in legacy .NET application modernization.

Based on the analysis below, generate a comprehensive, realistic migration roadmap tailored to this specific application.

## Current Architecture Analysis
{json.dumps(arch_summary, indent=2)}

## Current Architecture Pattern
{json.dumps(current_arch, indent=2) if current_arch else "Not analyzed"}

## Recommended Target Architecture
{json.dumps(recommended_arch, indent=2) if recommended_arch else "Not analyzed"}

## Business Rules Analysis
{json.dumps(business_summary, indent=2)}

## Effort Estimate
{json.dumps(effort_summary, indent=2)}

## Instructions
Generate a migration roadmap with the following structure in valid JSON format:

1. **Migration Strategy**: Choose between "strangler_fig", "big_bang", or "phased_migration" based on:
   - Code complexity (cyclic_complexity: {arch_summary.get('complexity', 0)})
   - System size ({arch_summary.get('node_count', 0)} nodes)
   - Anti-patterns found: {len(arch_summary.get('anti_patterns', []))}
   Provide rationale and detailed advantages/challenges.

2. **Modernization Steps**: Generate 8-12 ordered steps tailored to THIS codebase. Each step must include:
   - Order number
   - Category (preparation, analysis, foundation, database, architecture, api, business_logic, performance, deployment, training)
   - Title and description specific to detected patterns
   - 3-5 concrete tasks addressing the specific anti-patterns and issues found
   - Dependencies (array of step numbers)
   - Estimated duration in weeks
   - Priority (critical/high/medium/low)

3. **Technology Stack**: Recommend specific technologies based on detected patterns:
   - Target framework (e.g., .NET 8, ASP.NET Core)
   - Database (consider current usage)
   - API technology
   - Frontend framework (if applicable)
   - Cloud platform
   - DevOps tools
   - Monitoring and logging

4. **Parallel Run Strategy**: How to run old and new systems side-by-side during migration

5. **Rollback Plan**: Detailed rollback procedures for each phase

6. **Success Metrics**: KPIs to measure migration success (technical, business, cost metrics)

7. **Timeline**: Break down the {effort_summary.get('total_weeks', 20)} weeks into phases

8. **Critical Path**: Identify bottleneck tasks that cannot be delayed

IMPORTANT: 
- Base ALL recommendations on the ACTUAL detected patterns and anti-patterns
- Reference specific issues found in the code (God Classes, circular dependencies, etc.)
- Make the roadmap realistic and achievable
- Provide concrete, actionable steps, not generic advice
- Return ONLY valid JSON, no markdown formatting

Return the response in this exact JSON structure:
{{
  "strategy": {{
    "recommended_approach": "strangler_fig|big_bang|phased_migration",
    "details": {{
      "name": "Strategy Name",
      "description": "...",
      "advantages": ["..."],
      "challenges": ["..."],
      "best_for": "...",
      "rationale": "..."
    }}
  }},
  "modernization_steps": [
    {{
      "order": 1,
      "category": "preparation",
      "title": "...",
      "description": "...",
      "tasks": ["...", "..."],
      "dependencies": [],
      "estimated_duration": "X weeks",
      "priority": "critical"
    }}
  ],
  "technology_stack": {{
    "backend": {{
      "framework": "...",
      "language_version": "...",
      "rationale": "..."
    }},
    "database": {{
      "primary": "...",
      "orm": "...",
      "migration_tools": ["..."]
    }},
    "frontend": {{}},
    "cloud": {{}},
    "devops": {{}},
    "observability": {{}}
  }},
  "parallel_run_strategy": {{
    "approach": "...",
    "duration": "...",
    "components": []
  }},
  "rollback_plan": {{
    "strategies": [],
    "checkpoints": []
  }},
  "success_metrics": {{
    "technical_metrics": [],
    "business_metrics": [],
    "cost_metrics": []
  }},
  "timeline": {{
    "total_weeks": {effort_summary.get('total_weeks', 20)},
    "phases": []
  }},
  "critical_path": {{
    "description": "...",
    "steps": [],
    "recommendations": []
  }}
}}"""
        
        return prompt
    
    def _structure_ai_roadmap(self, ai_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and structure AI-generated roadmap"""
        
        return {
            "strategy": ai_data.get("strategy", {}),
            "modernization_steps": ai_data.get("modernization_steps", []),
            "technology_stack": ai_data.get("technology_stack", {}),
            "parallel_run_strategy": ai_data.get("parallel_run_strategy", {}),
            "rollback_plan": ai_data.get("rollback_plan", {}),
            "success_metrics": ai_data.get("success_metrics", {}),
            "timeline": ai_data.get("timeline", {}),
            "critical_path": ai_data.get("critical_path", {})
        }
    
    def _generate_template_based(self,
                                 architecture: Dict[str, Any],
                                 business_rules: Dict[str, Any],
                                 effort_estimate: Dict[str, Any],
                                 ai_analysis: Dict[str, Any] = None) -> Dict[str, Any]:
        """Fallback template-based generation"""
        
        # Generate migration strategy
        strategy = self._determine_migration_strategy(architecture)
        
        # Generate modernization steps
        modernization_steps = self._generate_modernization_steps(architecture, ai_analysis)
        
        # Generate technology recommendations
        tech_recommendations = self._generate_tech_recommendations(architecture, ai_analysis)
        
        # Generate parallel run strategy
        parallel_strategy = self._generate_parallel_strategy(business_rules)
        
        # Generate rollback plan
        rollback_plan = self._generate_rollback_plan()
        
        # Generate success metrics
        success_metrics = self._generate_success_metrics()
        
        # Generate timeline
        timeline = self._generate_timeline(effort_estimate)
        
        return {
            "strategy": strategy,
            "modernization_steps": modernization_steps,
            "technology_stack": tech_recommendations,
            "parallel_run_strategy": parallel_strategy,
            "rollback_plan": rollback_plan,
            "success_metrics": success_metrics,
            "timeline": timeline,
            "critical_path": self._identify_critical_path(modernization_steps)
        }
    
    def _determine_migration_strategy(self, architecture: Dict[str, Any]) -> Dict[str, Any]:
        """Determine best migration strategy"""
        
        node_count = len(architecture.get("nodes", []))
        complexity = architecture.get("metrics", {}).get("cyclic_complexity", 0)
        
        # Decision logic
        if complexity > 10:
            approach = "strangler_fig"
            rationale = "High complexity suggests gradual replacement"
        elif node_count < 20 and complexity < 3:
            approach = "big_bang"
            rationale = "Small, low-complexity codebase suitable for complete migration"
        else:
            approach = "phased_migration"
            rationale = "Moderate size and health suggest incremental migration"
        
        strategies = {
            "strangler_fig": {
                "name": "Strangler Fig Pattern",
                "description": "Gradually replace legacy system by building new functionality alongside",
                "advantages": [
                    "Lower risk - legacy continues running",
                    "Incremental value delivery",
                    "Easy rollback at any point",
                    "Learn and adapt as you go"
                ],
                "challenges": [
                    "Longer overall timeline",
                    "Need to maintain two systems temporarily",
                    "Complex routing/integration layer",
                    "Potential data synchronization issues"
                ],
                "best_for": "Large, complex, mission-critical systems"
            },
            "big_bang": {
                "name": "Big Bang Migration",
                "description": "Complete migration in single cutover",
                "advantages": [
                    "Faster completion",
                    "Clean break from legacy",
                    "No dual maintenance",
                    "Simpler architecture"
                ],
                "challenges": [
                    "Higher risk",
                    "Requires extensive testing",
                    "Longer preparation period",
                    "Difficult rollback"
                ],
                "best_for": "Small to medium systems with good code health"
            },
            "phased_migration": {
                "name": "Phased Migration",
                "description": "Migrate in logical modules/phases with clear boundaries",
                "advantages": [
                    "Balanced risk",
                    "Regular value delivery",
                    "Manageable scope per phase",
                    "Clear progress tracking"
                ],
                "challenges": [
                    "Need clear module boundaries",
                    "Integration complexity",
                    "Medium-term dual maintenance",
                    "Data consistency management"
                ],
                "best_for": "Medium to large modular systems"
            }
        }
        
        selected = strategies[approach]
        selected["recommended"] = True
        selected["rationale"] = rationale
        
        return {
            "recommended_approach": approach,
            "details": selected,
            "alternatives": {k: v for k, v in strategies.items() if k != approach}
        }
    
    def _generate_modernization_steps(self, architecture: Dict[str, Any], ai_analysis: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Generate ordered modernization steps"""
        
        layers = architecture.get("layers", [])
        nodes = architecture.get("nodes", [])
        
        steps = [
            {
                "order": 1,
                "category": "preparation",
                "title": "Set Up Modern Development Environment",
                "description": "Establish development, CI/CD, and testing infrastructure",
                "tasks": [
                    "Set up version control (Git)",
                    "Configure CI/CD pipeline",
                    "Set up automated testing framework",
                    "Configure code quality tools",
                    "Set up development and staging environments"
                ],
                "dependencies": [],
                "estimated_duration": "1-2 weeks",
                "priority": "critical"
            },
            {
                "order": 2,
                "category": "analysis",
                "title": "Comprehensive Code Analysis",
                "description": "Deep dive into existing codebase to understand all dependencies",
                "tasks": [
                    "Map all database dependencies",
                    "Document external API integrations",
                    "Identify shared libraries and utilities",
                    "Document configuration and environment variables",
                    "Create data flow diagrams"
                ],
                "dependencies": [1],
                "estimated_duration": "2-3 weeks",
                "priority": "critical"
            },
            {
                "order": 3,
                "category": "foundation",
                "title": "Break Circular Dependencies",
                "description": "Refactor code to remove circular dependencies",
                "tasks": [
                    "Identify all circular dependencies",
                    "Apply dependency inversion principle",
                    "Introduce interfaces where needed",
                    "Refactor shared state",
                    "Validate with dependency analyzer"
                ],
                "dependencies": [2],
                "estimated_duration": "2-4 weeks",
                "priority": "high"
            },
            {
                "order": 4,
                "category": "foundation",
                "title": "Add Comprehensive Test Coverage",
                "description": "Build safety net before making major changes",
                "tasks": [
                    "Write unit tests for business logic",
                    "Create integration tests for APIs",
                    "Add end-to-end tests for critical flows",
                    "Set up test data management",
                    "Achieve minimum 70% code coverage"
                ],
                "dependencies": [3],
                "estimated_duration": "3-5 weeks",
                "priority": "critical"
            },
            {
                "order": 5,
                "category": "database",
                "title": "Modernize Data Layer",
                "description": "Update database access patterns and schema",
                "tasks": [
                    "Introduce repository pattern",
                    "Implement Entity Framework Core (or modern ORM)",
                    "Optimize database queries",
                    "Add database migration scripts",
                    "Implement caching strategy"
                ],
                "dependencies": [4],
                "estimated_duration": "3-4 weeks",
                "priority": "high"
            },
            {
                "order": 6,
                "category": "architecture",
                "title": "Introduce Clean Architecture",
                "description": "Separate concerns into clear layers",
                "tasks": [
                    "Create domain layer (entities, business rules)",
                    "Create application layer (use cases)",
                    "Create infrastructure layer (data access, external services)",
                    "Create presentation layer (API, UI)",
                    "Implement dependency injection"
                ],
                "dependencies": [5],
                "estimated_duration": "4-6 weeks",
                "priority": "high"
            },
            {
                "order": 7,
                "category": "api",
                "title": "Modernize API Layer",
                "description": "Build modern REST/GraphQL APIs",
                "tasks": [
                    "Design RESTful API contracts",
                    "Implement API versioning",
                    "Add API documentation (Swagger/OpenAPI)",
                    "Implement authentication/authorization",
                    "Add rate limiting and throttling"
                ],
                "dependencies": [6],
                "estimated_duration": "3-4 weeks",
                "priority": "high"
            },
            {
                "order": 8,
                "category": "business_logic",
                "title": "Externalize Business Rules",
                "description": "Move business rules to configuration or rules engine",
                "tasks": [
                    "Identify externalizable rules",
                    "Choose rules engine or configuration approach",
                    "Implement rules externalization",
                    "Create rules management UI",
                    "Test rule changes without deployment"
                ],
                "dependencies": [6],
                "estimated_duration": "2-3 weeks",
                "priority": "medium"
            },
            {
                "order": 9,
                "category": "performance",
                "title": "Performance Optimization",
                "description": "Optimize application performance",
                "tasks": [
                    "Identify performance bottlenecks",
                    "Implement caching strategy",
                    "Optimize database queries",
                    "Add async/await for I/O operations",
                    "Implement load balancing"
                ],
                "dependencies": [7],
                "estimated_duration": "2-3 weeks",
                "priority": "medium"
            },
            {
                "order": 10,
                "category": "security",
                "title": "Security Hardening",
                "description": "Implement modern security practices",
                "tasks": [
                    "Implement OAuth 2.0/OpenID Connect",
                    "Add input validation and sanitization",
                    "Implement CORS policies",
                    "Add security headers",
                    "Conduct security audit"
                ],
                "dependencies": [7],
                "estimated_duration": "2-3 weeks",
                "priority": "high"
            },
            {
                "order": 11,
                "category": "observability",
                "title": "Add Observability",
                "description": "Implement logging, monitoring, and tracing",
                "tasks": [
                    "Implement structured logging",
                    "Add application metrics",
                    "Implement distributed tracing",
                    "Set up monitoring dashboards",
                    "Configure alerting"
                ],
                "dependencies": [9, 10],
                "estimated_duration": "2 weeks",
                "priority": "medium"
            },
            {
                "order": 12,
                "category": "deployment",
                "title": "Containerization & Cloud Deployment",
                "description": "Containerize and deploy to cloud",
                "tasks": [
                    "Create Dockerfile",
                    "Set up Kubernetes/container orchestration",
                    "Configure cloud infrastructure",
                    "Implement blue-green deployment",
                    "Set up disaster recovery"
                ],
                "dependencies": [11],
                "estimated_duration": "2-3 weeks",
                "priority": "high"
            }
        ]
        
        return steps
    
    def _generate_tech_recommendations(self, architecture: Dict[str, Any], ai_analysis: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate technology stack recommendations"""
        
        return {
            "backend": {
                "framework": {
                    "recommended": ".NET 8.0 (LTS)",
                    "alternatives": [".NET 9.0", "ASP.NET Core"],
                    "rationale": "Long-term support, excellent performance, modern features"
                },
                "architecture": {
                    "recommended": "Clean Architecture + CQRS",
                    "alternatives": ["Vertical Slice Architecture", "Onion Architecture"],
                    "rationale": "Clear separation of concerns, testability, maintainability"
                },
                "orm": {
                    "recommended": "Entity Framework Core 8",
                    "alternatives": ["Dapper", "NHibernate"],
                    "rationale": "Modern, feature-rich, excellent tooling"
                },
                "api": {
                    "recommended": "REST with ASP.NET Core Web API",
                    "alternatives": ["GraphQL", "gRPC"],
                    "rationale": "Industry standard, excellent tooling, easy to consume"
                },
                "authentication": {
                    "recommended": "IdentityServer/Duende + OAuth 2.0",
                    "alternatives": ["Azure AD B2C", "Auth0"],
                    "rationale": "Flexible, secure, standards-based"
                }
            },
            "frontend": {
                "framework": {
                    "recommended": "React 18+ with TypeScript",
                    "alternatives": ["Vue 3", "Angular 17+"],
                    "rationale": "Large ecosystem, excellent TypeScript support, performance"
                },
                "state_management": {
                    "recommended": "Redux Toolkit + RTK Query",
                    "alternatives": ["Zustand", "Jotai", "React Query"],
                    "rationale": "Predictable state management, excellent DevTools"
                },
                "ui_library": {
                    "recommended": "Material-UI v5",
                    "alternatives": ["Ant Design", "Chakra UI"],
                    "rationale": "Comprehensive components, good customization"
                },
                "build_tool": {
                    "recommended": "Vite",
                    "alternatives": ["Webpack 5", "Turbopack"],
                    "rationale": "Fast development, excellent DX, modern"
                }
            },
            "database": {
                "primary": {
                    "recommended": "PostgreSQL 16",
                    "alternatives": ["SQL Server 2022", "MySQL 8"],
                    "rationale": "Open source, robust features, excellent JSON support"
                },
                "caching": {
                    "recommended": "Redis 7",
                    "alternatives": ["Memcached", "Azure Cache"],
                    "rationale": "Fast, versatile, pub/sub capabilities"
                }
            },
            "infrastructure": {
                "hosting": {
                    "recommended": "Azure App Service + Azure SQL",
                    "alternatives": ["AWS ECS + RDS", "Google Cloud Run"],
                    "rationale": "Excellent .NET integration, managed services"
                },
                "containerization": {
                    "recommended": "Docker + Kubernetes",
                    "alternatives": ["Docker Swarm", "Azure Container Apps"],
                    "rationale": "Industry standard, portability, scalability"
                },
                "cicd": {
                    "recommended": "GitHub Actions",
                    "alternatives": ["Azure DevOps", "GitLab CI"],
                    "rationale": "Integrated with source control, flexible, powerful"
                }
            },
            "observability": {
                "logging": {
                    "recommended": "Serilog + Seq",
                    "alternatives": ["NLog", "Application Insights"],
                    "rationale": "Structured logging, powerful querying"
                },
                "monitoring": {
                    "recommended": "Application Insights",
                    "alternatives": ["Datadog", "New Relic"],
                    "rationale": "Deep .NET integration, Azure native"
                },
                "tracing": {
                    "recommended": "OpenTelemetry",
                    "alternatives": ["Jaeger", "Zipkin"],
                    "rationale": "Vendor-neutral, modern standard"
                }
            }
        }
    
    def _generate_parallel_strategy(self, business_rules: Dict[str, Any]) -> Dict[str, Any]:
        """Generate parallel run strategy"""
        
        critical_rules = [
            rule for rule in business_rules.get("business_rules", [])
            if rule.get("criticality") in ["critical", "high"]
        ]
        
        return {
            "approach": "Shadow Mode Testing",
            "description": "Run new system in parallel, compare outputs with legacy",
            "phases": [
                {
                    "phase": 1,
                    "name": "Shadow Mode",
                    "duration": "2-4 weeks",
                    "description": "New system processes requests but doesn't serve responses",
                    "activities": [
                        "Deploy new system alongside legacy",
                        "Route duplicate traffic to new system",
                        "Log all outputs without serving",
                        "Compare outputs with legacy system",
                        "Fix discrepancies"
                    ],
                    "success_criteria": [
                        "99.5% output matching",
                        "No critical errors",
                        "Performance meets SLAs"
                    ]
                },
                {
                    "phase": 2,
                    "name": "Dark Launch",
                    "duration": "1-2 weeks",
                    "description": "Gradually enable new system for internal users",
                    "activities": [
                        "Enable new system for 1% internal users",
                        "Monitor metrics and feedback",
                        "Gradually increase to 100% internal",
                        "Gather feedback and fix issues"
                    ],
                    "success_criteria": [
                        "Positive internal user feedback",
                        "All critical features working",
                        "Performance acceptable"
                    ]
                },
                {
                    "phase": 3,
                    "name": "Canary Release",
                    "duration": "2-4 weeks",
                    "description": "Gradually roll out to external users",
                    "activities": [
                        "Enable for 5% of users",
                        "Monitor key metrics",
                        "Increase to 25%, 50%, 100%",
                        "Keep rollback capability active"
                    ],
                    "success_criteria": [
                        "Error rates below threshold",
                        "Performance meets SLAs",
                        "User satisfaction maintained"
                    ]
                }
            ],
            "critical_validations": [
                {
                    "area": "Business Rules",
                    "rules_to_validate": len(critical_rules),
                    "approach": "Automated comparison of rule outputs"
                },
                {
                    "area": "Data Integrity",
                    "validation": "Compare data mutations in both systems",
                    "approach": "Database audit logs comparison"
                },
                {
                    "area": "Performance",
                    "validation": "Response times, throughput, resource usage",
                    "approach": "Synthetic monitoring and real user monitoring"
                }
            ]
        }
    
    def _generate_rollback_plan(self) -> Dict[str, Any]:
        """Generate rollback plan"""
        
        return {
            "strategy": "Multi-level rollback",
            "levels": [
                {
                    "level": 1,
                    "name": "Feature Flag Rollback",
                    "trigger": "Minor issues detected",
                    "time_to_rollback": "< 1 minute",
                    "procedure": [
                        "Disable feature flag",
                        "Traffic automatically routes to legacy",
                        "No deployment needed"
                    ]
                },
                {
                    "level": 2,
                    "name": "Blue-Green Swap",
                    "trigger": "Major issues in new version",
                    "time_to_rollback": "< 5 minutes",
                    "procedure": [
                        "Switch load balancer to legacy (blue) environment",
                        "Verify legacy is handling traffic",
                        "Investigate issues in new (green) environment"
                    ]
                },
                {
                    "level": 3,
                    "name": "Database Rollback",
                    "trigger": "Data corruption or critical database issues",
                    "time_to_rollback": "15-30 minutes",
                    "procedure": [
                        "Stop all writes to database",
                        "Restore from backup",
                        "Replay transaction logs if needed",
                        "Validate data integrity",
                        "Resume operations"
                    ]
                }
            ],
            "pre_requisites": [
                "Maintain legacy system fully operational",
                "Regular backups of all data",
                "Feature flags for all new features",
                "Blue-green deployment capability",
                "Database backup and restore tested"
            ],
            "decision_criteria": {
                "auto_rollback_triggers": [
                    "Error rate > 5%",
                    "Response time > 2x baseline",
                    "Critical feature failures"
                ],
                "manual_rollback_criteria": [
                    "Data integrity concerns",
                    "Security vulnerabilities discovered",
                    "Business stakeholder escalation"
                ]
            }
        }
    
    def _generate_success_metrics(self) -> Dict[str, Any]:
        """Generate success metrics"""
        
        return {
            "technical_metrics": [
                {
                    "metric": "Code Quality",
                    "target": "Technical debt < 5%",
                    "measurement": "SonarQube analysis"
                },
                {
                    "metric": "Test Coverage",
                    "target": "> 80%",
                    "measurement": "Code coverage tools"
                },
                {
                    "metric": "Performance",
                    "target": "Response time < 200ms (p95)",
                    "measurement": "APM tools"
                },
                {
                    "metric": "Reliability",
                    "target": "99.9% uptime",
                    "measurement": "Uptime monitoring"
                },
                {
                    "metric": "Deployment Frequency",
                    "target": "Multiple per day",
                    "measurement": "CI/CD metrics"
                }
            ],
            "business_metrics": [
                {
                    "metric": "User Satisfaction",
                    "target": "NPS > 40",
                    "measurement": "User surveys"
                },
                {
                    "metric": "Feature Velocity",
                    "target": "50% increase in delivery speed",
                    "measurement": "Story points per sprint"
                },
                {
                    "metric": "Defect Rate",
                    "target": "< 2 critical bugs per release",
                    "measurement": "Bug tracking system"
                },
                {
                    "metric": "Time to Market",
                    "target": "Reduce by 40%",
                    "measurement": "Concept to production time"
                }
            ],
            "cost_metrics": [
                {
                    "metric": "Infrastructure Cost",
                    "target": "Reduce by 30%",
                    "measurement": "Cloud billing"
                },
                {
                    "metric": "Maintenance Cost",
                    "target": "Reduce by 50%",
                    "measurement": "Engineering hours"
                },
                {
                    "metric": "Incident Response",
                    "target": "MTTR < 1 hour",
                    "measurement": "Incident tracking"
                }
            ]
        }
    
    def _generate_timeline(self, effort_estimate: Dict[str, Any]) -> Dict[str, Any]:
        """Generate migration timeline"""
        
        # Get medium team scenario
        time_est = effort_estimate.get("time_estimates", {})
        medium_team = time_est.get("scenarios", {}).get("medium_team", {})
        total_weeks = medium_team.get("weeks", 20)
        
        # Calculate phase durations (percentage of total)
        phase_percentages = {
            "Discovery & Assessment": 0.15,
            "Foundation & Refactoring": 0.25,
            "Migration Execution": 0.35,
            "Testing & QA": 0.15,
            "Documentation & Go-Live": 0.10
        }
        
        start_date = datetime.now()
        timeline_phases = []
        
        current_date = start_date
        for phase_name, percentage in phase_percentages.items():
            phase_weeks = int(total_weeks * percentage)
            end_date = current_date + timedelta(weeks=phase_weeks)
            
            timeline_phases.append({
                "phase": phase_name,
                "start_date": current_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
                "duration_weeks": phase_weeks,
                "percentage": int(percentage * 100)
            })
            
            current_date = end_date
        
        return {
            "total_duration_weeks": total_weeks,
            "total_duration_months": round(total_weeks / 4.33, 1),
            "start_date": start_date.strftime("%Y-%m-%d"),
            "estimated_completion": current_date.strftime("%Y-%m-%d"),
            "phases": timeline_phases,
            "milestones": [
                {
                    "name": "Architecture Validated",
                    "target_date": (start_date + timedelta(weeks=int(total_weeks * 0.15))).strftime("%Y-%m-%d")
                },
                {
                    "name": "Legacy Dependencies Broken",
                    "target_date": (start_date + timedelta(weeks=int(total_weeks * 0.40))).strftime("%Y-%m-%d")
                },
                {
                    "name": "Core Migration Complete",
                    "target_date": (start_date + timedelta(weeks=int(total_weeks * 0.75))).strftime("%Y-%m-%d")
                },
                {
                    "name": "Production Ready",
                    "target_date": (start_date + timedelta(weeks=int(total_weeks * 0.90))).strftime("%Y-%m-%d")
                },
                {
                    "name": "Go-Live",
                    "target_date": current_date.strftime("%Y-%m-%d")
                }
            ]
        }
    
    def _identify_critical_path(self, modernization_steps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify critical path items"""
        
        critical_steps = [
            step for step in modernization_steps
            if step.get("priority") == "critical"
        ]
        
        return {
            "description": "Items that cannot be delayed without impacting timeline",
            "steps": critical_steps,
            "total_duration": sum(
                int(step.get("estimated_duration", "1-2 weeks").split("-")[0])
                for step in critical_steps
            ),
            "recommendations": [
                "Assign senior resources to critical path items",
                "Monitor progress weekly",
                "Have mitigation plans ready",
                "Avoid scope changes on critical path"
            ]
        }
