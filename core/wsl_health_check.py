"""
WSL Health Check Script for MCP Server
Monitors system resources and prevents WSL restarts
"""
import os
import psutil
import time
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

class WSLHealthMonitor:
    """Monitor WSL system health to prevent restarts"""
    
    def __init__(self):
        self.cpu_threshold = 80.0  # CPU usage threshold
        self.memory_threshold = 85.0  # Memory usage threshold
        self.disk_threshold = 90.0  # Disk usage threshold
        self.check_interval = 30  # Check every 30 seconds
        
    def check_system_health(self):
        """Check system health metrics"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            
            # Check if thresholds are exceeded
            health_status = {
                'cpu_usage': cpu_percent,
                'memory_usage': memory_percent,
                'disk_usage': disk_percent,
                'healthy': True,
                'warnings': []
            }
            
            if cpu_percent > self.cpu_threshold:
                health_status['healthy'] = False
                health_status['warnings'].append(f'High CPU usage: {cpu_percent}%')
                
            if memory_percent > self.memory_threshold:
                health_status['healthy'] = False
                health_status['warnings'].append(f'High memory usage: {memory_percent}%')
                
            if disk_percent > self.disk_threshold:
                health_status['healthy'] = False
                health_status['warnings'].append(f'High disk usage: {disk_percent}%')
            
            return health_status
            
        except Exception as e:
            logger.error(f"Error checking system health: {e}")
            return {
                'healthy': False,
                'error': str(e),
                'warnings': ['System health check failed']
            }
    
    def optimize_for_wsl(self):
        """Apply WSL-specific optimizations"""
        try:
            # Reduce memory pressure
            if hasattr(psutil, 'Process'):
                current_process = psutil.Process()
                current_process.nice(10)  # Lower priority
                
            # Log optimization
            logger.info("Applied WSL optimizations")
            return True
            
        except Exception as e:
            logger.error(f"Error applying WSL optimizations: {e}")
            return False
    
    def monitor_continuously(self):
        """Continuously monitor system health"""
        logger.info("Starting WSL health monitoring")
        
        while True:
            try:
                health = self.check_system_health()
                
                if not health['healthy']:
                    logger.warning(f"System health issues detected: {health['warnings']}")
                    self.optimize_for_wsl()
                else:
                    logger.debug("System health OK")
                
                time.sleep(self.check_interval)
                
            except KeyboardInterrupt:
                logger.info("Health monitoring stopped")
                break
            except Exception as e:
                logger.error(f"Error in health monitoring: {e}")
                time.sleep(self.check_interval)

def start_health_monitor():
    """Start the health monitoring process"""
    monitor = WSLHealthMonitor()
    monitor.monitor_continuously()

if __name__ == "__main__":
    start_health_monitor()
