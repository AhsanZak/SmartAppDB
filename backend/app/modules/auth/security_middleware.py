"""
Advanced Security Middleware
Protection against common attacks
"""
from fastapi import Request, HTTPException, status
from typing import Dict, List, Set
from datetime import datetime, timedelta
from collections import defaultdict
import re

from app.core.logger import logger


class SecurityMiddleware:
    """Advanced security checks and protections."""
    
    def __init__(self):
        self.failed_attempts: Dict[str, List[datetime]] = defaultdict(list)
        self.blocked_ips: Set[str] = set()
        
        # Security patterns
        self.sql_injection_patterns = [
            r"(\bOR\b|\bAND\b).*=.*",
            r"(--|#|\/\*)",
            r"(\bUNION\b.*\bSELECT\b)",
            r"(\bDROP\b|\bDELETE\b|\bTRUNCATE\b)",
        ]
        
        self.xss_patterns = [
            r"<script[^>]*>.*?</script>",
            r"javascript:",
            r"on\w+\s*=",
        ]
    
    def check_rate_limit(
        self,
        identifier: str,
        max_attempts: int = 10,
        window_minutes: int = 5,
    ) -> bool:
        """Check rate limit for identifier."""
        now = datetime.utcnow()
        cutoff = now - timedelta(minutes=window_minutes)
        
        # Clean old attempts
        self.failed_attempts[identifier] = [
            attempt for attempt in self.failed_attempts[identifier]
            if attempt > cutoff
        ]
        
        # Check limit
        if len(self.failed_attempts[identifier]) >= max_attempts:
            logger.warning(f"Rate limit exceeded for {identifier}")
            return False
        
        return True
    
    def record_failed_attempt(self, identifier: str):
        """Record a failed attempt."""
        self.failed_attempts[identifier].append(datetime.utcnow())
    
    def detect_sql_injection(self, text: str) -> bool:
        """Detect potential SQL injection attempts."""
        for pattern in self.sql_injection_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                logger.warning(f"Potential SQL injection detected: {pattern}")
                return True
        return False
    
    def detect_xss(self, text: str) -> bool:
        """Detect potential XSS attempts."""
        for pattern in self.xss_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                logger.warning(f"Potential XSS detected: {pattern}")
                return True
        return False
    
    def sanitize_input(self, text: str) -> str:
        """Sanitize user input."""
        # Remove potentially dangerous characters
        text = re.sub(r'[<>]', '', text)
        
        # Limit length
        if len(text) > 10000:
            text = text[:10000]
        
        return text.strip()
    
    def validate_request_security(self, request: Request) -> None:
        """Validate request for security issues."""
        # Check if IP is blocked
        if request.client and request.client.host in self.blocked_ips:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        # Check content length
        content_length = request.headers.get('content-length', '0')
        if int(content_length) > 100 * 1024 * 1024:  # 100MB
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Request too large"
            )
    
    def block_ip(self, ip: str, duration_minutes: int = 60):
        """Block an IP address."""
        self.blocked_ips.add(ip)
        logger.warning(f"Blocked IP: {ip} for {duration_minutes} minutes")


# Global instance  
security_middleware = SecurityMiddleware()
