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
    
    def extract(self, scan_results: Dict[str, Any], architecture: Dict[str, Any], code_samples: List[Dict[str, str]] = None) -> Dict[str, Any]:
        """Extract business rules from code"""
        
        # Try AI-based extraction first if available
        if self.model and self.ai_enabled:
            try:
                print("🤖 Extracting business rules using AI from actual code...")
                ai_rules = self._extract_with_ai(scan_results, architecture, code_samples)
                if ai_rules:
                    print(f"✅ AI extracted {len(ai_rules.get('business_rules', []))} business rules")
                    return ai_rules
            except Exception as e:
                print(f"⚠️ AI extraction failed: {str(e)}, falling back to mock data")
                import traceback
                traceback.print_exc()
        
        # Fallback to mock data
        print("📋 Using mock business rules (AI not available)")
        return self._get_mock_business_rules()
    
    def _extract_with_ai(self, scan_results: Dict[str, Any], architecture: Dict[str, Any], code_samples: List[Dict[str, str]] = None) -> Dict[str, Any]:
        """Extract business rules using AI"""
        
        # Create comprehensive prompt with actual code
        prompt = self._create_enhanced_prompt(scan_results, architecture, code_samples)
        
        try:
            response = self.model.generate_content(prompt)
            rules_text = response.text
            
            # Clean and parse JSON
            rules_text = rules_text.strip()
            if rules_text.startswith("```json"):
                rules_text = rules_text[7:]
            if rules_text.startswith("```"):
                rules_text = rules_text[3:]
            if rules_text.endswith("```"):
                rules_text = rules_text[:-3]
            rules_text = rules_text.strip()
            
            rules = json.loads(rules_text)
            return self._structure_business_rules(rules)
            
        except json.JSONDecodeError as e:
            print(f"⚠️ JSON parsing error in business rules: {str(e)}")
            return None
        except Exception as e:
            print(f"⚠️ AI extraction error: {str(e)}")
            return None
    
    def _create_enhanced_prompt(self, scan_results: Dict[str, Any], architecture: Dict[str, Any], code_samples: List[Dict[str, str]] = None) -> str:
        """Create enhanced prompt with actual code samples"""
        
        # Prepare code samples section
        code_section = ""
        if code_samples and len(code_samples) > 0:
            code_section = "\n## Actual Code Samples\n\n"
            # Focus on business logic files
            business_samples = [
                sample for sample in code_samples
                if any(keyword in sample.get('file_path', '').lower() 
                      for keyword in ['service', 'manager', 'business', 'logic', 'controller', 'handler', 'validator'])
            ][:8]  # Limit to 8 most relevant files
            
            if not business_samples:
                business_samples = code_samples[:8]  # Fallback to first 8
            
            for idx, sample in enumerate(business_samples, 1):
                code_section += f"\n### File {idx}: {sample.get('file_path', 'Unknown')}\n"
                code_section += f"File Type: {sample.get('file_type', 'Unknown')}\n"
                code_section += f"```csharp\n{sample.get('content', '')[:2000]}\n```\n"  # Limit each file to 2000 chars
        else:
            code_section = "\n## Code Structure\n\n"
            # Fallback to structure-based analysis
            files = scan_results.get("files", [])
            business_files = [
                f for f in files 
                if any(keyword in f.get('path', '').lower() 
                      for keyword in ['service', 'manager', 'business', 'logic', 'controller', 'handler'])
            ][:10]
            
            for file in business_files:
                code_section += f"\n### {file.get('path', 'Unknown')}\n"
                code_section += f"- Classes: {', '.join([c.get('name', '') for c in file.get('classes', [])])}\n"
                code_section += f"- Methods: {', '.join([m.get('name', '') for m in file.get('methods', [])[:10]])}\n"
        
        # Prepare architecture context
        arch_patterns = architecture.get("architecture_patterns", {})
        detected_patterns = arch_patterns.get("detected_patterns", [])
        anti_patterns = arch_patterns.get("anti_patterns", [])
        
        prompt = f"""You are an expert business analyst specializing in extracting business rules from legacy .NET code.

Analyze the following ACTUAL CODE and extract specific business rules embedded in it.

{code_section}

## Architecture Context
Detected Patterns: {json.dumps(detected_patterns, indent=2)}
Anti-Patterns: {json.dumps(anti_patterns, indent=2)}
Layers: {json.dumps(architecture.get('layers', []))}

## Instructions
Analyze the ACTUAL CODE CONTENT above and extract specific business rules. Focus on:

1. **Validation Rules**: 
   - Data validation (regex patterns, required fields, format checks)
   - Constraints (min/max values, length limits)
   - Business invariants

2. **Calculation Rules**:
   - Pricing formulas
   - Discount calculations
   - Tax calculations
   - Commission calculations
   - Any mathematical operations on business data

3. **Workflow Rules**:
   - State transitions
   - Approval processes
   - Status updates
   - Multi-step processes

4. **Authorization Rules**:
   - Access control logic
   - Role-based permissions
   - Data filtering based on user context

5. **Business Constraints**:
   - Threshold values
   - Limits (inventory, credit, quantity)
   - Business policies

## IMPORTANT
- Extract ONLY rules you can SEE in the actual code
- Reference specific classes, methods, or code patterns
- Quote actual values (e.g., "discount > 0.15", "status == 'Pending'")
- Identify hardcoded business values that should be externalized
- Note any complex if-else logic that represents business rules

Provide a JSON response with this EXACT structure:
{{
  "business_rules": [
    {{
      "id": "BR001",
      "category": "validation|calculation|workflow|authorization|constraint",
      "name": "Short descriptive name",
      "description": "Detailed description of what the rule does",
      "source_components": ["ClassName.MethodName", "..."],
      "code_reference": "Actual code snippet or condition (e.g., 'if (amount > 1000)')",
      "implementation": "How it's implemented (e.g., 'Hardcoded if-else', 'Regex validation')",
      "complexity": "low|medium|high",
      "criticality": "low|medium|high|critical",
      "dependencies": ["Other components or data it depends on"],
      "hardcoded_values": ["List any hardcoded business values like thresholds, percentages"],
      "recommended_action": "Keep as-is|Refactor|Externalize|Document"
    }}
  ],
  "summary": {{
    "total_rules": 0,
    "by_category": {{
      "validation": 0,
      "calculation": 0,
      "workflow": 0,
      "authorization": 0,
      "constraint": 0
    }},
    "high_criticality_count": 0,
    "hardcoded_values_count": 0,
    "recommendations": [
      "Specific recommendations based on found rules"
    ]
  }},
  "rule_conflicts": [
    {{
      "rule_ids": ["BR001", "BR002"],
      "description": "Description of potential conflict or inconsistency",
      "resolution": "How to resolve it"
    }}
  ],
  "externalization_candidates": [
    {{
      "rule_id": "BR001",
      "reason": "Why this should be externalized (e.g., 'Hardcoded percentage that may change')",
      "approach": "Configuration file|Rules engine|Database table",
      "priority": "high|medium|low"
    }}
  ]
}}

Return ONLY valid JSON, no markdown formatting."""
        
        return prompt
    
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
        
        business_rules = rules.get("business_rules", [])
        
        # Calculate summary if not provided
        summary = rules.get("summary", {})
        if not summary.get("total_rules"):
            summary["total_rules"] = len(business_rules)
            
        if not summary.get("by_category"):
            by_category = {}
            for rule in business_rules:
                cat = rule.get("category", "unknown")
                by_category[cat] = by_category.get(cat, 0) + 1
            summary["by_category"] = by_category
            
        if not summary.get("high_criticality_count"):
            summary["high_criticality_count"] = len([
                r for r in business_rules 
                if r.get("criticality") in ["high", "critical"]
            ])
            
        if not summary.get("hardcoded_values_count"):
            summary["hardcoded_values_count"] = len([
                r for r in business_rules 
                if r.get("hardcoded_values") and len(r.get("hardcoded_values", [])) > 0
            ])
        
        return {
            "business_rules": business_rules,
            "summary": summary,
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
                    "source_components": ["CustomerService.ValidateEmail", "ValidationHelper.IsValidEmail"],
                    "code_reference": "if (!Regex.IsMatch(email, @'^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$'))",
                    "implementation": "Regex validation + database uniqueness check",
                    "complexity": "low",
                    "criticality": "high",
                    "dependencies": ["Database", "Email regex pattern"],
                    "hardcoded_values": ["^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$"],
                    "recommended_action": "Document"
                },
                {
                    "id": "BR002",
                    "category": "calculation",
                    "name": "Order Discount Calculation",
                    "description": "Apply volume discounts: 5% for orders > $500, 10% for > $1000, 15% for > $5000",
                    "source_components": ["OrderService.CalculateDiscount", "DiscountCalculator.GetVolumeDiscount"],
                    "code_reference": "if (total > 5000) discount = 0.15; else if (total > 1000) discount = 0.10",
                    "implementation": "Nested if-else statements in business layer",
                    "complexity": "medium",
                    "criticality": "critical",
                    "dependencies": ["Order total calculation"],
                    "hardcoded_values": ["500", "1000", "5000", "0.05", "0.10", "0.15"],
                    "recommended_action": "Externalize"
                },
                {
                    "id": "BR003",
                    "category": "workflow",
                    "name": "Approval Workflow",
                    "description": "Orders > $10,000 require manager approval, > $50,000 require director approval",
                    "source_components": ["ApprovalService.RequiresApproval", "OrderWorkflow.GetApprover"],
                    "code_reference": "if (amount > 50000) return ApproverLevel.Director; else if (amount > 10000) return ApproverLevel.Manager",
                    "implementation": "Hardcoded approval rules in workflow engine",
                    "complexity": "high",
                    "criticality": "critical",
                    "dependencies": ["User roles", "Order amount"],
                    "hardcoded_values": ["10000", "50000"],
                    "recommended_action": "Externalize"
                },
                {
                    "id": "BR004",
                    "category": "authorization",
                    "name": "Data Access Control",
                    "description": "Users can only access data from their own region unless they have Admin role",
                    "source_components": ["SecurityService.CheckAccess", "DataAccessLayer.FilterByRegion"],
                    "code_reference": "if (user.Role != 'Admin') query = query.Where(x => x.RegionId == user.RegionId)",
                    "implementation": "Filter applied in data access queries",
                    "complexity": "medium",
                    "criticality": "high",
                    "dependencies": ["User roles", "Region mapping"],
                    "hardcoded_values": ["Admin"],
                    "recommended_action": "Refactor"
                },
                {
                    "id": "BR005",
                    "category": "constraint",
                    "name": "Inventory Threshold",
                    "description": "Minimum inventory level must be maintained at 10% of max capacity",
                    "source_components": ["InventoryService.ValidateInventoryLevel"],
                    "code_reference": "if (currentLevel < maxCapacity * 0.10) throw new InvalidOperationException()",
                    "implementation": "Validation in inventory update method",
                    "complexity": "low",
                    "criticality": "medium",
                    "dependencies": ["Inventory data"],
                    "hardcoded_values": ["0.10"],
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
                "hardcoded_values_count": 5,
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
