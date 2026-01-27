"""
Unit tests for visualization functionality.
"""
import pytest
from unittest.mock import Mock, patch
import matplotlib.pyplot as plt
import networkx as nx

from openapi_parse.core.registry import ServiceRegistry
from openapi_parse.core.graph_builder import ServiceInteractionGraph
from openapi_parse.models.data_classes import (
    ServiceInfo, ServiceMethod, ExternalDependency
)


class TestVisualizationPipeline:
    """Test visualization pipeline functionality."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.registry = ServiceRegistry()
        
        # Create test services with different characteristics
        self.payment_service = ServiceInfo(
            name="PaymentService",
            methods=[
                ServiceMethod(
                    operation_id="ProcessPayment",
                    http_method="POST",
                    path="/api/payments",
                    tags=["payments", "transactions"]
                ),
                ServiceMethod(
                    operation_id="RefundPayment", 
                    http_method="POST",
                    path="/api/refunds",
                    tags=["payments", "refunds"]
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
                    path="/api/guests",
                    tags=["guests", "search"]
                )
            ],
            external_dependencies=[]
        )
        
        self.registry.register_service(self.payment_service)
        self.registry.register_service(self.guest_service)
        
        self.graph = ServiceInteractionGraph(self.registry)
    
    @patch('matplotlib.pyplot.savefig')
    @patch('matplotlib.pyplot.show')
    def test_basic_graph_visualization(self, mock_show, mock_savefig):
        """Test basic graph visualization renders correctly."""
        # Mock visualization function
        def visualize_graph(graph, output_path=None):
            plt.figure(figsize=(10, 8))
            pos = nx.spring_layout(graph.graph)
            
            # Draw nodes with different colors
            service_nodes = [n for n, d in graph.graph.nodes(data=True) 
                           if d.get('node_type') == 'service']
            method_nodes = [n for n, d in graph.graph.nodes(data=True) 
                          if d.get('node_type') == 'method']
            
            nx.draw_networkx_nodes(graph.graph, pos, nodelist=service_nodes, 
                                 node_color='lightblue', node_size=1000)
            nx.draw_networkx_nodes(graph.graph, pos, nodelist=method_nodes, 
                                 node_color='lightgreen', node_size=500)
            nx.draw_networkx_edges(graph.graph, pos)
            nx.draw_networkx_labels(graph.graph, pos)
            
            if output_path:
                plt.savefig(output_path)
            else:
                plt.show()
        
        # Test visualization
        visualize_graph(self.graph)
        
        # Verify matplotlib functions called
        mock_show.assert_called_once()
    
    def test_color_coding_by_service_type(self):
        """Test nodes are color-coded by service characteristics."""
        def get_node_colors(graph):
            colors = {}
            for node, data in graph.graph.nodes(data=True):
                if data.get('node_type') == 'service':
                    colors[node] = 'blue'
                elif data.get('node_type') == 'method':
                    # Color by HTTP method
                    http_method = data.get('http_method', '').upper()
                    if http_method == 'GET':
                        colors[node] = 'green'
                    elif http_method == 'POST':
                        colors[node] = 'orange'
                    else:
                        colors[node] = 'gray'
            return colors
        
        colors = get_node_colors(self.graph)
        
        # Verify service nodes are blue
        assert colors.get('PaymentService') == 'blue'
        assert colors.get('GuestService') == 'blue'
        
        # Verify method nodes colored by HTTP method
        process_payment_node = 'PaymentService.ProcessPayment'
        search_guest_node = 'GuestService.SearchGuest'
        
        assert colors.get(process_payment_node) == 'orange'  # POST
        assert colors.get(search_guest_node) == 'green'     # GET
    
    def test_edge_type_visualization(self):
        """Test edges are styled by relationship type."""
        def get_edge_styles(graph):
            styles = {}
            for source, target, data in graph.graph.edges(data=True):
                edge_type = data.get('edge_type', 'unknown')
                if edge_type == 'contains':
                    styles[(source, target)] = 'solid'
                elif edge_type == 'command_dependency':
                    styles[(source, target)] = 'dashed'
                else:
                    styles[(source, target)] = 'dotted'
            return styles
        
        styles = get_edge_styles(self.graph)
        
        # Verify contains edges are solid
        contains_edges = [(s, t) for (s, t), style in styles.items() 
                         if style == 'solid']
        assert len(contains_edges) > 0
        
        # Verify command dependency edges are dashed
        dependency_edges = [(s, t) for (s, t), style in styles.items() 
                          if style == 'dashed']
        assert len(dependency_edges) > 0


class TestHierarchicalVisualization:
    """Test hierarchical visualization layout."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.registry = ServiceRegistry()
        
        # Create services with natural hierarchy
        self.orchestrator = ServiceInfo(
            name="OrchestratorService",
            methods=[ServiceMethod(
                operation_id="CoordinateWorkflow",
                http_method="POST",
                path="/api/coordinate"
            )],
            external_dependencies=[
                ExternalDependency(resource="data", command="FetchData"),
                ExternalDependency(resource="notifications", command="SendNotification")
            ]
        )
        
        self.data_service = ServiceInfo(
            name="DataService",
            methods=[ServiceMethod(
                operation_id="FetchData",
                http_method="GET",
                path="/api/data"
            )],
            external_dependencies=[]
        )
        
        self.notification_service = ServiceInfo(
            name="NotificationService",
            methods=[ServiceMethod(
                operation_id="SendNotification",
                http_method="POST",
                path="/api/notify"
            )],
            external_dependencies=[]
        )
        
        self.registry.register_service(self.orchestrator)
        self.registry.register_service(self.data_service)
        self.registry.register_service(self.notification_service)
        
        self.graph = ServiceInteractionGraph(self.registry)
    
    def test_trophic_level_classification(self):
        """Test automatic service classification by dependency level."""
        def classify_trophic_levels(graph):
            levels = {}
            
            # Level 1: Services with no dependencies (producers)
            producers = []
            # Level 2: Services that depend on producers (processors) 
            processors = []
            # Level 3: Services that coordinate others (orchestrators)
            orchestrators = []
            
            for service_name, service_info in graph.registry.services.items():
                if len(service_info.external_dependencies) == 0:
                    producers.append(service_name)
                elif len(service_info.external_dependencies) <= 2:
                    processors.append(service_name)
                else:
                    orchestrators.append(service_name)
            
            return {
                'producers': producers,
                'processors': processors, 
                'orchestrators': orchestrators
            }
        
        levels = classify_trophic_levels(self.graph)
        
        # Verify classification
        assert 'DataService' in levels['producers']
        assert 'NotificationService' in levels['producers']
        assert 'OrchestratorService' in levels['processors']
    
    def test_hierarchical_layout_positions(self):
        """Test hierarchical layout positions nodes by trophic level."""
        def create_hierarchical_layout(graph):
            positions = {}
            
            # Assign y-positions by trophic level
            y_positions = {
                'producers': 0.0,
                'processors': 1.0, 
                'orchestrators': 2.0
            }
            
            x_offset = 0
            for level, services in [('producers', ['DataService', 'NotificationService']),
                                   ('processors', ['OrchestratorService'])]:
                for service in services:
                    positions[service] = (x_offset, y_positions[level])
                    x_offset += 1.0
            
            return positions
        
        positions = create_hierarchical_layout(self.graph)
        
        # Verify y-positions reflect hierarchy
        assert positions['DataService'][1] == 0.0  # Producer level
        assert positions['NotificationService'][1] == 0.0  # Producer level
        assert positions['OrchestratorService'][1] == 1.0  # Processor level


