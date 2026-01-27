#!/usr/bin/env python3
"""
Script to consume OpenAPI YAML fixture files, build interaction graph, and create visualizations.
"""
import os
import sys
from pathlib import Path
import argparse

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from openapi_parse.parser.openapi import OpenAPIParser
from openapi_parse.core.registry import ServiceRegistry
from openapi_parse.core.graph_builder import ServiceInteractionGraph


def load_yaml_fixtures(fixtures_dir: Path) -> ServiceRegistry:
    """Load all YAML fixtures into service registry."""
    print(f"Loading YAML fixtures from: {fixtures_dir}")
    
    registry = ServiceRegistry()
    yaml_files = list(fixtures_dir.glob("*.yaml"))
    
    if not yaml_files:
        print("No YAML files found in fixtures directory!")
        return registry
    
    print(f"Found {len(yaml_files)} YAML files:")
    
    for yaml_file in yaml_files:
        print(f"  - {yaml_file.name}")
        try:
            service_info = OpenAPIParser.parse_yaml_file(str(yaml_file))
            registry.register_service(service_info)
            print(f"    ✓ Loaded: {service_info.name} ({len(service_info.methods)} methods, {len(service_info.external_dependencies)} dependencies)")
        except Exception as e:
            print(f"    ✗ Error loading {yaml_file.name}: {e}")
    
    return registry


def build_graph(registry: ServiceRegistry) -> ServiceInteractionGraph:
    """Build interaction graph from registry."""
    print("\nBuilding interaction graph...")
    
    try:
        graph = ServiceInteractionGraph(registry)
        print("✓ Graph built successfully")
        
        # Display graph statistics
        summary = graph.get_interaction_summary()
        print(f"  - Total services: {summary['total_services']}")
        print(f"  - Total methods: {summary['total_methods']}")
        print(f"  - Command dependencies: {summary['command_dependencies']}")
        print(f"  - Cross-service calls: {summary['cross_service_calls']}")
        
        return graph
    except Exception as e:
        print(f"✗ Error building graph: {e}")
        return None


def display_service_details(registry: ServiceRegistry):
    """Display detailed information about loaded services."""
    print("\n" + "="*60)
    print("SERVICE DETAILS")
    print("="*60)
    
    for service_name, service_info in registry.services.items():
        print(f"\n📋 {service_name}")
        print(f"   Source: {service_info.source_file}")
        
        if service_info.x_extensions:
            print("   Extensions:")
            for ext_name, ext_value in service_info.x_extensions.items():
                print(f"     - {ext_name}: {ext_value}")
        
        if service_info.methods:
            print("   Methods:")
            for method in service_info.methods:
                print(f"     - {method.http_method} {method.path} ({method.operation_id})")
                if method.summary:
                    print(f"       Summary: {method.summary}")
                if method.tags:
                    print(f"       Tags: {', '.join(method.tags)}")
        
        if service_info.external_dependencies:
            print("   External Dependencies:")
            for dep in service_info.external_dependencies:
                print(f"     - {dep.resource}.{dep.command}")
                
                # Find providers of this command
                providers = registry.get_command_providers(dep.command)
                if providers:
                    print(f"       Provided by: {', '.join(providers)}")
                else:
                    print("       ⚠️  No providers found!")


def display_interaction_details(graph: ServiceInteractionGraph):
    """Display detailed information about service interactions."""
    print("\n" + "="*60)
    print("INTERACTION DETAILS")
    print("="*60)
    
    # Show dependency edges
    dependency_edges = [
        (source, target, data) for source, target, data in graph.graph.edges(data=True)
        if data.get("edge_type") == "command_dependency"
    ]
    
    if dependency_edges:
        print(f"\n🔗 Found {len(dependency_edges)} command dependencies:")
        for source, target, data in dependency_edges:
            print(f"  {source} → {target}")
            print(f"    Command: {data.get('command')}")
            print(f"    Resource: {data.get('resource')}")
    else:
        print("\n🔗 No command dependencies found.")
    
    # Show service clusters
    clusters = graph.get_service_clusters()
    if clusters:
        print(f"\n🏘️  Service clusters:")
        for cluster_name, services in clusters.items():
            print(f"  {cluster_name}: {', '.join(services)}")
    
    # Show which services depend on which operations
    print(f"\n📊 Service Dependencies:")
    for service_name, service_info in graph.registry.services.items():
        if service_info.external_dependencies:
            print(f"  {service_name} depends on:")
            for dep in service_info.external_dependencies:
                providers = graph.registry.get_command_providers(dep.command)
                if providers:
                    print(f"    - {dep.command} (from {', '.join(providers)})")
                else:
                    print(f"    - {dep.command} (⚠️  no providers)")


def create_text_visualization(graph: ServiceInteractionGraph):
    """Create a simple text-based visualization."""
    print("\n" + "="*60)
    print("TEXT VISUALIZATION")
    print("="*60)
    
    # Group services by their dependency level
    providers = set()
    consumers = set()
    
    for service_name, service_info in graph.registry.services.items():
        if service_info.external_dependencies:
            consumers.add(service_name)
        # Check if this service provides operations for others
        for method in service_info.methods:
            if graph.get_services_dependent_on(method.operation_id):
                providers.add(service_name)
    
    print(f"\n🏭 Service Providers (used by others): {sorted(providers) or 'None'}")
    print(f"👥 Service Consumers (depend on others): {sorted(consumers) or 'None'}")
    
    # Show dependency chains
    print(f"\n🔗 Dependency Chains:")
    for service_name, service_info in graph.registry.services.items():
        if service_info.external_dependencies:
            for dep in service_info.external_dependencies:
                providers = graph.registry.get_command_providers(dep.command)
                for provider in providers:
                    print(f"  {service_name} → {provider} ({dep.command})")


