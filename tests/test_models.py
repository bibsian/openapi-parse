import pytest
from dataclasses import asdict
from openapi_parse.models.data_classes import (
    ServiceInfo, ServiceMethod, ExternalDependency
)


class TestServiceMethod:
    def test_service_method_creation(self):
        method = ServiceMethod(
            operation_id="testMethod",
            http_method="GET",
            path="/api/test",
            tags=["test", "api"],
            summary="Test method",
            x_extensions={"x-custom": "value"}
        )
        
        assert method.operation_id == "testMethod"
        assert method.http_method == "GET"
        assert method.path == "/api/test"
        assert method.tags == ["test", "api"]
        assert method.summary == "Test method"
        assert method.x_extensions == {"x-custom": "value"}
    
    def test_service_method_defaults(self):
        method = ServiceMethod(
            operation_id="testMethod",
            http_method="POST",
            path="/api/create"
        )
        
        assert method.tags == []
        assert method.summary == ""
        assert method.x_extensions == {}


class TestExternalDependency:
    def test_external_dependency_full(self):
        dep = ExternalDependency(
            resource="guests",
            command="SearchGuest"
        )
        
        assert dep.resource == "guests"
        assert dep.command == "SearchGuest"
    
    def test_external_dependency_minimal(self):
        dep = ExternalDependency(
            resource="payments",
            command="ProcessPayment"
        )
        
        assert dep.resource == "payments"
        assert dep.command == "ProcessPayment"


class TestServiceInfo:
    def test_service_info_creation(self):
        method = ServiceMethod("test", "GET", "/api/test")
        dep = ExternalDependency("guests", "SearchGuest")
        
        service = ServiceInfo(
            name="TestService",
            methods=[method],
            external_dependencies=[dep],
            x_extensions={"x-custom": "value"},
            source_file="test.yaml"
        )
        
        assert service.name == "TestService"
        assert len(service.methods) == 1
        assert len(service.external_dependencies) == 1
        assert service.x_extensions == {"x-custom": "value"}
        assert service.source_file == "test.yaml"
    
    def test_service_info_defaults(self):
        service = ServiceInfo(name="MinimalService")
        
        assert service.name == "MinimalService"
        assert service.methods == []
        assert service.external_dependencies == []
        assert service.x_extensions == {}
        assert service.source_file is None


class TestDataClassEquality:
    def test_service_method_equality(self):
        method1 = ServiceMethod("test", "GET", "/api/test")
        method2 = ServiceMethod("test", "GET", "/api/test")
        method3 = ServiceMethod("test", "POST", "/api/test")
        
        assert method1 == method2
        assert method1 != method3
    
    def test_service_info_equality(self):
        service1 = ServiceInfo(name="TestService")
        service2 = ServiceInfo(name="TestService")
        service3 = ServiceInfo(name="TestService")
        
        assert service1 == service2
        assert service1 == service3

