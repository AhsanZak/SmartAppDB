"""
Performance Monitoring
Real-time performance tracking
"""
from typing import Dict, Any, Optional
from datetime import datetime
import time
import psutil
import threading

from app.core.logger import logger


class PerformanceMonitor:
    """
    Monitor system performance metrics.
    Tracks CPU, memory, response times, etc.
    """
    
    def __init__(self):
        self.metrics: Dict[str, list] = {
            "cpu_percent": [],
            "memory_percent": [],
            "response_times": [],
        }
        self.max_history = 1000  # Keep last 1000 measurements
    
    def record_cpu_usage(self):
        """Record current CPU usage."""
        try:
            cpu_percent = psutil.cpu_percent(interval=0.1)
            self.metrics["cpu_percent"].append({
                "value": cpu_percent,
                "timestamp": datetime.utcnow().isoformat(),
            })
            
            # Keep only recent history
            if len(self.metrics["cpu_percent"]) > self.max_history:
                self.metrics["cpu_percent"] = self.metrics["cpu_percent"][-self.max_history:]
                
        except Exception as e:
            logger.error(f"Failed to record CPU usage: {e}")
    
    def record_memory_usage(self):
        """Record current memory usage."""
        try:
            memory = psutil.virtual_memory()
            self.metrics["memory_percent"].append({
                "value": memory.percent,
                "used_mb": memory.used / (1024 * 1024),
                "available_mb": memory.available / (1024 * 1024),
                "timestamp": datetime.utcnow().isoformat(),
            })
            
            if len(self.metrics["memory_percent"]) > self.max_history:
                self.metrics["memory_percent"] = self.metrics["memory_percent"][-self.max_history:]
                
        except Exception as e:
            logger.error(f"Failed to record memory usage: {e}")
    
    def record_response_time(self, endpoint: str, duration_ms: float):
        """Record API response time."""
        self.metrics["response_times"].append({
            "endpoint": endpoint,
            "duration_ms": duration_ms,
            "timestamp": datetime.utcnow().isoformat(),
        })
        
        if len(self.metrics["response_times"]) > self.max_history:
            self.metrics["response_times"] = self.metrics["response_times"][-self.max_history:]
    
    def get_current_metrics(self) -> Dict[str, Any]:
        """Get current performance metrics."""
        try:
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            # Calculate average response time
            recent_times = self.metrics["response_times"][-100:]  # Last 100 requests
            avg_response_time = (
                sum(t["duration_ms"] for t in recent_times) / len(recent_times)
                if recent_times else 0
            )
            
            return {
                "cpu": {
                    "current_percent": cpu_percent,
                    "count": psutil.cpu_count(),
                },
                "memory": {
                    "percent": memory.percent,
                    "used_mb": round(memory.used / (1024 * 1024), 2),
                    "available_mb": round(memory.available / (1024 * 1024), 2),
                    "total_mb": round(memory.total / (1024 * 1024), 2),
                },
                "disk": {
                    "percent": disk.percent,
                    "used_gb": round(disk.used / (1024 ** 3), 2),
                    "free_gb": round(disk.free / (1024 ** 3), 2),
                    "total_gb": round(disk.total / (1024 ** 3), 2),
                },
                "response_time": {
                    "avg_ms": round(avg_response_time, 2),
                    "total_requests": len(recent_times),
                },
                "timestamp": datetime.utcnow().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Failed to get metrics: {e}")
            return {}
    
    def get_metrics_summary(self, last_n: int = 100) -> Dict[str, Any]:
        """Get metrics summary."""
        recent_cpu = self.metrics["cpu_percent"][-last_n:]
        recent_memory = self.metrics["memory_percent"][-last_n:]
        recent_times = self.metrics["response_times"][-last_n:]
        
        summary = {
            "cpu": {
                "avg": sum(m["value"] for m in recent_cpu) / len(recent_cpu) if recent_cpu else 0,
                "max": max((m["value"] for m in recent_cpu), default=0),
                "min": min((m["value"] for m in recent_cpu), default=0),
            },
            "memory": {
                "avg": sum(m["value"] for m in recent_memory) / len(recent_memory) if recent_memory else 0,
                "max": max((m["value"] for m in recent_memory), default=0),
                "min": min((m["value"] for m in recent_memory), default=0),
            },
            "response_time": {
                "avg_ms": sum(t["duration_ms"] for t in recent_times) / len(recent_times) if recent_times else 0,
                "max_ms": max((t["duration_ms"] for t in recent_times), default=0),
                "min_ms": min((t["duration_ms"] for t in recent_times), default=0),
            },
        }
        
        return summary
    
    def start_monitoring(self, interval_seconds: int = 60):
        """
        Start background monitoring.
        
        Args:
            interval_seconds: Monitoring interval
        """
        def monitor():
            while True:
                self.record_cpu_usage()
                self.record_memory_usage()
                time.sleep(interval_seconds)
        
        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()
        logger.info(f"Performance monitoring started (interval: {interval_seconds}s)")


# Global instance
performance_monitor = PerformanceMonitor()

