import networkx as nx
from typing import Dict, List, Set, Tuple, Optional
from openapi_parse.models.data_classes import (
    ServiceInfo, ServiceMethod, ExternalDependency
)
from openapi_parse.core.registry import ServiceRegistry


class ServiceInteractionGraph:
    def __init__(self, registry: ServiceRegistry):
        self.registry = registry
        self.graph = nx.DiGraph()
        self._build_graph()
    
    def _build_graph(self) -> None:
        """Build initial graph from registry data"""
        self.graph.clear()
        
        # Add service nodes
        for service_name in self.registry.services:
            self.graph.add_node(service_name, 
                            node_type="service")
        
        # Add method nodes and edges
        for service_name, service_info in self.registry.services.items():
            for method in service_info.methods:
                method_node = f"{service_name}.{method.operation_id}"
                self.graph.add_node(method_node,
                                node_type="method",
                                service=service_name,
                                http_method=method.http_method,
                                path=method.path)
                
                # Edge from service to method
                self.graph.add_edge(service_name, method_node, 
                                edge_type="contains")
                
                # Command dependency edges
                for dep in service_info.external_dependencies:
                    if dep.command:
                        # Find all services that provide this command
                        providers = self.registry.get_command_providers(dep.command)
                        for provider in providers:
                            if provider != service_name:  # Don't self-reference
                                # Create edge from method to provider's method
                                provider_method_node = f"{provider}.{dep.command}"
                                self.graph.add_edge(method_node, provider_method_node,
                                                edge_type="command_dependency",
                                                command=dep.command,
                                                resource=dep.resource)
    
    def remove_service(self, service_name: str) -> None:
        """Remove service and all its methods/edges with cascade delete"""
        # First remove registry reference
        self.registry.remove_service(service_name)
        
        # Then remove from graph
        nodes_to_remove = [service_name]
        
        # Find all method nodes for this service
        for node in self.graph.nodes():
            if node.startswith(f"{service_name}."):
                nodes_to_remove.append(node)
        
        # Remove cascade dependencies
        for node in nodes_to_remove:
            if node in self.graph:
                self.graph.remove_node(node)
        
        # Rebuild to clean up any orphaned edges
        self._build_graph()
    
    def add_service(self, service_info: ServiceInfo) -> None:
        """Add new service and update graph"""
        self.registry.register_service(service_info)
        self._build_graph()
    
    def update_service(self, service_info: ServiceInfo) -> None:
        """Update existing service and rebuild affected edges"""
        self.registry.register_service(service_info)  # Overwrites existing
        self._build_graph()
    
    def get_services_dependent_on(self, operation_id: str) -> List[str]:
        """Find all services that depend on a specific operation"""
        dependent_services = []
        
        # Find method node for this operation 
        for node in self.graph.nodes():
            if node.endswith(f".{operation_id}"):
                # Find all incoming edges (services depending on this method)
                for source, target, data in self.graph.in_edges(node, data=True):
                    if data.get("edge_type") == "command_dependency":
                        # Source is a method node, get its service
                        source_service = source.split('.')[0]
                        if source_service not in dependent_services:
                            dependent_services.append(source_service)
        
        return dependent_services
    
    def get_interaction_summary(self) -> Dict[str, int]:
        """Get summary of service interactions"""
        summary = {
            "total_services": len(self.registry.services),
            "total_methods": sum(len(s.methods) for s in self.registry.services.values()),
            "command_dependencies": 0,
            "cross_service_calls": 0
        }
        
        for source, target, data in self.graph.edges(data=True):
            if data.get("edge_type") == "command_dependency":
                summary["command_dependencies"] += 1
                source_service = source.split('.')[0]
                target_service = target.split('.')[0] if '.' in target else target
                if source_service != target_service:
                    summary["cross_service_calls"] += 1
        
        return summary
    
    def get_service_clusters(self) -> Dict[str, List[str]]:
        """Group services by x-extensions (natural clusters)"""
        clusters = {}
        for service_name, service_info in self.registry.services.items():
            # Use first x-extension key as cluster identifier, or 'default'
            cluster_name = list(service_info.x_extensions.keys())[0] if service_info.x_extensions else 'default'
            if cluster_name not in clusters:
                clusters[cluster_name] = []
            clusters[cluster_name].append(service_name)
        return clusters
