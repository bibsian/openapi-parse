import pytest
import tempfile
import yaml
from pathlib import Path
from openapi_parse.parser.openapi import OpenAPIParser
from openapi_parse.models.data_classes import (
    ServiceInfo, ServiceMethod, ExternalDependency
)
from openapi_parse.utils.exceptions import ParsingError


class TestOpenAPIParser:
    def test_parse_simple_service(self):
        """Test parsing of simple service file"""
        fixture_path = Path(__file__).parent / "fixtures" / "simple_service.yaml"
        service = OpenAPIParser.parse_yaml_file(str(fixture_path))
        
        assert isinstance(service, ServiceInfo)
        assert service.name == "SimpleService"
        assert service.producer is True
        
        # Check external dependencies
        assert len(service.external_dependencies) == 2
        assert service.external_dependencies[0].resource == "guests"
        assert service.external_dependencies[0].command == "SearchGuest"
        
        # Check methods
        assert len(service.methods) == 4
        method_names = [m.operation_id for m in service.methods]
        assert "getReservations" in method_names
        assert "createReservation" in method_names
        assert "updateReservation" in method_names
        assert "deleteReservation" in method_names
        
        # Check specific method
        get_method = next(m for m in service.methods if m.operation_id == "getReservations")
        assert get_method.http_method == "GET"
        assert get_method.path == "/api/reservations"
        assert get_method.tags == ["reservations"]
        assert get_method.x_extensions == {"x-portal-capability": "Stay", "x-portal-domain": "Property"}
    
    def test_parse_complex_service(self):
        """Test parsing of complex service with multiple x-extensions"""
        fixture_path = Path(__file__).parent / "fixtures" / "complex_service.yaml"
        service = OpenAPIParser.parse_yaml_file(str(fixture_path))
        
        assert service.name == "GuestService"
        
        # Check x-extensions extraction
        assert "x-eventing" in service.x_extensions
        assert "x-api-settings" in service.x_extensions
        # Info flags could be single value or list
        assert (
            service.x_extensions["x-eventing"] == "producer"
            or service.x_extensions["x-eventing"] == ["producer"]
        )
        assert service.x_extensions["x-api-settings"]["auth-required"] is True
        
        # Check API methods with complex x-extensions
        search_method = next(m for m in service.methods if m.operation_id == "SearchGuest")
        assert "pagination" in search_method.x_extensions["x-api-include"]
        assert "filters" in search_method.x_extensions["x-api-include"]
    
    def test_parse_service_with_dependencies(self):
        """Test parsing service that depends on others"""
        fixture_path = Path(__file__).parent / "fixtures" / "service_with_deps.yaml"
        service = OpenAPIParser.parse_yaml_file(str(fixture_path))
        
        assert service.name == "PaymentService"
        assert len(service.external_dependencies) == 2
        
        # Check dependency on SearchGuest
        guest_dep = next(d for d in service.external_dependencies if d.command == "SearchGuest")
        assert guest_dep.resource == "guests"
    


##class TestExternalDependenciesParsing:
##    def test_parse_empty_dependencies(self):
##        info_data = {"info": {}}
##        deps = OpenAPIParser._parse_external_dependencies(info_data)
##        assert deps == []
##    
##    def test_parse_single_dependency(self):
##        info_data = {
##            "x-external-dependencies": [{
##                "resource": "guests",
##                "command": "SearchGuest"
##            }]
##        }
##        
##        deps = OpenAPIParser._parse_external_dependencies(info_data)
##        
##        assert len(deps) == 1
##        assert deps[0].resource == "guests"
##        assert deps[0].command == "SearchGuest"
##        assert deps[0].version is None
##
##
##class TestMethodsParsing:
##    def test_parse_empty_methods(self):
##        paths_data = {}
##        methods = OpenAPIParser._parse_methods(paths_data)
##        assert methods == []
##    
##    def test_parse_single_method(self):
##        paths_data = {
##            "/api/test": {
##                "get": {
##                    "operationId": "testMethod",
##                    "summary": "Test method",
##                    "tags": ["test"]
##                }
##            }
##        }
##        methods = OpenAPIParser._parse_methods(paths_data)
##        
##        assert len(methods) == 1
##        method = methods[0]
##        assert method.operation_id == "testMethod"
##        assert method.http_method == "GET"
##        assert method.path == "/api/test"
##        assert method.summary == "Test method"
##        assert method.tags == ["test"]
##    
##    def test_parse_multiple_http_methods(self):
##        paths_data = {
##            "/api/test": {
##                "get": {
##                    "operationId": "getMethod"
##                },
##                "post": {
##                    "operationId": "postMethod"
##                },
##                "put": {
##                    "operationId": "putMethod"
##                },
##                "delete": {
##                    "operationId": "deleteMethod"
##                }
##            }
##        }
##        methods = OpenAPIParser._parse_methods(paths_data)
##        
##        assert len(methods) == 4
##        operation_ids = [m.operation_id for m in methods]
##        assert "getMethod" in operation_ids
##        assert "postMethod" in operation_ids
##        assert "putMethod" in operation_ids
##        assert "deleteMethod" in operation_ids
##        
##        # Check HTTP methods
##        get_method = next(m for m in methods if m.operation_id == "getMethod")
##        assert get_method.http_method == "GET"
##        
##        post_method = next(m for m in methods if m.operation_id == "postMethod")
##        assert post_method.http_method == "POST"
##
