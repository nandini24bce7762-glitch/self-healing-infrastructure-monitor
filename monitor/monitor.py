
import requests
import time
import os
import subprocess
from datetime import datetime
from prometheus_client import start_http_server

from metrics import (
    HEALTH_CHECKS,
    FAILED_CHECKS,
    SERVICE_HEALTH,
    RECOVERY_ATTEMPTS,
    RECOVERY_SUCCESS,
    RECOVERY_FAILURE
)

HEALTH_URL = "http://127.0.0.1:5000/health"
CHECK_INTERVAL = 10

CONTAINER_NAME = "self-healing-container"
MAX_RECOVERY_ATTEMPTS = 3
FAILURE_THRESHOLD = 2

LOG_FILE = "logs/monitor.log"


def write_log(message):
    os.makedirs("logs", exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(LOG_FILE, "a") as file:
        file.write(f"[{timestamp}] {message}\n")

    print(message)


def check_service():
    HEALTH_CHECKS.inc()

    try:
        response = requests.get(HEALTH_URL, timeout=5)

        if response.status_code == 200:
            SERVICE_HEALTH.set(1)
            return True

        FAILED_CHECKS.inc()
        SERVICE_HEALTH.set(0)
        return False

    except requests.exceptions.RequestException:
        FAILED_CHECKS.inc()
        SERVICE_HEALTH.set(0)
        return False


def recover_service():
    write_log("RECOVERY STARTED - Restarting Docker container")

    try:
        result = subprocess.run(
            ["docker", "restart", CONTAINER_NAME],
            capture_output=True,
            text=True,
            timeout=30
        )

        if result.returncode != 0:
            RECOVERY_FAILURE.inc()
            write_log(f"RECOVERY FAILED - {result.stderr.strip()}")
            return False

        write_log("Docker container restart command completed")

    except (subprocess.TimeoutExpired, FileNotFoundError) as error:
        RECOVERY_FAILURE.inc()
        write_log(f"RECOVERY FAILED - {error}")
        return False

    for attempt in range(10):
        time.sleep(2)

        if check_service():
            SERVICE_HEALTH.set(1)
            RECOVERY_SUCCESS.inc()
            write_log("RECOVERY SUCCESSFUL - Service is healthy again")
            return True

    RECOVERY_FAILURE.inc()
    write_log("RECOVERY FAILED - Service did not become healthy")
    return False


def start_monitoring():
    write_log("Monitoring started")

    # Start Prometheus metrics server
    start_http_server(8000)
    write_log("Prometheus metrics available on port 8000")

    consecutive_failures = 0
    recovery_attempts = 0

    try:
        while True:

            if check_service():
                write_log("SERVICE HEALTHY")
                consecutive_failures = 0

            else:
                consecutive_failures += 1

                write_log(
                    f"SERVICE DOWN - Consecutive failures: "
                    f"{consecutive_failures}"
                )

                if consecutive_failures >= FAILURE_THRESHOLD:

                    if recovery_attempts >= MAX_RECOVERY_ATTEMPTS:
                        write_log(
                            "MAXIMUM RECOVERY ATTEMPTS REACHED - "
                            "Monitoring stopped"
                        )
                        break

                    recovery_attempts += 1
                    RECOVERY_ATTEMPTS.inc()

                    write_log(
                        f"Recovery attempt {recovery_attempts} "
                        f"of {MAX_RECOVERY_ATTEMPTS}"
                    )

                    if recover_service():
                        consecutive_failures = 0
                        recovery_attempts = 0

            time.sleep(CHECK_INTERVAL)

    except KeyboardInterrupt:
        write_log("Monitoring stopped by user")


if __name__ == "__main__":
    start_monitoring()
