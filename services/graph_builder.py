from typing import Dict, List, Any
import networkx as nx
import json
from services.architecture_detector import ArchitecturePatternDetector


class DependencyGraphBuilder:
    """Build dependency graphs from scanned code"""
    
    def __init__(self):
        self.pattern_detector = ArchitecturePatternDetector()
    
    def build_graph(self, scan_results: Dict[str, Any]) -> Dict[str, Any]:
        """Build networkx graph from scan results with enhanced pattern detection"""
        
        G = nx.DiGraph()
        nodes = []
        edges = []
        layers = set()
        
        # First, detect architecture patterns
        architecture_patterns = self.pattern_detector.detect_patterns(scan_results)
        
        # Use detected patterns to better categorize files
        layer_structure = architecture_patterns.get("layer_structure", {})
        
        # Add files as nodes
        for file_info in scan_results.get("files", []):
            file_path = file_info["path"]
            namespace = file_info["namespace"]
            
            # Determine layer based on pattern detection or fallback to simple detection
            layer = self._determine_layer(file_path, namespace, layer_structure)
            
            layers.add(layer)
            
            G.add_node(file_path, namespace=namespace, layer=layer)
            nodes.append({
                "id": file_path,
                "label": file_path.split("/")[-1],
                "type": layer,
                "namespace": namespace
            })
        
        # Add edges (dependencies)
        for file_info in scan_results.get("files", []):
            source = file_info["path"]
            for dep in file_info.get("dependencies", []):
                # Find if dependency is in our files
                for target_info in scan_results.get("files", []):
                    if target_info["namespace"] in dep or dep in target_info.get("dependencies", []):
                        target = target_info["path"]
                        if source != target:
                            G.add_edge(source, target)
                            edges.append({
                                "source": source,
                                "target": target,
                                "type": "dependency"
                            })
        
        # Calculate metrics
        try:
            cyclic_complexity = len(list(nx.simple_cycles(G)))
        except:
            cyclic_complexity = 0
        
        return {
            "nodes": nodes,
            "edges": edges,
            "layers": list(layers),
            "metrics": {
                "node_count": len(nodes),
                "edge_count": len(edges),
                "cyclic_complexity": cyclic_complexity,
                "density": nx.density(G) if len(G) > 1 else 0
            },
            "architecture_patterns": architecture_patterns  # Include detected patterns
        }
    
    def _determine_layer(self, file_path: str, namespace: str, layer_structure: Dict) -> str:
        """Determine layer using detected patterns or fallback to simple detection"""
        
        # Check if file is in detected layer structure
        for layer_name, layer_info in layer_structure.items():
            if isinstance(layer_info, dict) and file_path in layer_info.get("sample_files", []):
                return layer_name
        
        # Fallback to simple pattern matching
        if "Controller" in file_path:
            return "Presentation"
        elif "Service" in file_path:
            return "Business Logic"
        elif "Model" in file_path or "Entity" in file_path:
            return "Data Model"
        elif "Repository" in file_path or "Data" in file_path:
            return "Data Access"
        elif "Domain" in file_path or "Core" in file_path:
            return "Domain"
        elif "Infrastructure" in file_path:
            return "Infrastructure"
        else:
            return "Other"
