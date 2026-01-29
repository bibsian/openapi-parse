import yaml
from pathlib import Path
from typing import List, Dict, Any
from ..models.data_classes import (
    ServiceInfo, ServiceMethod, ExternalDependency
)

class OpenAPIParser:
        
    @staticmethod
    def parse_yaml_file(file_path: str) -> ServiceInfo:
        """Parse individual YAML file extracting all x-* extensions"""
        with open(file_path, 'r') as f:
            data = yaml.safe_load(f)
        
        # Extract service name
        info_data = data.get('info', {})
        service_name = (
            info_data.get('title', Path(file_path).stem)
            .replace(' ', '_').replace(')', '').replace('(', '')
        )
        # Extract x-external-dependencies from info level
        x_extensions = {k: v for k, v in info_data.items() if k.startswith('x-')}
        
        # Parse external dependencies
        external_deps = OpenAPIParser._parse_external_dependencies(info_data)
        
        # Parse methods
        methods = OpenAPIParser._parse_methods(data.get('paths', {}))

        return ServiceInfo(
            name=service_name,
            methods=methods,
            external_dependencies=external_deps,
            x_extensions=x_extensions,
            source_file=file_path,
            producer='producer' in x_extensions.get('x-eventing',[]),
            consumer='consumer' in x_extensions.get('x-eventing',[])
        )
    
    @staticmethod
    def _parse_external_dependencies(info_data: Dict[str, Any]) -> List[ExternalDependency]:
        """Parse x-external-dependencies from info section"""
        external_deps = []
        if 'x-external-dependencies' in info_data:
            for dep in info_data['x-external-dependencies']:
                external_deps.append(ExternalDependency(
                    resource=dep.get('resource', ''),
                    command=dep.get('command', '')
                ))
        return external_deps
    
    @staticmethod
    def _parse_methods(paths_data: Dict[str, Any]) -> List[ServiceMethod]:
        """Parse all HTTP methods from paths section"""
        methods = []
        for path, path_info in paths_data.items():
            for method, method_info in path_info.items():
                if method.upper() in ['GET', 'POST', 'PUT', 'DELETE', 'PATCH']:
                    method_x_ext = {k: v for k, v in method_info.items() if k.startswith('x-')}
                    
                    methods.append(ServiceMethod(
                        operation_id=method_info.get('operationId', f"{method}_{path}"),
                        http_method=method.upper(),
                        path=path,
                        tags=method_info.get('tags', []),
                        summary=method_info.get('summary', ''),
                        x_extensions=method_x_ext
                    ))
        return methods
