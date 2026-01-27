from typing import Dict, List, Set
from openapi_parse.models.data_classes import ServiceInfo


class ServiceRegistry:
    def __init__(self):
        # Core storage
        self.services: Dict[str, ServiceInfo] = {}
        
        # Performance indexes for O(1) lookups
        self.operation_index: Dict[str, List[str]] = {}  # operation_id -> [service_names]
        self.command_providers: Dict[str, List[str]] = {}  # command -> [service_names]
        
    def register_service(self, service_info: ServiceInfo) -> None:
        """Add or update a service and rebuild indexes"""
        self.services[service_info.name] = service_info
        self._rebuild_indexes()
    
    def remove_service(self, service_name: str) -> None:
        """Remove service and clean up indexes"""
        if service_name in self.services:
            del self.services[service_name]
            self._rebuild_indexes()
    
    def get_services_with_operation(self, operation_id: str) -> List[str]:
        """Find all services providing this operation"""
        return self.operation_index.get(operation_id, [])
    
    def get_command_providers(self, command: str) -> List[str]:
        """Find all services that can fulfill this command"""
        # First check if there are any methods with this operation ID
        return self.operation_index.get(command, [])
    
    def _rebuild_indexes(self) -> None:
        """Rebuild performance indexes - O(n) rebuild but O(1) lookup"""
        self.operation_index.clear()
        self.command_providers.clear()
        
        for service_name, service_info in self.services.items():
            # Index operations
            for method in service_info.methods:
                if method.operation_id not in self.operation_index:
                    self.operation_index[method.operation_id] = []
                self.operation_index[method.operation_id].append(service_name)
            
            # Index command dependencies  
            for dep in service_info.external_dependencies:
                if dep.command not in self.command_providers:
                    self.command_providers[dep.command] = []
                self.command_providers[dep.command].append(service_name)
