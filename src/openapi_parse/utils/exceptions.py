"""Custom exceptions for service interaction mapper"""
from typing import List


class ServiceMapperError(Exception):
    """Base exception for all service mapper errors"""
    pass


class ParsingError(ServiceMapperError):
    """Raised when YAML parsing fails"""
    def __init__(self, message: str, file_path: str = None, line_number: int = None):
        super().__init__(message)
        self.file_path = file_path
        self.line_number = line_number
    
    def __str__(self):
        error_msg = super().__str__()
        if self.file_path:
            error_msg += f" (file: {self.file_path}"
            if self.line_number:
                error_msg += f", line: {self.line_number}"
            error_msg += ")"
        return error_msg


class RegistryError(ServiceMapperError):
    """Raised when service registry operations fail"""
    pass


class GraphError(ServiceMapperError):
    """Raised when graph operations fail"""
    pass


class ValidationError(ServiceMapperError):
    """Raised when data validation fails"""
    def __init__(self, message: str, field: str = None, value: any = None):
        super().__init__(message)
        self.field = field
        self.value = value
    
    def __str__(self):
        error_msg = super().__str__()
        if self.field:
            error_msg += f" (field: {self.field}"
            if self.value is not None:
                error_msg += f", value: {self.value}"
            error_msg += ")"
        return error_msg


class DuplicateServiceError(RegistryError):
    """Raised when trying to register duplicate service"""
    def __init__(self, service_name: str):
        super().__init__(f"Service '{service_name}' already exists in registry")
        self.service_name = service_name


class ServiceNotFoundError(RegistryError):
    """Raised when service not found in registry"""
    def __init__(self, service_name: str):
        super().__init__(f"Service '{service_name}' not found in registry")
        self.service_name = service_name


class CircularDependencyError(GraphError):
    """Raised when circular dependencies are detected"""
    def __init__(self, service_chain: list[str]):
        chain_str = " → ".join(service_chain + [service_chain[0]])
        super().__init__(f"Circular dependency detected: {chain_str}")
        self.service_chain = service_chain


class InvalidOperationIdError(ValidationError):
    """Raised when operation ID is invalid"""
    def __init__(self, operation_id: str):
        super().__init__(f"Invalid operation ID: '{operation_id}'", 
                       field="operation_id", value=operation_id)
        self.operation_id = operation_id
