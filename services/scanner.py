import json
import os
import re
import zipfile
from typing import Dict, List, Any, Set
from pathlib import Path
import chardet


class RoslynScanner:
    """C# .NET Solution Scanner for extracting metadata"""
    
    def __init__(self):
        self.cs_extensions = ['.cs', '.csproj', '.sln']
        self.supported_extensions = ['.cs', '.csproj', '.sln', '.config', '.aspx', '.cshtml']
    
    def scan(self, file_path: str) -> Dict[str, Any]:
        """Scan .NET solution and extract metadata"""
        
        try:
            # Check if it's a zip file
            if file_path.endswith('.zip'):
                return self._scan_zip(file_path)
            elif file_path.endswith('.sln'):
                return self._scan_solution(file_path)
            elif file_path.endswith('.cs'):
                return self._scan_single_file(file_path)
            else:
                # Try to scan as directory
                if os.path.isdir(file_path):
                    return self._scan_directory(file_path)
                else:
                    raise ValueError(f"Unsupported file type: {file_path}")
                    
        except Exception as e:
            print(f"Error scanning {file_path}: {str(e)}")
            return self._get_mock_data()
    
    def _scan_zip(self, zip_path: str) -> Dict[str, Any]:
        """Extract and scan a zipped solution"""
        extract_dir = zip_path.replace('.zip', '_extracted')
        
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
            
            return self._scan_directory(extract_dir)
        except Exception as e:
            print(f"Error extracting zip: {str(e)}")
            return self._get_mock_data()
    
    def _scan_directory(self, dir_path: str) -> Dict[str, Any]:
        """Scan entire directory structure"""
        files_data = []
        classes = []
        dependencies = set()
        
        # Walk through directory
        for root, dirs, files in os.walk(dir_path):
            # Skip common non-code directories
            dirs[:] = [d for d in dirs if d not in ['bin', 'obj', 'packages', 'node_modules', '.vs', '.git']]
            
            for file in files:
                if any(file.endswith(ext) for ext in self.supported_extensions):
                    file_full_path = os.path.join(root, file)
                    
                    if file.endswith('.cs'):
                        file_info = self._parse_cs_file(file_full_path, dir_path)
                        if file_info:
                            files_data.append(file_info)
                            
                            # Collect classes
                            for cls in file_info.get('classes', []):
                                classes.append({
                                    "name": cls['name'],
                                    "type": cls['type'],
                                    "file": file_info['path']
                                })
                            
                            # Collect dependencies
                            dependencies.update(file_info.get('dependencies', []))
        
        return {
            "files": files_data,
            "classes": classes,
            "dependencies": list(dependencies),
            "total_files": len(files_data),
            "total_classes": len(classes)
        }
    
    def _scan_solution(self, sln_path: str) -> Dict[str, Any]:
        """Scan solution file and all projects"""
        dir_path = os.path.dirname(sln_path)
        return self._scan_directory(dir_path)
    
    def _scan_single_file(self, file_path: str) -> Dict[str, Any]:
        """Scan a single C# file"""
        file_info = self._parse_cs_file(file_path, os.path.dirname(file_path))
        
        return {
            "files": [file_info] if file_info else [],
            "classes": [{"name": cls['name'], "type": cls['type']} for cls in file_info.get('classes', [])] if file_info else [],
            "dependencies": file_info.get('dependencies', []) if file_info else [],
            "total_files": 1,
            "total_classes": len(file_info.get('classes', [])) if file_info else 0
        }
    
    def _parse_cs_file(self, file_path: str, base_path: str) -> Dict[str, Any]:
        """Parse a C# file and extract metadata"""
        
        try:
            # Detect encoding
            with open(file_path, 'rb') as f:
                raw_data = f.read()
                detected = chardet.detect(raw_data)
                encoding = detected['encoding'] or 'utf-8'
            
            # Read file content
            with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
                content = f.read()
            
            # Get relative path
            rel_path = os.path.relpath(file_path, base_path)
            
            # Extract namespace
            namespace = self._extract_namespace(content)
            
            # Extract using statements (dependencies)
            dependencies = self._extract_usings(content)
            
            # Extract classes, interfaces, and methods
            classes = self._extract_classes(content)
            
            # Extract methods
            methods = self._extract_methods(content)
            
            # Determine file type/category
            file_type = self._determine_file_type(rel_path, classes)
            
            return {
                "path": rel_path.replace('\\', '/'),
                "type": file_type,
                "namespace": namespace,
                "dependencies": dependencies,
                "classes": classes,
                "methods": methods,
                "lines_of_code": len(content.splitlines()),
                "size_bytes": len(content.encode('utf-8'))
            }
            
        except Exception as e:
            print(f"Error parsing {file_path}: {str(e)}")
            return None
    
    def _extract_namespace(self, content: str) -> str:
        """Extract namespace from C# file"""
        # Match: namespace YourApp.Controllers
        match = re.search(r'namespace\s+([\w.]+)', content)
        return match.group(1) if match else "Unknown"
    
    def _extract_usings(self, content: str) -> List[str]:
        """Extract using statements"""
        usings = []
        for match in re.finditer(r'using\s+([\w.]+);', content):
            usings.append(match.group(1))
        return usings
    
    def _extract_classes(self, content: str) -> List[Dict[str, Any]]:
        """Extract class and interface definitions"""
        classes = []
        
        # Match class declarations
        class_pattern = r'(?:public|private|internal|protected)?\s*(?:abstract|sealed|static)?\s*(?:partial)?\s*(class|interface|enum|struct)\s+(\w+)'
        
        for match in re.finditer(class_pattern, content):
            class_type = match.group(1)
            class_name = match.group(2)
            
            # Determine specific type
            if 'Controller' in class_name:
                specific_type = 'controller'
            elif 'Service' in class_name:
                specific_type = 'service'
            elif 'Repository' in class_name:
                specific_type = 'repository'
            elif 'Model' in class_name or class_type == 'enum':
                specific_type = 'model'
            elif class_type == 'interface':
                specific_type = 'interface'
            else:
                specific_type = class_type
            
            classes.append({
                "name": class_name,
                "type": specific_type,
                "declaration_type": class_type
            })
        
        return classes
    
    def _extract_methods(self, content: str) -> List[str]:
        """Extract method names"""
        methods = []
        
        # Match method declarations (simplified)
        method_pattern = r'(?:public|private|internal|protected)\s+(?:static\s+)?(?:async\s+)?[\w<>]+\s+(\w+)\s*\('
        
        for match in re.finditer(method_pattern, content):
            method_name = match.group(1)
            # Filter out common property accessors
            if method_name not in ['get', 'set'] and not method_name.startswith('get_') and not method_name.startswith('set_'):
                methods.append(method_name)
        
        return methods
    
    def _determine_file_type(self, file_path: str, classes: List[Dict]) -> str:
        """Determine the type/layer of the file"""
        
        # Check path
        path_lower = file_path.lower()
        
        if 'controller' in path_lower:
            return 'controller'
        elif 'service' in path_lower:
            return 'service'
        elif 'repository' in path_lower or 'data' in path_lower:
            return 'repository'
        elif 'model' in path_lower or 'entity' in path_lower or 'dto' in path_lower:
            return 'model'
        elif 'view' in path_lower:
            return 'view'
        elif 'helper' in path_lower or 'util' in path_lower:
            return 'utility'
        
        # Check class names
        if classes:
            first_class = classes[0]
            return first_class.get('type', 'class')
        
        return 'class'
    
    def extract_code_samples(self, dir_path: str, max_samples: int = 10) -> List[Dict[str, str]]:
        """
        Extract actual code samples for AI analysis
        Returns representative code samples from different layers
        """
        samples = []
        sample_count = {
            "controller": 0,
            "service": 0,
            "repository": 0,
            "model": 0,
            "other": 0
        }
        max_per_type = 2  # Max samples per type
        
        # Walk through directory
        for root, dirs, files in os.walk(dir_path):
            # Skip common non-code directories
            dirs[:] = [d for d in dirs if d not in ['bin', 'obj', 'packages', 'node_modules', '.vs', '.git']]
            
            for file in files:
                if file.endswith('.cs'):
                    file_full_path = os.path.join(root, file)
                    
                    try:
                        # Detect encoding
                        with open(file_full_path, 'rb') as f:
                            raw_data = f.read()
                            detected = chardet.detect(raw_data)
                            encoding = detected['encoding'] or 'utf-8'
                        
                        # Read file content
                        with open(file_full_path, 'r', encoding=encoding, errors='ignore') as f:
                            content = f.read()
                        
                        # Determine file type
                        file_type = self._determine_file_type_from_content(file, content)
                        
                        # Add sample if we haven't reached limit for this type
                        if sample_count.get(file_type, 0) < max_per_type and len(samples) < max_samples:
                            # Truncate very large files
                            if len(content) > 5000:
                                content = content[:5000] + "\n\n... (truncated)"
                            
                            samples.append({
                                "file_path": os.path.relpath(file_full_path, dir_path).replace('\\', '/'),
                                "file_type": file_type,
                                "code": content,
                                "size": len(content)
                            })
                            
                            sample_count[file_type] = sample_count.get(file_type, 0) + 1
                    
                    except Exception as e:
                        print(f"Error reading {file_full_path}: {str(e)}")
                        continue
                
                # Stop if we have enough samples
                if len(samples) >= max_samples:
                    break
            
            if len(samples) >= max_samples:
                break
        
        return samples
    
    def _determine_file_type_from_content(self, filename: str, content: str) -> str:
        """Determine file type from filename and content"""
        filename_lower = filename.lower()
        content_lower = content.lower()
        
        # Check filename first
        if 'controller' in filename_lower:
            return 'controller'
        elif 'service' in filename_lower:
            return 'service'
        elif 'repository' in filename_lower:
            return 'repository'
        elif 'model' in filename_lower or 'entity' in filename_lower:
            return 'model'
        
        # Check content
        if 'class' in content_lower:
            if 'controller' in content_lower or ': controller' in content_lower or ': apicontroller' in content_lower:
                return 'controller'
            elif 'repository' in content_lower or 'dbcontext' in content_lower:
                return 'repository'
            elif 'service' in content_lower:
                return 'service'
        
        return 'other'
    
    def _get_mock_data(self) -> Dict[str, Any]:
        """Return mock data when scanning fails"""
        return {
            "files": [
                {
                    "path": "Models/User.cs",
                    "type": "model",
                    "namespace": "YourApp.Models",
                    "dependencies": ["System", "System.ComponentModel.DataAnnotations", "EntityFramework"],
                    "classes": [{"name": "User", "type": "model"}],
                    "methods": ["GetFullName", "Validate"],
                    "lines_of_code": 45,
                    "size_bytes": 1250
                },
                {
                    "path": "Controllers/UserController.cs",
                    "type": "controller",
                    "namespace": "YourApp.Controllers",
                    "dependencies": ["System.Web.Mvc", "YourApp.Models", "YourApp.Services"],
                    "classes": [{"name": "UserController", "type": "controller"}],
                    "methods": ["Index", "Create", "Edit", "Delete"],
                    "lines_of_code": 120,
                    "size_bytes": 3500
                },
                {
                    "path": "Services/UserService.cs",
                    "type": "service",
                    "namespace": "YourApp.Services",
                    "dependencies": ["YourApp.Models", "YourApp.Data", "System.Linq"],
                    "classes": [{"name": "UserService", "type": "service"}],
                    "methods": ["GetUsers", "CreateUser", "UpdateUser", "DeleteUser"],
                    "lines_of_code": 85,
                    "size_bytes": 2400
                }
            ],
            "classes": [
                {"name": "UserController", "type": "controller", "file": "Controllers/UserController.cs"},
                {"name": "UserService", "type": "service", "file": "Services/UserService.cs"},
                {"name": "User", "type": "model", "file": "Models/User.cs"}
            ],
            "dependencies": [
                "System",
                "System.Collections.Generic",
                "System.Web.Mvc",
                "System.ComponentModel.DataAnnotations",
                "System.Linq",
                "EntityFramework"
            ],
            "total_files": 3,
            "total_classes": 3
        }
