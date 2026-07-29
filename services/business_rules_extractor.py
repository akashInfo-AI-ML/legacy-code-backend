from typing import Dict, List, Any
import re
import os
import google.generativeai as genai
import json


class BusinessRulesExtractor:
    """Extract business rules from legacy code"""
    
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
                print(f"✅ Business Rules Extractor initialized with {self.model_name}")
            except Exception as e:
                print(f"❌ Failed to initialize Gemini for Business Rules: {str(e)}")
                self.model = None
        else:
            self.model = None
            print("⚠️ Warning: Business Rules Extractor using mock data")
    
    def extract(self, scan_results: Dict[str, Any], architecture: Dict[str, Any]) -> Dict[str, Any]:
        """Extract business rules from code"""
        
        if self.model is None or not self.ai_enabled:
            return self._get_mock_business_rules()
        
        try:
            # Prepare code context
            code_context = self._prepare_code_context(scan_results)
            
            # Create prompt
            prompt = self._create_business_rules_prompt(code_context, architecture)
            
            # Call Gemini API
            print(f"🤖 Extracting business rules using AI...")
            response = self.model.generate_content(prompt)
            
            # Parse response
            rules_text = response.text
            if rules_text.startswith("```json"):
                rules_text = rules_text.replace("```json", "").replace("```", "").strip()
            elif rules_text.startswith("```"):
                rules_text = rules_text.replace("```", "").strip()
            
            rules = json.loads(rules_text)
            print(f"✅ Extracted {len(rules.get('business_rules', []))} business rules")
            
            return self._structure_business_rules(rules)
            
        except Exception as e:
            print(f"❌ Error extracting business rules: {str(e)}")
            import traceback
            traceback.print_exc()
            return self._get_mock_business_rules()
    
    def _prepare_code_context(self, scan_results: Dict[str, Any]) -> str:
        """Prepare code context for AI analysis"""
        
        files = scan_results.get("files", [])
        classes = scan_results.get("classes", [])
        
        # Focus on business logic files (services, controllers, managers)
        business_files = [
            f for f in files 
            if any(keyword in f.get('path', '').lower() 
                   for keyword in ['service', 'manager', 'business', 'logic', 'controller', 'handler'])
        ][:15]  # Limit to 15 files
        
        context = {
            "total_files": len(files),
            "total_classes": len(classes),
            "business_logic_files": [],
            "key_classes": []
        }
        
        for file in business_files:
            file_info = {
                "path": file.get("path"),
                "type": file.get("type"),
                "namespace": file.get("namespace"),
                "classes": [cls.get("name") for cls in file.get("classes", [])[:5]],
                "methods": [m.get("name") for m in file.get("methods", [])[:10]]
            }
            context["business_logic_files"].append(file_info)
        
        # Add key classes
        context["key_classes"] = [
            {"name": cls.get("name"), "type": cls.get("type")}
            for cls in classes[:20]
        ]
        
        return json.dumps(context, indent=2)
    
    def _create_business_rules_prompt(self, code_context: str, architecture: Dict[str, Any]) -> str:
        """Create prompt for business rules extraction"""
        
        prompt = f"""You are an expert business analyst specializing in extracting business rules from legacy code.

Analyze the following code structure and extract business rules:

Code Context:
{code_context}

Architecture Layers:
{json.dumps(architecture.get('layers', []))}

Extract business rules following these guidelines:
1. Identify validation rules (data validation, constraints)
2. Identify calculation rules (pricing, discounts, formulas)
3. Identify workflow rules (approval processes, state transitions)
4. Identify authorization rules (access control, permissions)
5. Identify business constraints (limits, thresholds)

Provide a JSON response with EXACTLY this structure (pure JSON, no markdown):
{{
    "business_rules": [
        {{
            "id": "BR001",
            "category": "validation|calculation|workflow|authorization|constraint",
            "name": "Rule Name",
            "description": "Detailed description of the rule",
            "source_components": ["Component1", "Component2"],
            "implementation": "How it's currently implemented",
            "complexity": "low|medium|high",
            "criticality": "low|medium|high|critical",
            "dependencies": ["Other rules or components it depends on"],
            "recommended_action": "Keep as-is|Refactor|Externalize|Document"
        }}
    ],
    "summary": {{
        "total_rules": 0,
        "by_category": {{}},
        "high_criticality_count": 0,
        "recommendations": []
    }},
    "rule_conflicts": [
        {{
            "rule_ids": ["BR001", "BR002"],
            "description": "Description of conflict",
            "resolution": "How to resolve"
        }}
    ],
    "externalization_candidates": [
        {{
            "rule_id": "BR001",
            "reason": "Why this should be externalized",
            "approach": "Suggested approach (rules engine, config file, etc.)"
        }}
    ]
}}

Focus on extracting real business rules, not technical implementation details.
Return ONLY valid JSON."""
        
        return prompt
    
    def _structure_business_rules(self, rules: Dict[str, Any]) -> Dict[str, Any]:
        """Structure and validate business rules response"""
        
        return {
            "business_rules": rules.get("business_rules", []),
            "summary": rules.get("summary", {
                "total_rules": len(rules.get("business_rules", [])),
                "by_category": {},
                "high_criticality_count": 0,
                "recommendations": []
            }),
            "rule_conflicts": rules.get("rule_conflicts", []),
            "externalization_candidates": rules.get("externalization_candidates", []),
            "extraction_method": "ai_powered"
        }
    
    def _get_mock_business_rules(self) -> Dict[str, Any]:
        """Return mock business rules data"""
        
        return {
            "business_rules": [
                {
                    "id": "BR001",
                    "category": "validation",
                    "name": "Customer Email Validation",
                    "description": "Customer email must be in valid format and unique in the system",
                    "source_components": ["CustomerService", "ValidationHelper"],
                    "implementation": "Regex validation + database uniqueness check",
                    "complexity": "low",
                    "criticality": "high",
                    "dependencies": ["Database", "Email regex pattern"],
                    "recommended_action": "Document"
                },
                {
                    "id": "BR002",
                    "category": "calculation",
                    "name": "Order Discount Calculation",
                    "description": "Apply volume discounts: 5% for orders > $500, 10% for > $1000, 15% for > $5000",
                    "source_components": ["OrderService", "DiscountCalculator"],
                    "implementation": "Nested if-else statements in business layer",
                    "complexity": "medium",
                    "criticality": "critical",
                    "dependencies": ["Order total calculation"],
                    "recommended_action": "Externalize"
                },
                {
                    "id": "BR003",
                    "category": "workflow",
                    "name": "Approval Workflow",
                    "description": "Orders > $10,000 require manager approval, > $50,000 require director approval",
                    "source_components": ["ApprovalService", "OrderWorkflow"],
                    "implementation": "Hardcoded approval rules in workflow engine",
                    "complexity": "high",
                    "criticality": "critical",
                    "dependencies": ["User roles", "Order amount"],
                    "recommended_action": "Externalize"
                },
                {
                    "id": "BR004",
                    "category": "authorization",
                    "name": "Data Access Control",
                    "description": "Users can only access data from their own region unless they have Admin role",
                    "source_components": ["SecurityService", "DataAccessLayer"],
                    "implementation": "Filter applied in data access queries",
                    "complexity": "medium",
                    "criticality": "high",
                    "dependencies": ["User roles", "Region mapping"],
                    "recommended_action": "Refactor"
                },
                {
                    "id": "BR005",
                    "category": "constraint",
                    "name": "Inventory Threshold",
                    "description": "Minimum inventory level must be maintained at 10% of max capacity",
                    "source_components": ["InventoryService"],
                    "implementation": "Validation in inventory update method",
                    "complexity": "low",
                    "criticality": "medium",
                    "dependencies": ["Inventory data"],
                    "recommended_action": "Document"
                }
            ],
            "summary": {
                "total_rules": 5,
                "by_category": {
                    "validation": 1,
                    "calculation": 1,
                    "workflow": 1,
                    "authorization": 1,
                    "constraint": 1
                },
                "high_criticality_count": 3,
                "recommendations": [
                    "Consider externalizing calculation and workflow rules to a rules engine",
                    "Document all validation rules in a central repository",
                    "Refactor authorization rules for better maintainability"
                ]
            },
            "rule_conflicts": [
                {
                    "rule_ids": ["BR002", "BR003"],
                    "description": "Discount calculation may affect approval threshold",
                    "resolution": "Apply discount before checking approval threshold"
                }
            ],
            "externalization_candidates": [
                {
                    "rule_id": "BR002",
                    "reason": "Complex discount rules that change frequently",
                    "approach": "Use business rules engine (Drools, Easy Rules) or configuration-based approach"
                },
                {
                    "rule_id": "BR003",
                    "reason": "Approval thresholds may vary by business context",
                    "approach": "Externalize to workflow configuration or rules engine"
                }
            ],
            "extraction_method": "mock_data"
        }