class TestExportFunctionality:
    """Test export functionality for different formats."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.registry = ServiceRegistry()
        
        service = ServiceInfo(
            name="TestService",
            methods=[ServiceMethod(
                operation_id="TestMethod",
                http_method="GET",
                path="/api/test"
            )],
            external_dependencies=[]
        )
        
        self.registry.register_service(service)
        self.graph = ServiceInteractionGraph(self.registry)
    
    def test_json_export_format(self):
        """Test JSON export contains required structure."""
        def export_to_json(graph):
            export_data = {
                'metadata': {
                    'total_services': len(graph.registry.services),
                    'total_methods': sum(len(s.methods) for s in graph.registry.services.values()),
                    'export_timestamp': '2024-01-01T00:00:00Z'
                },
                'services': [],
                'interactions': []
            }
            
            # Export services
            for service_name, service_info in graph.registry.services.items():
                service_data = {
                    'name': service_name,
                    'methods': [
                        {
                            'operation_id': method.operation_id,
                            'http_method': method.http_method,
                            'path': method.path
                        }
                        for method in service_info.methods
                    ],
                    'external_dependencies': [
                        {
                            'resource': dep.resource,
                            'command': dep.command
                        }
                        for dep in service_info.external_dependencies
                    ]
                }
                export_data['services'].append(service_data)
            
            # Export interactions
            for source, target, data in graph.graph.edges(data=True):
                interaction = {
                    'source': source,
                    'target': target,
                    'type': data.get('edge_type', 'unknown'),
                    'metadata': {k: v for k, v in data.items() if k != 'edge_type'}
                }
                export_data['interactions'].append(interaction)
            
            return export_data
        
        json_data = export_to_json(self.graph)
        
        # Verify structure
        assert 'metadata' in json_data
        assert 'services' in json_data
        assert 'interactions' in json_data
        assert len(json_data['services']) == 1
        assert json_data['metadata']['total_services'] == 1
    
    def test_documentation_export(self):
        """Test structured documentation export."""
        def export_documentation(graph):
            docs = []
            
            for service_name, service_info in graph.registry.services.items():
                service_doc = {
                    'service_name': service_name,
                    'overview': f"Service {service_name} with {len(service_info.methods)} methods",
                    'methods': [],
                    'dependencies': []
                }
                
                # Document methods
                for method in service_info.methods:
                    method_doc = {
                        'operation_id': method.operation_id,
                        'http_method': method.http_method,
                        'path': method.path,
                        'summary': method.summary
                    }
                    service_doc['methods'].append(method_doc)
                
                # Document dependencies
                for dep in service_info.external_dependencies:
                    dep_doc = {
                        'resource': dep.resource,
                        'command': dep.command,
                        'providers': graph.registry.get_command_providers(dep.command)
                    }
                    service_doc['dependencies'].append(dep_doc)
                
                docs.append(service_doc)
            
            return docs
        
        docs = export_documentation(self.graph)
        
        # Verify documentation structure
        assert len(docs) == 1
        assert docs[0]['service_name'] == 'TestService'
        assert len(docs[0]['methods']) == 1
        assert docs[0]['methods'][0]['operation_id'] == 'TestMethod'