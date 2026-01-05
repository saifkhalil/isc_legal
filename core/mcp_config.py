"""
MCP Server Configuration for WSL Ubuntu
Handles timeout and connection issues specific to WSL environment
"""
import os
import sys
from django.conf import settings

# Detect if running in WSL
def is_wsl():
    """Check if running in WSL environment"""
    return (
        os.environ.get('WSL_DISTRO_NAME') is not None or
        'microsoft' in os.uname().release.lower() if hasattr(os, 'uname') else False
    )

# Base MCP configuration
MCP_CONFIG = {
    'host': '0.0.0.0',
    'port': 8000,
    'debug': True,
    'timeout': 300,  # 5 minutes
    'max_connections': 100,
    'keep_alive': True,
    'keep_alive_timeout': 30,
    'request_timeout': 60,
    'response_timeout': 120,
}

# WSL-specific overrides
if is_wsl():
    MCP_CONFIG.update({
        'timeout': 600,  # 10 minutes for WSL
        'max_connections': 50,  # Reduce connections for WSL stability
        'keep_alive_timeout': 60,
        'request_timeout': 120,  # 2 minutes
        'response_timeout': 300,  # 5 minutes
        'wsl_mode': True,
        'memory_limit': '512MB',  # Limit memory usage
        'cpu_limit': 2,  # Limit CPU cores
    })

# Database connection settings for MCP
MCP_DATABASE_CONFIG = {
    'connection_timeout': 30,
    'query_timeout': 60,
    'max_retries': 3,
    'retry_delay': 1,
}

# Redis connection settings for MCP
MCP_REDIS_CONFIG = {
    'connection_timeout': 10,
    'socket_timeout': 30,
    'max_connections': 20,
    'retry_on_timeout': True,
}

# Logging configuration for MCP
MCP_LOGGING = {
    'level': 'INFO',
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'file': 'mcp_server.log',
    'max_size': '10MB',
    'backup_count': 5,
}

def get_mcp_config():
    """Get MCP configuration with environment-specific overrides"""
    config = MCP_CONFIG.copy()
    
    # Override with Django settings if available
    if hasattr(settings, 'MCP_SERVER_CONFIG'):
        config.update(settings.MCP_SERVER_CONFIG)
    
    return config

def get_database_config():
    """Get database configuration for MCP"""
    return MCP_DATABASE_CONFIG.copy()

def get_redis_config():
    """Get Redis configuration for MCP"""
    return MCP_REDIS_CONFIG.copy()

def get_logging_config():
    """Get logging configuration for MCP"""
    return MCP_LOGGING.copy()
