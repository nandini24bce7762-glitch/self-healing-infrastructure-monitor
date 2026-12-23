
from prometheus_client import Counter, Gauge

# Total health checks performed
HEALTH_CHECKS = Counter(
    "service_health_checks_total",
    "Total number of service health checks"
)

# Failed health checks
FAILED_CHECKS = Counter(
    "service_failed_checks_total",
    "Total number of failed health checks"
)

# Current service health: 1 = healthy, 0 = down
SERVICE_HEALTH = Gauge(
    "service_health_status",
    "Current service health status"
)

# Recovery attempts
RECOVERY_ATTEMPTS = Counter(
    "service_recovery_attempts_total",
    "Total number of recovery attempts"
)

# Successful recoveries
RECOVERY_SUCCESS = Counter(
    "service_recovery_success_total",
    "Total number of successful recoveries"
)

# Failed recoveries
RECOVERY_FAILURE = Counter(
    "service_recovery_failure_total",
    "Total number of failed recoveries"
)
