"""
Gunicorn configuration for production deployment.

This configuration file sets up Gunicorn with 4 worker processes for
production deployment of the User Registration and Login API.

Usage:
    gunicorn -c gunicorn.conf.py src.app:create_app()

Architecture Reference: Section 8.2 (Production/Demo Environment)

Requirements:
    - Gunicorn installed (pip install gunicorn)
    - All environment variables set (.env file loaded by application)
    - SQLite database path writable

Performance Notes:
    - 4 workers chosen for SQLite concurrency constraints (demo-scale)
    - System designed for up to 50 concurrent requests
    - For production scale, migrate to PostgreSQL and increase workers
"""

import multiprocessing
import os

# Gunicorn Configuration

# Binding
bind = "0.0.0.0:8000"  # Listen on all interfaces, port 8000

# Worker Processes
# Architecture Section 8.2: Limited to 4 workers for SQLite concurrency
# For production PostgreSQL deployment, use: workers = multiprocessing.cpu_count() * 2 + 1
workers = 4

# Worker Class
worker_class = "sync"  # Synchronous workers (WSGI standard)

# Worker Connections
worker_connections = 1000  # Max simultaneous clients per worker

# Worker Timeout
timeout = 30  # Kill workers silent for 30 seconds (prevents hung processes)

# Worker Restart
max_requests = 1000  # Restart workers after 1000 requests (prevents memory leaks)
max_requests_jitter = 50  # Add randomness to max_requests to prevent all workers restarting simultaneously

# Logging
accesslog = "-"  # Log access to stdout
errorlog = "-"   # Log errors to stdout
loglevel = "info"  # Logging level (debug, info, warning, error, critical)

# Process Naming
proc_name = "user_api"  # Process name for `ps` and `top` commands

# Server Mechanics
daemon = False  # Run in foreground (not as daemon)
pidfile = None  # No PID file (managed by systemd or Docker instead)

# Application Loading
preload_app = True  # Load application code before forking workers (improves startup time)

# Security
limit_request_line = 4096  # Max size of HTTP request line (prevents DoS)
limit_request_fields = 100  # Max number of header fields (prevents DoS)
limit_request_field_size = 8190  # Max size of HTTP header field (prevents DoS)


def on_starting(server):
    """
    Called before the master process is initialized.
    Use this to perform any application-level initialization.
    """
    print("Starting Gunicorn server...")
    print(f"Workers: {workers}")
    print(f"Binding: {bind}")


def on_reload(server):
    """
    Called when Gunicorn reloads configuration.
    """
    print("Reloading Gunicorn configuration...")


def when_ready(server):
    """
    Called after the server is started and ready to accept requests.
    """
    print("Gunicorn server is ready to accept requests")
    print(f"Listening on http://{bind}")


def worker_exit(server, worker):
    """
    Called when a worker exits.
    """
    print(f"Worker {worker.pid} exited")
