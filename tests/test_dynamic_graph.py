"""
Unit tests for ServiceInteractionGraph dynamic functionality.
"""
import pytest
from unittest.mock import Mock
import networkx as nx

from openapi_parse.core.registry import ServiceRegistry
from openapi_parse.core.graph_builder import ServiceInteractionGraph
from openapi_parse.models.data_classes import (
    ServiceInfo, ServiceMethod, ExternalDependency
)


class TestServiceInteractionGraph:
    """Test dynamic graph management functionality."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.registry = ServiceRegistry()
        
        # Create test services
        self.payment_service = ServiceInfo(
            name="PaymentService",
            methods=[
                ServiceMethod(
                    operation_id="ProcessPayment",
                    http_method="POST",
                    path="/api/payments"
                )
            ],
            external_dependencies=[
                ExternalDependency(resource="guests", command="SearchGuest")
            ]
        )
        
        self.guest_service = ServiceInfo(
            name="GuestService", 
            methods=[
                ServiceMethod(
                    operation_id="SearchGuest",
                    http_method="GET", 
                    path="/api/guests"
                )
            ],
            external_dependencies=[]
        )
        
        # Register services
        self.registry.register_service(self.payment_service)
        self.registry.register_service(self.guest_service)
        
        self.graph = ServiceInteractionGraph(self.registry)
    
    def test_graph_initialization(self):
        """Test graph builds correctly from registry."""
        assert len(self.graph.graph.nodes) > 0
        assert "PaymentService" in self.graph.graph.nodes
        assert "GuestService" in self.graph.graph.nodes
    
    def test_add_service_updates_graph(self):
        """Test adding service rebuilds graph."""
        new_service = ServiceInfo(
            name="NotificationService",
            methods=[ServiceMethod(
                operation_id="SendNotification",
                http_method="POST",
                path="/api/notifications"
            )],
            external_dependencies=[]
        )
        
        initial_nodes = len(self.graph.graph.nodes)
        self.graph.add_service(new_service)
        
        assert len(self.graph.graph.nodes) > initial_nodes
        assert "NotificationService" in self.graph.graph.nodes
    
    def test_remove_service_cascade_delete(self):
        """Test removing service cleans up all related nodes."""
        service_name = "PaymentService"
        initial_nodes = len(self.graph.graph.nodes)
        
        # Verify service and method nodes exist
        service_nodes = [n for n in self.graph.graph.nodes if n == service_name]
        method_nodes = [n for n in self.graph.graph.nodes if n.startswith(f"{service_name}.")]
        
        assert len(service_nodes) > 0
        assert len(method_nodes) > 0
        
        self.graph.remove_service(service_name)
        
        # Verify cascade deletion
        assert service_name not in self.graph.graph.nodes
        remaining_method_nodes = [n for n in self.graph.graph.nodes if n.startswith(f"{service_name}.")]
        assert len(remaining_method_nodes) == 0
        assert len(self.graph.graph.nodes) < initial_nodes
    
    def test_update_service_rebuilds_graph(self):
        """Test updating service rebuilds affected edges."""
        # Update service with new method
        updated_service = ServiceInfo(
            name="PaymentService",
            methods=[
                ServiceMethod(
                    operation_id="ProcessPayment", 
                    http_method="POST",
                    path="/api/payments"
                ),
                ServiceMethod(
                    operation_id="RefundPayment",
                    http_method="POST", 
                    path="/api/payments/refund"
                )
            ],
            external_dependencies=[
                ExternalDependency(resource="guests", command="SearchGuest")
            ]
        )
        
        self.graph.update_service(updated_service)
        
        # Verify new method node exists
        refund_node = "PaymentService.RefundPayment"
        assert refund_node in self.graph.graph.nodes
    
    def test_get_services_dependent_on(self):
        """Test finding services that depend on specific operation."""
        dependent_services = self.graph.get_services_dependent_on("SearchGuest")
        
        # PaymentService should depend on SearchGuest from GuestService
        assert "PaymentService" in dependent_services
    
    def test_get_interaction_summary(self):
        """Test interaction summary statistics."""
        summary = self.graph.get_interaction_summary()
        
        assert "total_services" in summary
        assert "total_methods" in summary
        assert "command_dependencies" in summary
        assert "cross_service_calls" in summary
        
        assert summary["total_services"] == 2
        assert summary["total_methods"] == 2


class TestCommandResolution:
    """Test command resolution engine functionality."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.registry = ServiceRegistry()
        
        # Create services with overlapping commands
        self.service_a = ServiceInfo(
            name="ServiceA",
            methods=[ServiceMethod(
                operation_id="SearchResource",
                http_method="GET",
                path="/api/search"
            )],
            external_dependencies=[
                ExternalDependency(resource="data", command="FetchData")
            ]
        )
        
        self.service_b = ServiceInfo(
            name="ServiceB", 
            methods=[
                ServiceMethod(
                    operation_id="FetchData",
                    http_method="GET",
                    path="/api/data"
                ),
                ServiceMethod(
                    operation_id="SearchResource", 
                    http_method="GET",
                    path="/api/search-alt"
                )
            ],
            external_dependencies=[]
        )
        
        self.registry.register_service(self.service_a)
        self.registry.register_service(self.service_b)
        
        self.graph = ServiceInteractionGraph(self.registry)
    
    def test_multi_target_command_resolution(self):
        """Test command resolution finds all providers."""
        # SearchResource is provided by both services
        providers = self.registry.get_services_with_operation("SearchResource")
        
        assert len(providers) == 2
        assert "ServiceA" in providers
        assert "ServiceB" in providers
    
    def test_command_dependency_edges_created(self):
        """Test dependency edges connect to all command providers."""
        # ServiceA depends on FetchData, ServiceB provides it
        fetch_data_edges = [
            (source, target, data) for source, target, data in self.graph.graph.edges(data=True)
            if data.get("edge_type") == "command_dependency" and data.get("command") == "FetchData"
        ]
        
        assert len(fetch_data_edges) == 1
        source, target, data = fetch_data_edges[0]
        assert source.startswith("ServiceA.")
        assert target == "ServiceB.FetchData"


class TestReactiveEdgeSystem:
    """Test reactive edge updates when registry changes."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.registry = ServiceRegistry()
        self.graph = ServiceInteractionGraph(self.registry)
    
    def test_graph_rebuilds_on_registry_change(self):
        """Test graph automatically updates when registry changes."""
        # Add initial service
        service1 = ServiceInfo(
            name="Service1",
            methods=[ServiceMethod(
                operation_id="Method1",
                http_method="GET",
                path="/api/method1"
            )],
            external_dependencies=[]
        )
        
        self.graph.add_service(service1)
        initial_edges = len(self.graph.graph.edges)
        
        # Add dependent service
        service2 = ServiceInfo(
            name="Service2", 
            methods=[ServiceMethod(
                operation_id="Method2",
                http_method="POST",
                path="/api/method2"
            )],
            external_dependencies=[
                ExternalDependency(resource="service1", command="Method1")
            ]
        )
        
        self.graph.add_service(service2)
        
        # Verify new dependency edges created
        assert len(self.graph.graph.edges) > initial_edges
        
        # Check dependency edge exists
        dependency_edges = [
            (source, target, data) for source, target, data in self.graph.graph.edges(data=True)
            if data.get("edge_type") == "command_dependency"
        ]
        
        assert len(dependency_edges) == 1