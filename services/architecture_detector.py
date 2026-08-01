from typing import Dict, List, Any, Set
import re


class ArchitecturePatternDetector:
    """
    Enhanced architecture pattern detector that analyzes code structure
    to identify current architecture patterns and anti-patterns
    """
    
    def __init__(self):
        self.detected_patterns = []
        self.framework_features = []
        self.anti_patterns = []
    
    def detect_patterns(self, scan_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze scan results to detect architecture patterns
        """
        files = scan_results.get("files", [])
        classes = scan_results.get("classes", [])
        
        patterns = {
            "detected_patterns": [],
            "framework_versions": {},
            "architectural_style": "Unknown",
            "layer_structure": {},
            "data_access_patterns": [],
            "dependency_injection": False,
            "framework_features": [],
            "anti_patterns": [],
            "modernization_signals": {}
        }
        
        # 1. Detect MVC/Web Forms/Web API
        mvc_score = self._detect_mvc_pattern(files, classes)
        webforms_score = self._detect_webforms_pattern(files)
        webapi_score = self._detect_webapi_pattern(files, classes)
        
        # 2. Detect Clean Architecture / DDD
        clean_arch_score = self._detect_clean_architecture(files, classes)
        ddd_score = self._detect_ddd_pattern(files, classes)
        
        # 3. Detect N-Tier / Layered Architecture
        layered_score = self._detect_layered_architecture(files)
        
        # 4. Detect Repository Pattern
        repository_score = self._detect_repository_pattern(classes)
        
        # 5. Detect Dependency Injection
        di_detected = self._detect_dependency_injection(files)
        patterns["dependency_injection"] = di_detected
        
        # 6. Detect Entity Framework version and patterns
        ef_info = self._detect_entity_framework(files)
        if ef_info:
            patterns["framework_versions"]["EntityFramework"] = ef_info
        
        # 7. Detect ASP.NET version
        aspnet_info = self._detect_aspnet_version(files)
        if aspnet_info:
            patterns["framework_versions"]["ASP.NET"] = aspnet_info
        
        # 8. Build pattern list with confidence scores
        pattern_scores = [
            ("ASP.NET MVC", mvc_score),
            ("ASP.NET Web Forms", webforms_score),
            ("ASP.NET Web API", webapi_score),
            ("Clean Architecture", clean_arch_score),
            ("Domain-Driven Design", ddd_score),
            ("Layered/N-Tier Architecture", layered_score),
            ("Repository Pattern", repository_score)
        ]
        
        # Filter and sort patterns by confidence
        for pattern_name, score in pattern_scores:
            if score > 0.3:  # Threshold for detection
                patterns["detected_patterns"].append({
                    "name": pattern_name,
                    "confidence": round(score, 2),
                    "evidence": self._get_pattern_evidence(pattern_name, files, classes)
                })
        
        # Sort by confidence
        patterns["detected_patterns"].sort(key=lambda x: x["confidence"], reverse=True)
        
        # 9. Determine primary architectural style
        if patterns["detected_patterns"]:
            patterns["architectural_style"] = patterns["detected_patterns"][0]["name"]
        
        # 10. Analyze layer structure
        patterns["layer_structure"] = self._analyze_layer_structure(files)
        
        # 11. Detect data access patterns
        patterns["data_access_patterns"] = self._detect_data_access_patterns(files, classes)
        
        # 12. Detect anti-patterns
        patterns["anti_patterns"] = self._detect_anti_patterns(files, classes, scan_results)
        
        # 13. Framework features
        patterns["framework_features"] = self._detect_framework_features(files)
        
        # 14. Modernization signals
        patterns["modernization_signals"] = self._calculate_modernization_signals(patterns)
        
        return patterns
    
    def _detect_mvc_pattern(self, files: List[Dict], classes: List[Dict]) -> float:
        """Detect ASP.NET MVC pattern"""
        score = 0.0
        evidence = []
        
        # Check for Controllers
        controllers = [c for c in classes if c.get("type") == "controller" or "Controller" in c.get("name", "")]
        if controllers:
            score += 0.4
            evidence.append(f"Found {len(controllers)} controllers")
        
        # Check for Views (cshtml, aspx)
        views = [f for f in files if f.get("path", "").endswith((".cshtml", ".vbhtml"))]
        if views:
            score += 0.3
            evidence.append(f"Found {len(views)} views")
        
        # Check for Models
        models = [c for c in classes if c.get("type") == "model" or "Model" in c.get("name", "")]
        if models:
            score += 0.3
            evidence.append(f"Found {len(models)} models")
        
        return min(score, 1.0)
    
    def _detect_webforms_pattern(self, files: List[Dict]) -> float:
        """Detect ASP.NET Web Forms pattern"""
        score = 0.0
        
        # Check for .aspx files
        aspx_files = [f for f in files if f.get("path", "").endswith(".aspx")]
        if aspx_files:
            score += 0.5
        
        # Check for code-behind files (.aspx.cs)
        codebehind = [f for f in files if ".aspx.cs" in f.get("path", "")]
        if codebehind:
            score += 0.5
        
        return min(score, 1.0)
    
    def _detect_webapi_pattern(self, files: List[Dict], classes: List[Dict]) -> float:
        """Detect ASP.NET Web API pattern"""
        score = 0.0
        
        # Check for ApiController inheritance
        api_controllers = [c for c in classes if "ApiController" in c.get("name", "") or c.get("type") == "controller"]
        if api_controllers:
            score += 0.5
        
        # Check for WebApiConfig or API routing
        config_files = [f for f in files if "WebApiConfig" in f.get("path", "") or "ApiConfig" in f.get("path", "")]
        if config_files:
            score += 0.5
        
        return min(score, 1.0)
    
    def _detect_clean_architecture(self, files: List[Dict], classes: List[Dict]) -> float:
        """Detect Clean Architecture pattern"""
        score = 0.0
        
        # Check for domain layer
        domain_indicators = ["Domain", "Core", "Entities"]
        has_domain = any(any(ind in f.get("path", "") for ind in domain_indicators) for f in files)
        if has_domain:
            score += 0.25
        
        # Check for application layer
        app_indicators = ["Application", "UseCase", "Command", "Query"]
        has_application = any(any(ind in f.get("path", "") or ind in f.get("namespace", "") for ind in app_indicators) for f in files)
        if has_application:
            score += 0.25
        
        # Check for infrastructure layer
        infra_indicators = ["Infrastructure", "Persistence", "Data"]
        has_infrastructure = any(any(ind in f.get("path", "") for ind in infra_indicators) for f in files)
        if has_infrastructure:
            score += 0.25
        
        # Check for interfaces in domain
        interfaces = [c for c in classes if c.get("declaration_type") == "interface"]
        if len(interfaces) > 3:
            score += 0.25
        
        return min(score, 1.0)
    
    def _detect_ddd_pattern(self, files: List[Dict], classes: List[Dict]) -> float:
        """Detect Domain-Driven Design patterns"""
        score = 0.0
        
        # Check for aggregate roots, value objects, entities
        ddd_indicators = ["AggregateRoot", "ValueObject", "DomainEvent", "Entity"]
        ddd_classes = [c for c in classes if any(ind in c.get("name", "") for ind in ddd_indicators)]
        
        if ddd_classes:
            score += 0.5
        
        # Check for bounded contexts
        if any("BoundedContext" in f.get("namespace", "") for f in files):
            score += 0.5
        
        return min(score, 1.0)
    
    def _detect_layered_architecture(self, files: List[Dict]) -> float:
        """Detect traditional N-Tier/Layered architecture"""
        score = 0.0
        layers_found = set()
        
        layer_indicators = {
            "Presentation": ["Controller", "View", "UI", "Web"],
            "Business": ["Service", "Business", "Logic", "Manager"],
            "Data": ["Repository", "Data", "DAL", "Persistence"]
        }
        
        for layer_name, indicators in layer_indicators.items():
            if any(any(ind in f.get("path", "") or ind in f.get("namespace", "") for ind in indicators) for f in files):
                layers_found.add(layer_name)
                score += 0.33
        
        return min(score, 1.0)
    
    def _detect_repository_pattern(self, classes: List[Dict]) -> float:
        """Detect Repository pattern"""
        repositories = [c for c in classes if "Repository" in c.get("name", "")]
        
        if len(repositories) > 0:
            return min(len(repositories) / 5.0, 1.0)  # Scale based on number
        
        return 0.0
    
    def _detect_dependency_injection(self, files: List[Dict]) -> bool:
        """Detect if Dependency Injection is used"""
        di_indicators = [
            "IServiceCollection",
            "AddScoped",
            "AddTransient",
            "AddSingleton",
            "ConfigureServices",
            "Startup.cs"
        ]
        
        for file_info in files:
            path = file_info.get("path", "")
            namespace = file_info.get("namespace", "")
            
            if any(ind in path or ind in namespace for ind in di_indicators):
                return True
        
        return False
    
    def _detect_entity_framework(self, files: List[Dict]) -> Dict[str, Any]:
        """Detect Entity Framework version and usage"""
        ef_info = {
            "detected": False,
            "version": "Unknown",
            "patterns": []
        }
        
        for file_info in files:
            deps = file_info.get("dependencies", [])
            
            # Check for EF Core
            if any("Microsoft.EntityFrameworkCore" in dep for dep in deps):
                ef_info["detected"] = True
                ef_info["version"] = "EF Core"
                ef_info["patterns"].append("Code First")
            
            # Check for EF 6
            elif any("EntityFramework" in dep for dep in deps):
                ef_info["detected"] = True
                ef_info["version"] = "EF 6"
            
            # Check for DbContext
            classes = file_info.get("classes", [])
            if any("DbContext" in c.get("name", "") for c in classes):
                ef_info["detected"] = True
                ef_info["patterns"].append("DbContext")
        
        return ef_info if ef_info["detected"] else None
    
    def _detect_aspnet_version(self, files: List[Dict]) -> Dict[str, str]:
        """Detect ASP.NET version"""
        for file_info in files:
            deps = file_info.get("dependencies", [])
            
            # ASP.NET Core
            if any("Microsoft.AspNetCore" in dep for dep in deps):
                return {"version": "ASP.NET Core", "framework": ".NET Core/.NET 5+"}
            
            # ASP.NET Framework
            elif any("System.Web" in dep for dep in deps):
                return {"version": "ASP.NET Framework", "framework": ".NET Framework"}
        
        return None
    
    def _analyze_layer_structure(self, files: List[Dict]) -> Dict[str, Any]:
        """Analyze the layer structure of the application"""
        layers = {
            "Presentation": [],
            "Business Logic": [],
            "Data Access": [],
            "Domain": [],
            "Infrastructure": [],
            "Other": []
        }
        
        for file_info in files:
            path = file_info.get("path", "")
            namespace = file_info.get("namespace", "")
            
            # Categorize into layers
            if any(x in path or x in namespace for x in ["Controller", "View", "UI", "Web", "API"]):
                layers["Presentation"].append(path)
            elif any(x in path or x in namespace for x in ["Service", "Business", "Manager", "Logic"]):
                layers["Business Logic"].append(path)
            elif any(x in path or x in namespace for x in ["Repository", "Data", "DAL", "Persistence"]):
                layers["Data Access"].append(path)
            elif any(x in path or x in namespace for x in ["Domain", "Core", "Entity", "Entities"]):
                layers["Domain"].append(path)
            elif any(x in path or x in namespace for x in ["Infrastructure", "External", "Integration"]):
                layers["Infrastructure"].append(path)
            else:
                layers["Other"].append(path)
        
        # Calculate layer metrics
        layer_metrics = {}
        total_files = len(files)
        
        for layer_name, layer_files in layers.items():
            if layer_files:
                layer_metrics[layer_name] = {
                    "file_count": len(layer_files),
                    "percentage": round(len(layer_files) / total_files * 100, 2) if total_files > 0 else 0,
                    "sample_files": layer_files[:5]  # First 5 files as samples
                }
        
        return layer_metrics
    
    def _detect_data_access_patterns(self, files: List[Dict], classes: List[Dict]) -> List[str]:
        """Detect data access patterns used"""
        patterns = []
        
        # Repository Pattern
        if any("Repository" in c.get("name", "") for c in classes):
            patterns.append("Repository Pattern")
        
        # Unit of Work
        if any("UnitOfWork" in c.get("name", "") for c in classes):
            patterns.append("Unit of Work")
        
        # Active Record
        if any("ActiveRecord" in c.get("name", "") for c in classes):
            patterns.append("Active Record")
        
        # Direct DbContext usage
        if any("DbContext" in c.get("name", "") for c in classes):
            patterns.append("DbContext (EF)")
        
        # ADO.NET
        if any(any("System.Data" in dep for dep in f.get("dependencies", [])) for f in files):
            patterns.append("ADO.NET (Direct SQL)")
        
        return patterns
    
    def _detect_anti_patterns(self, files: List[Dict], classes: List[Dict], scan_results: Dict) -> List[Dict[str, Any]]:
        """Detect anti-patterns and code smells"""
        anti_patterns = []
        
        # 1. God Classes (classes with too many methods)
        for file_info in files:
            methods = file_info.get("methods", [])
            if len(methods) > 20:
                anti_patterns.append({
                    "name": "God Class",
                    "severity": "high",
                    "description": f"Class with {len(methods)} methods",
                    "location": file_info.get("path"),
                    "impact": "Difficult to maintain and test"
                })
        
        # 2. Circular Dependencies (if detected in graph)
        cyclic_complexity = scan_results.get("architecture", {}).get("metrics", {}).get("cyclic_complexity", 0)
        if cyclic_complexity > 0:
            anti_patterns.append({
                "name": "Circular Dependencies",
                "severity": "high",
                "description": f"Found {cyclic_complexity} circular dependency chains",
                "impact": "Makes code difficult to refactor and test"
            })
        
        # 3. Tight Coupling (high dependency count)
        for file_info in files:
            deps = file_info.get("dependencies", [])
            if len(deps) > 15:
                anti_patterns.append({
                    "name": "High Coupling",
                    "severity": "medium",
                    "description": f"File has {len(deps)} dependencies",
                    "location": file_info.get("path"),
                    "impact": "Fragile code, changes ripple through system"
                })
        
        # 4. No Dependency Injection
        if not self._detect_dependency_injection(files):
            anti_patterns.append({
                "name": "No Dependency Injection",
                "severity": "medium",
                "description": "Application doesn't use DI container",
                "impact": "Difficult to test and swap implementations"
            })
        
        # 5. Large Files
        for file_info in files:
            loc = file_info.get("lines_of_code", 0)
            if loc > 500:
                anti_patterns.append({
                    "name": "Large File",
                    "severity": "low",
                    "description": f"File has {loc} lines of code",
                    "location": file_info.get("path"),
                    "impact": "Difficult to understand and maintain"
                })
        
        return anti_patterns
    
    def _detect_framework_features(self, files: List[Dict]) -> List[str]:
        """Detect framework features being used"""
        features = set()
        
        feature_indicators = {
            "ASP.NET Identity": ["Microsoft.AspNet.Identity", "IdentityUser", "UserManager"],
            "SignalR": ["SignalR", "Hub"],
            "Web API": ["ApiController", "WebApi"],
            "MVC": ["Controller", "ActionResult"],
            "Razor": [".cshtml", "RazorView"],
            "Entity Framework": ["DbContext", "EntityFramework"],
            "Dependency Injection": ["IServiceCollection", "ConfigureServices"],
            "Middleware": ["UseMiddleware", "IApplicationBuilder"],
            "Authentication": ["Authorize", "Authentication"],
            "CORS": ["UseCors", "EnableCors"]
        }
        
        for feature_name, indicators in feature_indicators.items():
            for file_info in files:
                path = file_info.get("path", "")
                deps = file_info.get("dependencies", [])
                
                if any(ind in path or any(ind in dep for dep in deps) for ind in indicators):
                    features.add(feature_name)
                    break
        
        return sorted(list(features))
    
    def _get_pattern_evidence(self, pattern_name: str, files: List[Dict], classes: List[Dict]) -> List[str]:
        """Get evidence for detected pattern"""
        evidence = []
        
        if pattern_name == "ASP.NET MVC":
            controllers = [c for c in classes if "Controller" in c.get("name", "")]
            if controllers:
                evidence.append(f"Found {len(controllers)} controllers")
            views = [f for f in files if ".cshtml" in f.get("path", "")]
            if views:
                evidence.append(f"Found {len(views)} views")
        
        elif pattern_name == "Repository Pattern":
            repos = [c for c in classes if "Repository" in c.get("name", "")]
            evidence.append(f"Found {len(repos)} repository classes")
        
        elif pattern_name == "Clean Architecture":
            evidence.append("Layered structure with domain separation")
            evidence.append("Interface-based abstractions detected")
        
        return evidence if evidence else ["Pattern detected based on code structure"]
    
    def _calculate_modernization_signals(self, patterns: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate signals indicating need for modernization"""
        signals = {
            "needs_modernization": False,
            "reasons": [],
            "priority": "low"
        }
        
        # Check framework version
        aspnet_version = patterns.get("framework_versions", {}).get("ASP.NET", {})
        if aspnet_version.get("framework") == ".NET Framework":
            signals["needs_modernization"] = True
            signals["reasons"].append("Using legacy .NET Framework")
            signals["priority"] = "high"
        
        # Check for Web Forms
        if any(p["name"] == "ASP.NET Web Forms" for p in patterns.get("detected_patterns", [])):
            signals["needs_modernization"] = True
            signals["reasons"].append("Using outdated Web Forms technology")
            signals["priority"] = "high"
        
        # Check for old EF version
        ef_version = patterns.get("framework_versions", {}).get("EntityFramework", {})
        if ef_version and "EF 6" in ef_version.get("version", ""):
            signals["reasons"].append("Using Entity Framework 6 (consider EF Core)")
            if signals["priority"] != "high":
                signals["priority"] = "medium"
        
        # Check for no DI
        if not patterns.get("dependency_injection"):
            signals["reasons"].append("No dependency injection container")
            if signals["priority"] == "low":
                signals["priority"] = "medium"
        
        # Check for anti-patterns
        anti_patterns = patterns.get("anti_patterns", [])
        if len(anti_patterns) > 5:
            signals["reasons"].append(f"Multiple anti-patterns detected ({len(anti_patterns)})")
            signals["needs_modernization"] = True
        
        return signals
