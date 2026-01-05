#!/bin/bash

# WSL Startup Script for MCP Server
# This script optimizes WSL for running the MCP server

echo "Starting MCP Server on WSL Ubuntu..."

# Set environment variables for WSL optimization
export WSL_OPTIMIZE=1
export MCP_WSL_MODE=1

# Increase file descriptor limits
ulimit -n 65536

# Set memory limits to prevent WSL crashes
export MALLOC_ARENA_MAX=2

# Optimize Python for WSL
export PYTHONUNBUFFERED=1
export PYTHONDONTWRITEBYTECODE=1

# Set Django settings for WSL
export DJANGO_SETTINGS_MODULE=core.settings

# Check if we're in WSL
if grep -q Microsoft /proc/version; then
    echo "WSL environment detected, applying optimizations..."
    
    # Reduce memory pressure
    echo 1 > /proc/sys/vm/drop_caches
    
    # Set process limits
    echo "* soft nofile 65536" >> /etc/security/limits.conf
    echo "* hard nofile 65536" >> /etc/security/limits.conf
fi

# Start the Django development server with MCP
echo "Starting Django server with MCP support..."
python manage.py runserver 0.0.0.0:8000 --noreload

# Alternative: Start with gunicorn for better stability
# echo "Starting with Gunicorn for better stability..."
# gunicorn core.wsgi:application --bind 0.0.0.0:8000 --workers 2 --timeout 300 --keep-alive 30
