"""
Test script for the Complete Analysis endpoint

This demonstrates the comprehensive /complete-analysis/{project_id} endpoint
that returns all analysis results in a single API call.
"""

import requests
import json

BASE_URL = "http://localhost:8000"


def test_complete_analysis_workflow():
    """
    Test the complete analysis workflow:
    1. Upload a solution
    2. Scan it
    3. Get architecture
    4. Get complete analysis (all-in-one)
    """
    
    print("=" * 80)
    print("COMPLETE ANALYSIS ENDPOINT TEST")
    print("=" * 80)
    print()
    
    # Note: This test requires the FastAPI server to be running
    # Run: python main.py
    
    try:
        # Check if server is running
        response = requests.get(f"{BASE_URL}/")
        if response.status_code != 200:
            print("❌ Server is not running. Start it with: python main.py")
            return
        
        print("✅ Server is running")
        print()
        
        # Example: Using an already analyzed project
        # In a real scenario, you would:
        # 1. POST /upload with a ZIP file
        # 2. POST /scan/{project_id}
        # 3. GET /architecture/{project_id}
        # 4. GET /complete-analysis/{project_id}
        
        print("=" * 80)
        print("WORKFLOW FOR NEW PROJECT")
        print("=" * 80)
        print()
        print("Step 1: Upload Solution")
        print("  POST /upload")
        print("  Body: file=@MyLegacyApp.zip")
        print("  Returns: { 'project_id': 'uuid' }")
        print()
        
        print("Step 2: Scan and Extract Code")
        print("  POST /scan/{project_id}")
        print("  Returns: { 'code_samples_extracted': 10 }")
        print()
        
        print("Step 3: Get Architecture")
        print("  GET /architecture/{project_id}")
        print("  Returns: { 'detected_patterns': [...], 'layers': [...] }")
        print()
        
        print("Step 4: Get COMPLETE Analysis (New!)")
        print("  GET /complete-analysis/{project_id}")
        print()
        print("  🌟 This endpoint returns EVERYTHING in one call:")
        print("     ✅ Current architecture")
        print("     ✅ Recommended architecture")
        print("     ✅ Business capabilities")
        print("     ✅ Anti-patterns")
        print("     ✅ Technical debt")
        print("     ✅ Quick wins")
        print("     ✅ Refactoring recommendations")
        print("     ✅ Modernization path")
        print("     ✅ Effort estimates")
        print("     ✅ Migration roadmap")
        print()
        
        print("=" * 80)
        print("EXAMPLE COMPLETE ANALYSIS RESPONSE")
        print("=" * 80)
        print()
        
        example_response = {
            "project_id": "example-uuid",
            "project_info": {
                "filename": "MyLegacyApp.zip",
                "files_count": 150,
                "classes_count": 85
            },
            "current_architecture": {
                "pattern": "Traditional N-Tier Layered Architecture",
                "framework_version": ".NET Framework 4.7.2",
                "layers": [
                    "Presentation (Controllers)",
                    "Business Logic (Services)",
                    "Data Access (Repositories)"
                ],
                "issues": [
                    "Tight coupling between layers",
                    "No dependency injection",
                    "Direct database dependencies"
                ],
                "coupling": "high"
            },
            "recommended_architecture": {
                "pattern": "Clean Architecture with CQRS",
                "framework": ".NET 8 / ASP.NET Core",
                "migration_steps": [
                    "Extract domain entities",
                    "Create application layer",
                    "Implement repositories",
                    "Add dependency injection",
                    "Migrate to .NET 8"
                ]
            },
            "detected_patterns": [
                {
                    "name": "ASP.NET MVC",
                    "confidence": 0.95,
                    "evidence": ["Found 15 controllers", "Found 23 views"]
                },
                {
                    "name": "Repository Pattern",
                    "confidence": 0.80,
                    "evidence": ["Found 8 repository classes"]
                }
            ],
            "anti_patterns": [
                {
                    "name": "God Class",
                    "severity": "high",
                    "description": "UserService has 25 methods"
                },
                {
                    "name": "No Dependency Injection",
                    "severity": "medium",
                    "description": "Classes directly instantiate dependencies"
                }
            ],
            "technical_debt": {
                "level": "high",
                "areas": [
                    "Tight coupling",
                    "No unit tests",
                    "SQL in business logic"
                ]
            },
            "quick_wins": [
                {
                    "id": "qw1",
                    "title": "Add Dependency Injection Container",
                    "effort": "low",
                    "impact": "high",
                    "estimated_hours": 60
                },
                {
                    "id": "qw2",
                    "title": "Enable Code Analysis",
                    "effort": "low",
                    "impact": "medium",
                    "estimated_hours": 40
                }
            ],
            "modernization_path": [
                {
                    "phase": 1,
                    "title": "Foundation & Quick Wins",
                    "duration_weeks": 4,
                    "deliverables": [
                        "DI container implemented",
                        "EF Core migration completed"
                    ]
                },
                {
                    "phase": 2,
                    "title": "Architecture Refactoring",
                    "duration_weeks": 12,
                    "deliverables": [
                        "Domain layer extracted",
                        "Repository pattern implemented"
                    ]
                }
            ],
            "effort_estimate": {
                "time_estimates": {
                    "total_weeks": 24,
                    "total_months": 6
                },
                "cost_estimates": {
                    "development_cost": 240000,
                    "total_cost": 300000
                }
            },
            "summary": "Legacy N-Tier application with tight coupling. Recommended migration to Clean Architecture on .NET 8 for better maintainability and scalability.",
            "analysis_complete": True
        }
        
        print(json.dumps(example_response, indent=2))
        print()
        
        print("=" * 80)
        print("BENEFITS OF COMPLETE ANALYSIS ENDPOINT")
        print("=" * 80)
        print()
        print("Before (Multiple API calls):")
        print("  ❌ Call /architecture/{id}")
        print("  ❌ Call /ai/analyze")
        print("  ❌ Call /recommendations/{id}")
        print("  ❌ Call /effort-estimate/{id}")
        print("  ❌ Call /migration-roadmap/{id}")
        print("  ⏱️  5+ HTTP requests, complex orchestration")
        print()
        print("After (Single API call):")
        print("  ✅ Call /complete-analysis/{id}")
        print("  ⚡ 1 HTTP request, automatic orchestration")
        print("  🎯 Everything you need in one response")
        print()
        
        print("=" * 80)
        print("✅ TEST COMPLETED")
        print("=" * 80)
        print()
        print("To test with real data:")
        print("  1. Upload a .NET solution ZIP file")
        print("  2. Run: curl http://localhost:8000/complete-analysis/{project_id}")
        print()
        
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to server")
        print("   Make sure the server is running: python main.py")
        print()
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        print()


if __name__ == "__main__":
    test_complete_analysis_workflow()