def create_mermaid_visualization(graph: ServiceInteractionGraph) -> str:
    """Create Mermaid diagram code for service interactions."""
    print("\n" + "="*60)
    print("MERMAID DIAGRAM")
    print("="*60)
    
    mermaid_lines = [
        "graph TD",
        "    %% Service Interaction Graph",
        "    %% Nodes represent services and methods",
        "    %% Edges show contains relationships and command dependencies",
        ""
    ]
    
    # Add nodes
    for node, data in graph.graph.nodes(data=True):
        node_type = data.get('node_type', 'unknown')
        if node_type == 'service':
            mermaid_lines.append(f"    {node}[({node})]")
        elif node_type == 'method':
            http_method = data.get('http_method', '')
            mermaid_lines.append(f"    {node}[{http_method} {node}]")
    
    # Add edges
    for source, target, data in graph.graph.edges(data=True):
        edge_type = data.get('edge_type', 'unknown')
        if edge_type == 'contains':
            mermaid_lines.append(f"    {source} --> {target}")
        elif edge_type == 'command_dependency':
            command = data.get('command', '')
            mermaid_lines.append(f"    {source} -.->|{command}| {target}")
    
    # Add styling
    mermaid_lines.extend([
        "",
        "    %% Styling",
        "    classDef service fill:#e1f5fe,stroke:#01579b,stroke-width:2px",
        "    classDef method fill:#f3e5f5,stroke:#4a148c,stroke-width:1px",
        "",
        "    %% Apply classes",
    ])
    
    # Apply classes to nodes
    for node, data in graph.graph.nodes(data=True):
        node_type = data.get('node_type', 'unknown')
        if node_type == 'service':
            mermaid_lines.append(f"    class {node} service")
        elif node_type == 'method':
            mermaid_lines.append(f"    class {node} method")
    
    mermaid_code = '\n'.join(mermaid_lines)
    print(mermaid_code)
    
    # Also save to file
    output_file = Path("service_graph.mmd")
    with open(output_file, 'w') as f:
        f.write(mermaid_code)
    print(f"\n📝 Mermaid diagram saved to: {output_file}")
    
    return mermaid_code


def create_simple_ascii_visualization(graph: ServiceInteractionGraph):
    """Create a simple ASCII visualization."""
    print("\n" + "="*60)
    print("ASCII VISUALIZATION")
    print("="*60)
    
    # Simple service-level view
    services = list(graph.registry.services.keys())
    if not services:
        print("No services to visualize.")
        return
    
    print(f"\nServices: {', '.join(services)}")
    
    # Show dependencies at service level
    print("\nDependencies:")
    for service_name in services:
        deps = []
        service_info = graph.registry.services[service_name]
        for dep in service_info.external_dependencies:
            providers = graph.registry.get_command_providers(dep.command)
            for provider in providers:
                deps.append(provider)
        
        if deps:
            print(f"  {service_name} → {', '.join(set(deps))}")
        else:
            print(f"  {service_name} → (no dependencies)")
    
    # Simple ASCII diagram
    print("\nASCII Diagram:")
    print("    " + "    ".join([s[:8] for s in services]))
    
    for i, service_name in enumerate(services):
        line = [f"{service_name[:8]:>8}"]
        for j, other_service in enumerate(services):
            if i == j:
                line.append("   ●   ")
            else:
                # Check if service_name depends on other_service
                has_dep = False
                service_info = graph.registry.services[service_name]
                for dep in service_info.external_dependencies:
                    providers = graph.registry.get_command_providers(dep.command)
                    if other_service in providers:
                        has_dep = True
                        break
                
                line.append("   ←   " if has_dep else "       ")
        print("    ".join(line))


def main():
    """Main script execution."""
    parser = argparse.ArgumentParser(description="Build and visualize OpenAPI service interaction graph")
    parser.add_argument(
        "--fixtures-dir", 
        default="tests/fixtures",
        help="Directory containing YAML fixture files (default: tests/fixtures)"
    )
    parser.add_argument(
        "--output-dir",
        default="output", 
        help="Directory to save visualization outputs (default: output)"
    )
    
    args = parser.parse_args()
    
    # Convert paths
    fixtures_dir = Path(args.fixtures_dir)
    output_dir = Path(args.output_dir)
    
    # Create output directory
    output_dir.mkdir(exist_ok=True)
    
    print("🔧 OpenAPI Service Interaction Graph Builder")
    print("=" * 60)
    
    # Load fixtures and build graph
    registry = load_yaml_fixtures(fixtures_dir)
    if not registry.services:
        print("No services loaded. Exiting.")
        return
    
    graph = build_graph(registry)
    if not graph:
        print("Failed to build graph. Exiting.")
        return
    
    # Display detailed information
    display_service_details(registry)
    display_interaction_details(graph)
    
    # Create visualizations
    create_text_visualization(graph)
    create_mermaid_visualization(graph)
    create_simple_ascii_visualization(graph)
    
    print(f"\n" + "="*60)
    print("✅ Analysis complete!")
    print(f"📁 Outputs saved to: {output_dir.absolute()}")
    print("="*60)


if __name__ == "__main__":
    main()