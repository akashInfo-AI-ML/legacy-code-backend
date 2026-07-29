from typing import Dict, List, Any
import networkx as nx
import json


class DependencyGraphBuilder:
    """Build dependency graphs from scanned code"""
    
    def build_graph(self, scan_results: Dict[str, Any]) -> Dict[str, Any]:
        """Build networkx graph from scan results"""
        
        G = nx.DiGraph()
        nodes = []
        edges = []
        layers = set()
        
        # Add files as nodes
        for file_info in scan_results.get("files", []):
            file_path = file_info["path"]
            namespace = file_info["namespace"]
            
            # Determine layer
            if "Controller" in file_path:
                layer = "Presentation"
            elif "Service" in file_path:
                layer = "Business Logic"
            elif "Model" in file_path:
                layer = "Data Model"
            else:
                layer = "Other"
            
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
            }
        }
