"""Tests for AWS clients module."""

import pytest
from unittest.mock import Mock, patch
from services.shared.aws_clients import AWSClients, get_clients


@patch('boto3.client')
@patch('boto3.resource')
def test_aws_clients_singleton(mock_resource, mock_client):
    """Test that AWSClients follows singleton pattern."""
    client1 = AWSClients()
    client2 = AWSClients()
    
    assert client1 is client2


@patch('boto3.client')
def test_dynamodb_client(mock_client):
    """Test DynamoDB client creation."""
    mock_dynamodb = Mock()
    mock_client.return_value = mock_dynamodb
    
    clients = AWSClients()
    result = clients.dynamodb
    
    assert result == mock_dynamodb
    mock_client.assert_called_once()


@patch('boto3.resource')
def test_dynamodb_resource(mock_resource):
    """Test DynamoDB resource creation."""
    mock_dynamodb_resource = Mock()
    mock_resource.return_value = mock_dynamodb_resource
    
    clients = AWSClients()
    result = clients.dynamodb_resource
    
    assert result == mock_dynamodb_resource
    mock_resource.assert_called_once()


@patch('boto3.client')
def test_secrets_manager_client(mock_client):
    """Test Secrets Manager client creation."""
    mock_secrets = Mock()
    mock_client.return_value = mock_secrets
    
    clients = AWSClients()
    result = clients.secrets_manager
    
    assert result == mock_secrets


@patch('boto3.client')
def test_get_secret(mock_client):
    """Test get_secret method."""
    mock_secrets = Mock()
    mock_secrets.get_secret_value.return_value = {
        'SecretString': '{"key": "value"}'
    }
    mock_client.return_value = mock_secrets
    
    clients = AWSClients()
    result = clients.get_secret("test-secret")
    
    assert result == {"key": "value"}
    mock_secrets.get_secret_value.assert_called_once_with(SecretId="test-secret")


@patch('boto3.client')
def test_get_parameter(mock_client):
    """Test get_parameter method."""
    mock_ssm = Mock()
    mock_ssm.get_parameter.return_value = {
        'Parameter': {'Value': 'test-value'}
    }
    mock_client.return_value = mock_ssm
    
    clients = AWSClients()
    result = clients.get_parameter("/test/param")
    
    assert result == "test-value"
    mock_ssm.get_parameter.assert_called_once()


@patch('boto3.client')
def test_get_parameters_by_path(mock_client):
    """Test get_parameters_by_path method."""
    mock_ssm = Mock()
    mock_paginator = Mock()
    mock_paginator.paginate.return_value = [
        {
            'Parameters': [
                {'Name': '/test/param1', 'Value': 'value1'},
                {'Name': '/test/param2', 'Value': 'value2'},
            ]
        }
    ]
    mock_ssm.get_paginator.return_value = mock_paginator
    mock_client.return_value = mock_ssm
    
    clients = AWSClients()
    result = clients.get_parameters_by_path("/test")
    
    assert result == {'param1': 'value1', 'param2': 'value2'}

