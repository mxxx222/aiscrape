"""
Monitoring and alerting utilities for cybersecurity research
"""
import time
import logging
from typing import Optional, Dict, Any
from functools import wraps
from urllib.parse import urlparse
from datetime import datetime

# Try to import optional dependencies
try:
    import structlog
    STRUCTLOG_AVAILABLE = True
except ImportError:
    STRUCTLOG_AVAILABLE = False

try:
    from prometheus_client import Counter, Histogram, Gauge
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False

    # No-op classes for when prometheus is not available
    class Counter:
        def __init__(self, *args, **kwargs): pass
        def labels(self, **kwargs): return self
        def inc(self, value=1): pass
        def observe(self, value): pass

    class Histogram:
        def __init__(self, *args, **kwargs): pass
        def labels(self, **kwargs): return self
        def observe(self, value): pass

    class Gauge:
        def __init__(self, *args, **kwargs): pass
        def set(self, value): pass
        def inc(self, value=1): pass
        def dec(self, value=1): pass

# Configure structured logging
if STRUCTLOG_AVAILABLE:
    logger = structlog.get_logger()
else:
    logger = logging.getLogger(__name__)

    class Gauge:
        def __init__(self, *args, **kwargs): pass
        def set(self, value): pass
        def inc(self, value=1): pass
        def dec(self, value=1): pass

# Prometheus metrics
scrape_requests = Counter(
    'scraper_requests_total',
    'Total scraping requests',
    ['tier', 'domain', 'status', 'data_type']
)

scrape_duration = Histogram(
    'scraper_duration_seconds',
    'Scraping duration in seconds',
    ['tier', 'domain', 'data_type']
)

active_scrapers = Gauge(
    'scraper_active_workers',
    'Currently active scrapers',
    ['tier']
)

# Cybersecurity-specific metrics
security_events = Counter(
    'security_events_total',
    'Security-related events discovered',
    ['event_type', 'severity', 'source']
)

vulnerabilities_found = Counter(
    'vulnerabilities_found_total',
    'Vulnerabilities discovered',
    ['severity', 'data_source']
)

threat_indicators = Counter(
    'threat_indicators_total',
    'Threat indicators collected',
    ['ioc_type', 'confidence_level']
)

data_quality_score = Histogram(
    'data_quality_score',
    'Data extraction quality scores',
    ['data_type', 'extraction_method']
)


def send_alert(message: str, level: str = "ERROR", metadata: Optional[Dict[str, Any]] = None) -> None:
    """
    Send alert via configured monitoring service

    Args:
        message: Alert message
        level: Alert level (ERROR, WARNING, INFO, SECURITY)
        metadata: Additional context data
    """
    emoji_map = {
        "ERROR": "🔴",
        "WARNING": "🟡",
        "INFO": "🟢",
        "SECURITY": "🚨"
    }

    emoji = emoji_map.get(level, "ℹ️")

    # Structured logging
    log_data = {
        "event": "alert",
        "level": level,
        "message": message,
        "timestamp": datetime.now().isoformat()
    }

    if metadata:
        log_data.update(metadata)

    # Log with appropriate level
    if level == "ERROR":
        logger.error(message, **log_data)
    elif level == "WARNING":
        logger.warning(message, **log_data)
    elif level == "SECURITY":
        logger.info(message, **log_data)  # Security events as info but with special handling
        security_events.labels(
            event_type=metadata.get('event_type', 'unknown') if metadata else 'unknown',
            severity=metadata.get('severity', 'unknown') if metadata else 'unknown',
            source=metadata.get('source', 'unknown') if metadata else 'unknown'
        ).inc()
    else:
        logger.info(message, **log_data)

    # Console output for immediate visibility
    print(f"{emoji} ALERT [{level}]: {message}")


def log_scrape(
    tier: str,
    url: str,
    success: bool,
    duration: float,
    data_type: str = "unknown",
    metadata: Optional[Dict[str, Any]] = None
):
    """
    Structured logging for scraping operations

    Args:
        tier: Scraping tier (tier1, tier2, tier3)
        url: Scraped URL
        success: Whether scraping succeeded
        duration: Scraping duration in seconds
        data_type: Type of data extracted
        metadata: Additional metadata
    """
    domain = urlparse(url).netloc
    status = "success" if success else "failure"

    # Prometheus metrics
    scrape_requests.labels(
        tier=tier,
        domain=domain,
        status=status,
        data_type=data_type
    ).inc()

    scrape_duration.labels(
        tier=tier,
        domain=domain,
        data_type=data_type
    ).observe(duration)

    # Structured log
    log_data = {
        "event": "scrape_completed",
        "tier": tier,
        "domain": domain,
        "url": url,
        "success": success,
        "duration": duration,
        "data_type": data_type,
        "timestamp": datetime.now().isoformat()
    }

    if metadata:
        log_data.update(metadata)

    logger.info("Scraping completed", **log_data)


