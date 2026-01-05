# MCP Server WSL Troubleshooting Guide

## Problem Description
When running the Django application on Ubuntu WSL, the `/mcp` endpoint times out and causes WSL to restart. This is a common issue with WSL resource management and MCP server configuration.

## Root Causes Identified

1. **WSL Resource Constraints**: WSL can become unstable under high resource usage
2. **MCP Server Timeout**: Default timeouts are too short for WSL environment
3. **Database Connection Issues**: PostgreSQL connections may timeout in WSL
4. **Memory Pressure**: WSL has limited memory allocation causing crashes

## Solutions Implemented

### 1. Enhanced MCP Configuration
- Added WSL-specific timeout settings (10 minutes vs 5 minutes)
- Reduced connection limits for WSL stability
- Added keep-alive settings optimized for WSL

### 2. Error Handling and Logging
- Added comprehensive error handling to MCP tools
- Implemented database connection checks
- Added query time monitoring
- Enhanced logging for debugging

### 3. WSL Health Monitoring
- Created system health monitoring script
- CPU, memory, and disk usage tracking
- Automatic optimization when thresholds exceeded

### 4. Startup Scripts
- Created optimized startup scripts for WSL
- Set proper environment variables
- Configured resource limits

## How to Use

### Option 1: Use the Windows Batch File
```bash
# Run from Windows Command Prompt or PowerShell
start_mcp_wsl.bat
```

### Option 2: Use the Bash Script (from WSL)
```bash
# Make executable and run
chmod +x start_mcp_wsl.sh
./start_mcp_wsl.sh
```

### Option 3: Manual Startup with Optimizations
```bash
# Set environment variables
export WSL_OPTIMIZE=1
export MCP_WSL_MODE=1
export PYTHONUNBUFFERED=1
export PYTHONDONTWRITEBYTECODE=1

# Increase file descriptor limits
ulimit -n 65536

# Start the server
python manage.py runserver 0.0.0.0:8000 --noreload
```

## Monitoring and Debugging

### Check MCP Server Logs
```bash
tail -f mcp_server.log
```

### Check Django Logs
```bash
tail -f django.log
```

### Test MCP Health
Access the health check endpoint:
```bash
curl http://localhost:8000/mcp/health_check
```

### Monitor System Resources
```bash
# Check CPU and memory usage
htop

# Check disk usage
df -h

# Check network connections
netstat -tulpn
```

## WSL-Specific Optimizations

### 1. Update WSL
```bash
# From Windows PowerShell (as Administrator)
wsl --update
```

### 2. Configure WSL Memory Limits
Create or edit `%USERPROFILE%\.wslconfig`:
```ini
[wsl2]
memory=4GB
processors=2
swap=2GB
```

### 3. Restart WSL
```bash
# From Windows PowerShell
wsl --shutdown
# Then restart your WSL session
```

## Troubleshooting Steps

### If MCP Still Times Out:

1. **Check Database Connection**:
   ```bash
   python manage.py dbshell
   ```

2. **Check Redis Connection**:
   ```bash
   redis-cli ping
   ```

3. **Monitor Resource Usage**:
   ```bash
   python core/wsl_health_check.py
   ```

4. **Check MCP Server Status**:
   ```bash
   curl -v http://localhost:8000/mcp/
   ```

### If WSL Still Restarts:

1. **Reduce Memory Usage**:
   - Close unnecessary applications
   - Reduce Django workers
   - Use `--noreload` flag

2. **Check WSL Logs**:
   ```bash
   # Check WSL system logs
   dmesg | tail -20
   ```

3. **Restart WSL Service**:
   ```bash
   # From Windows PowerShell (as Administrator)
   wsl --shutdown
   # Wait 10 seconds, then restart
   ```

## Configuration Files Created

- `core/mcp_config.py` - MCP server configuration
- `core/wsl_health_check.py` - Health monitoring
- `start_mcp_wsl.sh` - Bash startup script
- `start_mcp_wsl.bat` - Windows batch file
- Enhanced `core/settings.py` with MCP and WSL settings
- Enhanced `core/mcp.py` with error handling

## Expected Results

After implementing these solutions:
- MCP endpoint should respond within 10 minutes
- WSL should remain stable during MCP operations
- System resources should be monitored and optimized
- Detailed logging should help identify any remaining issues

## Additional Notes

- The MCP server now includes a `health_check` tool for monitoring
- All database operations include connection checks
- Query times are logged for performance monitoring
- WSL-specific optimizations are automatically applied
- Memory and CPU usage are monitored to prevent crashes

If issues persist, check the log files for specific error messages and consider adjusting the timeout values in `core/mcp_config.py`.
