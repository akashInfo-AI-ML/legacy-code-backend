"""
Project ATLAS - Backend Test Script

This script tests all the backend functionality to ensure everything is working correctly.
Run this after setting up your environment and adding your OpenAI API key.

Usage:
    python test_backend.py
"""

import requests
import json
import os
import time
from pathlib import Path

# Configuration
BASE_URL = "http://localhost:8000"
TEST_FILE = None  # Set this to path of a test .NET solution/file

# Colors for output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'

def print_success(message):
    print(f"{Colors.GREEN}✅ {message}{Colors.RESET}")

def print_error(message):
    print(f"{Colors.RED}❌ {message}{Colors.RESET}")

def print_info(message):
    print(f"{Colors.BLUE}ℹ️  {message}{Colors.RESET}")

def print_warning(message):
    print(f"{Colors.YELLOW}⚠️  {message}{Colors.RESET}")

def test_health_check():
    """Test health check endpoint"""
    print_info("Testing health check endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            data = response.json()
            print_success(f"Health check passed: {data.get('status')}")
            print_info(f"Services: {json.dumps(data.get('services', {}), indent=2)}")
            return True
        else:
            print_error(f"Health check failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Health check failed: {str(e)}")
        return False

def test_root_endpoint():
    """Test root endpoint"""
    print_info("Testing root endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/")
        if response.status_code == 200:
            data = response.json()
            print_success(f"Root endpoint: {data.get('message')} v{data.get('version')}")
            print_info(f"AI Enabled: {data.get('ai_enabled')}")
            return True
        else:
            print_error(f"Root endpoint failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Root endpoint failed: {str(e)}")
        return False

def test_upload(file_path=None):
    """Test file upload"""
    print_info("Testing file upload...")
    
    if file_path and os.path.exists(file_path):
        try:
            with open(file_path, 'rb') as f:
                files = {'file': (os.path.basename(file_path), f)}
                response = requests.post(f"{BASE_URL}/upload", files=files)
            
            if response.status_code == 200:
                data = response.json()
                project_id = data.get('project_id')
                print_success(f"Upload successful! Project ID: {project_id}")
                return project_id
            else:
                print_error(f"Upload failed with status {response.status_code}")
                return None
        except Exception as e:
            print_error(f"Upload failed: {str(e)}")
            return None
    else:
        print_warning("No test file provided. Skipping upload test.")
        print_info("To test upload, set TEST_FILE variable to a .zip, .sln, or .cs file")
        return None

def test_scan(project_id):
    """Test project scanning"""
    if not project_id:
        print_warning("No project ID. Skipping scan test.")
        return False
    
    print_info(f"Testing scan for project {project_id}...")
    try:
        response = requests.post(f"{BASE_URL}/scan/{project_id}")
        if response.status_code == 200:
            data = response.json()
            print_success(f"Scan successful!")
            print_info(f"Files found: {data.get('files_found')}")
            print_info(f"Classes: {data.get('classes')}")
            print_info(f"Dependencies: {data.get('dependencies')}")
            return True
        else:
            print_error(f"Scan failed with status {response.status_code}: {response.text}")
            return False
    except Exception as e:
        print_error(f"Scan failed: {str(e)}")
        return False

def test_architecture(project_id):
    """Test architecture graph generation"""
    if not project_id:
        print_warning("No project ID. Skipping architecture test.")
        return False
    
    print_info(f"Testing architecture for project {project_id}...")
    try:
        response = requests.get(f"{BASE_URL}/architecture/{project_id}")
        if response.status_code == 200:
            data = response.json()
            print_success(f"Architecture generated!")
            print_info(f"Nodes: {len(data.get('nodes', []))}")
            print_info(f"Edges: {len(data.get('edges', []))}")
            print_info(f"Layers: {data.get('layers', [])}")
            return True
        else:
            print_error(f"Architecture failed with status {response.status_code}: {response.text}")
            return False
    except Exception as e:
        print_error(f"Architecture failed: {str(e)}")
        return False

def test_ai_analysis(project_id):
    """Test AI analysis"""
    if not project_id:
        print_warning("No project ID. Skipping AI analysis test.")
        return False
    
    print_info(f"Testing AI analysis for project {project_id}...")
    try:
        payload = {
            "project_id": project_id,
            "context": "Test analysis for legacy ASP.NET application"
        }
        response = requests.post(
            f"{BASE_URL}/ai/analyze",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success(f"AI analysis completed!")
            print_info(f"Business capabilities found: {len(data.get('business_capabilities', []))}")
            print_info(f"Summary: {data.get('summary', 'N/A')[:100]}...")
            return True
        else:
            print_error(f"AI analysis failed with status {response.status_code}: {response.text}")
            return False
    except Exception as e:
        print_error(f"AI analysis failed: {str(e)}")
        return False

def test_health_score(project_id):
    """Test health score calculation"""
    if not project_id:
        print_warning("No project ID. Skipping health score test.")
        return False
    
    print_info(f"Testing health score for project {project_id}...")
    try:
        response = requests.get(f"{BASE_URL}/health/{project_id}")
        if response.status_code == 200:
            data = response.json()
            print_success(f"Health score calculated!")
            print_info(f"Overall score: {data.get('overall_score')}")
            print_info(f"Architecture score: {data.get('architecture_score')}")
            print_info(f"Complexity score: {data.get('complexity_score')}")
            print_info(f"Issues found: {len(data.get('issues', []))}")
            return True
        else:
            print_error(f"Health score failed with status {response.status_code}: {response.text}")
            return False
    except Exception as e:
        print_error(f"Health score failed: {str(e)}")
        return False

def test_recommendations(project_id):
    """Test recommendations generation"""
    if not project_id:
        print_warning("No project ID. Skipping recommendations test.")
        return False
    
    print_info(f"Testing recommendations for project {project_id}...")
    try:
        response = requests.get(f"{BASE_URL}/recommendations/{project_id}")
        if response.status_code == 200:
            data = response.json()
            print_success(f"Recommendations generated!")
            print_info(f"Quick wins: {len(data.get('quick_wins', []))}")
            print_info(f"Refactoring items: {len(data.get('refactoring', []))}")
            print_info(f"Modernization phases: {len(data.get('modernization_path', []))}")
            return True
        else:
            print_error(f"Recommendations failed with status {response.status_code}: {response.text}")
            return False
    except Exception as e:
        print_error(f"Recommendations failed: {str(e)}")
        return False

def test_projects_list():
    """Test projects list endpoint"""
    print_info("Testing projects list...")
    try:
        response = requests.get(f"{BASE_URL}/projects")
        if response.status_code == 200:
            data = response.json()
            print_success(f"Projects list retrieved!")
            print_info(f"Total projects: {len(data.get('projects', []))}")
            return True
        else:
            print_error(f"Projects list failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Projects list failed: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("🧪 Project ATLAS Backend Test Suite")
    print("="*60 + "\n")
    
    # Check if server is running
    print_info(f"Testing server at {BASE_URL}...")
    try:
        requests.get(f"{BASE_URL}/", timeout=2)
    except Exception as e:
        print_error(f"Cannot connect to server at {BASE_URL}")
        print_info("Make sure the server is running: python main.py")
        return
    
    results = []
    
    # Basic tests (no file upload needed)
    print("\n" + "-"*60)
    print("📋 Basic Tests (No Upload Required)")
    print("-"*60 + "\n")
    
    results.append(("Root Endpoint", test_root_endpoint()))
    results.append(("Health Check", test_health_check()))
    results.append(("Projects List", test_projects_list()))
    
    # File-based tests
    print("\n" + "-"*60)
    print("📁 File-Based Tests")
    print("-"*60 + "\n")
    
    project_id = test_upload(TEST_FILE)
    
    if project_id:
        time.sleep(1)  # Give server a moment
        results.append(("Upload", True))
        results.append(("Scan", test_scan(project_id)))
        time.sleep(1)
        results.append(("Architecture", test_architecture(project_id)))
        time.sleep(1)
        results.append(("AI Analysis", test_ai_analysis(project_id)))
        results.append(("Health Score", test_health_score(project_id)))
        results.append(("Recommendations", test_recommendations(project_id)))
    else:
        print_warning("Upload tests skipped. To test upload functionality:")
        print_info("1. Set TEST_FILE variable at the top of this script")
        print_info("2. Point it to a .zip, .sln, or .cs file")
        print_info("3. Run this script again")
    
    # Summary
    print("\n" + "="*60)
    print("📊 Test Summary")
    print("="*60 + "\n")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print("\n" + "-"*60)
    print(f"Results: {passed}/{total} tests passed")
    print("-"*60 + "\n")
    
    if passed == total:
        print_success("🎉 All tests passed! Your backend is working perfectly!")
    elif passed > 0:
        print_warning(f"⚠️  {total - passed} test(s) failed. Check the errors above.")
    else:
        print_error("❌ All tests failed. Please check your setup.")
    
    print("\n" + "="*60 + "\n")

if __name__ == "__main__":
    main()
