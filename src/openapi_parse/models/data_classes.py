"""
Data classes representing the hierarchy of services, api methods, and dependencies.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class ServiceMethod:
    operation_id: str
    http_method: str
    path: str
    tags: List[str] = field(default_factory=list)
    summary: str = ""
    x_extensions: Dict[str, Any] = field(default_factory=dict)


@dataclass  
class ExternalDependency:
    resource: str
    command: str


@dataclass
class ServiceInfo:
    name: str
    methods: List[ServiceMethod] = field(default_factory=list)
    external_dependencies: List[ExternalDependency] = field(default_factory=list)
    x_extensions: Dict[str, Any] = field(default_factory=dict)
    source_file: Optional[str] = None  # Track file origin
    producer: bool = False
    consumer: bool = False
