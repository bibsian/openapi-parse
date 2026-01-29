#!/usr/bin/env python3
"""
Script to consume OpenAPI YAML fixture files, build interaction graph, and create visualizations.
"""
import os
import sys
from pathlib import Path
import argparse
from typing import List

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
        return ServiceInteractionGraph(registry)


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


def create_detailed_mermaid_visualization(graph: ServiceInteractionGraph) -> str:
    """Create detailed Mermaid diagram code for service and method interactions."""
    print("\n" + "="*60)
    print("DETAILED MERMAID DIAGRAM (Services + Methods)")
    print("="*60)
    
    mermaid_lines = [
        "graph TD",
        "    %% Detailed Service Interaction Graph",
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
    output_file = Path("service_graph_detailed.mmd")
    with open(output_file, 'w') as f:
        f.write(mermaid_code)
    print(f"\n📝 Detailed Mermaid diagram saved to: {output_file}")
    
    return mermaid_code


def create_simple_mermaid_visualization(graph: ServiceInteractionGraph) -> str:
    """Create simple Mermaid diagram code for service-to-service interactions only."""
    print("\n" + "="*60)
    print("SIMPLE MERMAID DIAGRAM (Services Only)")
    print("="*60)
    
    mermaid_lines = [
        "graph TD",
        "    %% Service-to-Service Dependency Graph",
        "    %% Nodes represent services only",
        "    %% Edges show dependency relationships between services",
        ""
    ]
    
    # Get all services
    services = list(graph.registry.services.keys())
    
    # Add service nodes
    for service in services:
        mermaid_lines.append(f"    {service}[({service})]")
    
    # Build service-to-service dependency mapping
    service_dependencies = {}
    
    for service_name, service_info in graph.registry.services.items():
        dependencies = set()
        for dep in service_info.external_dependencies:
            providers = graph.registry.get_command_providers(dep.command)
            dependencies.update(providers)
        
        if dependencies:
            service_dependencies[service_name] = list(dependencies)
    
    # Add dependency edges
    for service, deps in service_dependencies.items():
        for dep_service in deps:
            if dep_service != service:  # Don't self-reference
                # Count how many dependencies this service has on the target
                dep_count = sum(1 for dep in graph.registry.services[service].external_dependencies 
                              if dep_service in graph.registry.get_command_providers(dep.command))
                
                if dep_count > 1:
                    mermaid_lines.append(f"    {service} -.->|{dep_count} commands| {dep_service}")
                else:
                    mermaid_lines.append(f"    {service} --> {dep_service}")
    
    # Identify different types of services for styling
    # Pure providers (only provide, don't depend)
    pure_providers = []
    # Pure consumers (only depend, don't provide)  
    pure_consumers = []
    # Mixed services (both provide and depend)
    mixed_services = []
    
    for service in services:
        is_provider = any(graph.get_services_dependent_on(method.operation_id) 
                        for method in graph.registry.services[service].methods)
        is_consumer = service in service_dependencies
        
        if is_provider and not is_consumer:
            pure_providers.append(service)
        elif is_consumer and not is_provider:
            pure_consumers.append(service)
        else:
            mixed_services.append(service)
    
    # Add styling
    mermaid_lines.extend([
        "",
        "    %% Styling",
        "    classDef provider fill:#e8f5e8,stroke:#2e7d32,stroke-width:2px",
        "    classDef consumer fill:#fff3e0,stroke:#f57c00,stroke-width:2px", 
        "    classDef mixed fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px",
        "",
        "    %% Apply classes",
    ])
    
    # Apply styling classes
    for service in pure_providers:
        mermaid_lines.append(f"    class {service} provider")
    for service in pure_consumers:
        mermaid_lines.append(f"    class {service} consumer")
    for service in mixed_services:
        mermaid_lines.append(f"    class {service} mixed")
    
    # Add legend
    mermaid_lines.extend([
        "",
        "    %% Legend",
        "    Provider[Pure Provider<br/>Only provides services]",
        "    Consumer[Pure Consumer<br/>Only uses services]", 
        "    Mixed[Mixed<br/>Both provides and uses]",
        "",
        "    class Provider provider",
        "    class Consumer consumer",
        "    class Mixed mixed",
    ])
    
    mermaid_code = '\n'.join(mermaid_lines)
    print(mermaid_code)
    
    # Also save to file
    output_file = Path("service_graph_simple.mmd")
    with open(output_file, 'w') as f:
        f.write(mermaid_code)
    print(f"\n📝 Simple Mermaid diagram saved to: {output_file}")
    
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
    create_detailed_mermaid_visualization(graph)
    create_simple_mermaid_visualization(graph)
    create_simple_ascii_visualization(graph)
    
    print(f"\n" + "="*60)
    print("✅ Analysis complete!")
    print(f"📁 Outputs saved to: {output_dir.absolute()}")
    print("="*60)


if __name__ == "__main__":
    main()