def log_security_finding(
    finding_type: str,
    severity: str,
    source: str,
    details: Optional[Dict[str, Any]] = None
):
    """
    Log security-related findings

    Args:
        finding_type: Type of finding (vulnerability, threat_intel, etc.)
        severity: Severity level
        source: Source of the finding
        details: Additional details
    """
    log_data = {
        "event": "security_finding",
        "finding_type": finding_type,
        "severity": severity,
        "source": source,
        "timestamp": datetime.now().isoformat()
    }

    if details:
        log_data.update(details)

    # Update metrics
    if finding_type == "vulnerability":
        vulnerabilities_found.labels(severity=severity, data_source=source).inc()
    elif finding_type == "threat_intel":
        threat_indicators.labels(
            ioc_type=details.get('ioc_type', 'unknown') if details else 'unknown',
            confidence_level=str(details.get('confidence', 0.5) if details else 0.5)
        ).inc()

    logger.info("Security finding discovered", **log_data)

    # Send security alert for high-severity findings
    if severity in ["critical", "high"]:
        send_alert(
            f"High-severity {finding_type} found from {source}",
            level="SECURITY",
            metadata={
                "event_type": finding_type,
                "severity": severity,
                "source": source,
                **(details or {})
            }
        )


def start_transaction(op: str, name: str):
    """
    Decorator for monitoring transactions with cybersecurity context

    Args:
        op: Operation type (e.g., "scrape", "extract", "analyze")
        name: Transaction name
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()

            # Extract URL/domain from args if available
            domain = "unknown"
            if args and len(args) > 1 and isinstance(args[1], str):
                try:
                    domain = urlparse(args[1]).netloc
                except:
                    pass

            logger.info(
                "Transaction started",
                operation=op,
                name=name,
                domain=domain
            )

            # Update active workers metric
            active_scrapers.labels(tier=op).inc()

            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time

                logger.info(
                    "Transaction completed",
                    operation=op,
                    name=name,
                    domain=domain,
                    duration=duration
                )

                active_scrapers.labels(tier=op).dec()
                return result

            except Exception as e:
                duration = time.time() - start_time
                error_msg = str(e)

                logger.error(
                    "Transaction failed",
                    operation=op,
                    name=name,
                    domain=domain,
                    duration=duration,
                    error=error_msg,
                    exc_info=True
                )

                active_scrapers.labels(tier=op).dec()

                # Send alert for scraping failures
                if op in ["scrape", "extract"]:
                    send_alert(
                        f"Transaction {op} - {name} failed: {error_msg}",
                        "ERROR",
                        {"domain": domain, "duration": duration}
                    )

                raise

        return wrapper
    return decorator


class SecurityAuditor:
    """Security auditing and compliance monitoring"""

    def __init__(self):
        self.audit_log = []

    def log_access(self, url: str, user_agent: str, ip: Optional[str] = None):
        """Log scraping access for compliance"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "url": url,
            "user_agent": user_agent,
            "ip": ip or "unknown",
            "action": "scrape_access"
        }

        self.audit_log.append(entry)
        logger.info("Access logged", **entry)

    def check_rate_limit(self, domain: str, requests_per_hour: int = 100) -> bool:
        """
        Check if rate limit would be exceeded

        Args:
            domain: Target domain
            requests_per_hour: Allowed requests per hour

        Returns:
            True if within limits, False if would exceed
        """
        # Simple in-memory rate limiting
        # In production, use Redis or similar
        current_hour = datetime.now().hour
        hourly_requests = sum(
            1 for entry in self.audit_log[-1000:]  # Check last 1000 entries
            if (entry.get('domain') == domain and
                entry.get('timestamp', '').startswith(datetime.now().date().isoformat()) and
                entry.get('hour') == current_hour)
        )

        return hourly_requests < requests_per_hour

    def get_audit_summary(self) -> Dict[str, Any]:
        """Get audit summary for compliance reporting"""
        total_requests = len(self.audit_log)
        domains = set(entry.get('domain', 'unknown') for entry in self.audit_log)
        recent_requests = len([
            entry for entry in self.audit_log
            if (datetime.now() - datetime.fromisoformat(entry['timestamp'])).seconds < 3600
        ])

        return {
            "total_requests": total_requests,
            "unique_domains": len(domains),
            "recent_requests": recent_requests,
            "audit_period_days": 30  # Configurable
        }


# Global security auditor instance
security_auditor = SecurityAuditor()