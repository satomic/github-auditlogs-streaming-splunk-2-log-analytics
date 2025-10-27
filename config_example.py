"""
Splunk HEC Simulator Configuration File
Copy this file to config.py and modify settings
"""

from pathlib import Path

# =============================================================================
# Basic Configuration
# =============================================================================

# Server listening address
# "0.0.0.0" - Allow access from all network interfaces (recommended for receiving remote logs)
# "127.0.0.1" - Only allow local access (more secure)
HOST = "0.0.0.0"

# Server port (Splunk HEC default is 8088)
PORT = 8088

# Log storage directory
STORAGE_DIR = Path("audit_logs")

# Maximum request body size (bytes)
MAX_PAYLOAD_SIZE = 50 * 1024 * 1024  # 50MB

# =============================================================================
# Token Configuration
# =============================================================================

# Valid HEC Token list
# Use one of the tokens listed here when configuring online systems
# Recommendations:
# - Use strong random strings (at least 32 characters)
# - Use different tokens for different systems
# - Rotate tokens regularly
VALID_TOKENS = {
    "your-hec-token-here",           # Default token (please change!)
    "github-audit-token",            # Dedicated for GitHub audit logs
    # Add more tokens:
    # "system-a-token-abc123",
    # "system-b-token-def456",
}

# =============================================================================
# SSL/TLS Configuration
# =============================================================================

# Enable SSL/TLS encryption
# True - Use HTTPS (certificate files required)
# False - Use HTTP (suitable for testing and internal network environments)
ENABLE_SSL = False

# SSL certificate file paths (only needed when ENABLE_SSL = True)
SSL_CERT_FILE = "cert.pem"  # Certificate file
SSL_KEY_FILE = "key.pem"    # Private key file

# Command to generate self-signed certificate:
# openssl req -x509 -newkey rsa:4096 -nodes \
#   -keyout key.pem -out cert.pem -days 365 \
#   -subj "/CN=localhost"

# =============================================================================
# Logging Configuration
# =============================================================================

# Log level
# DEBUG - Detailed debugging information
# INFO - General information (recommended)
# WARNING - Warning messages
# ERROR - Error messages
LOG_LEVEL = "INFO"

# Whether to log detailed request information
LOG_REQUEST_DETAILS = True

# =============================================================================
# Advanced Configuration
# =============================================================================

# Log filename format
# Available variables: {timestamp}, {event_id}
LOG_FILENAME_FORMAT = "{timestamp}_{event_id}.json"

# Timestamp format
TIMESTAMP_FORMAT = "%Y%m%d_%H%M%S"

# Whether to prettify JSON output (improves readability but increases file size)
JSON_INDENT = 2

# Whether to save request headers
SAVE_HEADERS = True

# Whether to save query parameters
SAVE_QUERY_PARAMS = True

# =============================================================================
# Performance Configuration
# =============================================================================

# Number of concurrent async write workers
ASYNC_WRITE_WORKERS = 10

# Enable request rate limiting
ENABLE_RATE_LIMIT = False

# Rate limit (maximum requests per second)
RATE_LIMIT_PER_SECOND = 100

# =============================================================================
# File Management Configuration
# =============================================================================

# Enable automatic cleanup of old logs
AUTO_CLEANUP_ENABLED = False

# Log retention days (only effective when AUTO_CLEANUP_ENABLED = True)
LOG_RETENTION_DAYS = 30

# Maximum storage space (MB), stop receiving new logs after exceeding
MAX_STORAGE_MB = 10000  # 10GB

# =============================================================================
# Notification Configuration (Optional)
# =============================================================================

# Enable event notifications (can be used for integration with other systems)
ENABLE_WEBHOOK_NOTIFICATION = False

# Notification Webhook URL
NOTIFICATION_WEBHOOK_URL = "http://localhost:9000/notify"

# =============================================================================
# Azure Log Analytics DCR Configuration
# =============================================================================

# Azure Data Collection Rule (DCR) endpoint configuration
# These settings are used to send audit logs to Azure Log Analytics Workspace

# Logs ingestion endpoint of the DCR
AZURE_DCR_ENDPOINT_URI = "https://your-dce-endpoint.region.ingest.monitor.azure.com"

# immutableId property of the Data Collection Rule
AZURE_DCR_IMMUTABLE_ID = "dcr-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"

# Name of the stream in the DCR that represents the destination table
AZURE_DCR_STREAM_NAME = "Custom-Json-your_table_CL"

# Azure AD Service Principal credentials for authentication
# Create a service principal with permissions to the DCR
AZURE_TENANT_ID = "your-tenant-id-here"
AZURE_CLIENT_ID = "your-client-id-here"
AZURE_CLIENT_SECRET = "your-client-secret-here"

# =============================================================================
# Example Configuration Scenarios
# =============================================================================

# Scenario 1: Development/Testing Environment
# HOST = "127.0.0.1"
# PORT = 8088
# ENABLE_SSL = False
# LOG_LEVEL = "DEBUG"

# Scenario 2: Production Environment (Internal Network)
# HOST = "0.0.0.0"
# PORT = 8088
# ENABLE_SSL = False
# LOG_LEVEL = "INFO"
# AUTO_CLEANUP_ENABLED = True
# LOG_RETENTION_DAYS = 90

# Scenario 3: Production Environment (Internet)
# HOST = "0.0.0.0"
# PORT = 8088
# ENABLE_SSL = True  # Must enable SSL
# SSL_CERT_FILE = "/path/to/cert.pem"
# SSL_KEY_FILE = "/path/to/key.pem"
# LOG_LEVEL = "INFO"
# ENABLE_RATE_LIMIT = True
# RATE_LIMIT_PER_SECOND = 50

# =============================================================================
# Usage Instructions
# =============================================================================
"""
1. Copy this file as config.py:
   cp config.example.py config.py

2. Modify configuration (focus on):
   - VALID_TOKENS: Set strong random tokens
   - HOST/PORT: Adjust according to network environment
   - ENABLE_SSL: Recommended to enable in production

3. Import in splunk_simulator.py:
   from config import *

4. Start service:
   python splunk_simulator.py

Important Notes:
- config.py should be added to .gitignore to avoid leaking sensitive information
- Tokens should be kept secret and rotated regularly
- Strongly recommended to enable SSL in production environments
- Monitor disk space and enable automatic cleanup
"""
