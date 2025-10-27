# Splunk HEC Simulator User Guide

[中文](README_CN.md) | **English**

A complete Splunk HTTP Event Collector (HEC) simulator for receiving and storing audit log streams.

## Features

- ✅ **Fully Compatible with Splunk HEC API**: Implements standard Splunk HEC endpoints
- ✅ **Token Authentication**: Supports Splunk standard token validation
- ✅ **SSL Support**: Optional HTTPS encrypted transmission
- ✅ **High-Performance Async**: Built on aiohttp async framework
- ✅ **Event and Raw Data**: Supports both data formats
- ✅ **Auto Save**: All received logs automatically saved as JSON files
- ✅ **Health Check**: Standard health check endpoint

## Quick Start

### 1. Install Dependencies

```bash
pip install aiohttp aiofiles
```

### 2. Start Service

```bash
python splunk_simulator.py
```

The service will start on `http://0.0.0.0:8088` (Splunk HEC default port)

### 3. Configuration Parameters

After startup, the console will display configuration information:

```
Splunk HEC Simulator Started
Listening address: http://0.0.0.0:8088

Configuration details:
  Domain: localhost (or server IP)
  Port: 8088
  Token: your-hec-token-here
  SSL: Disabled
```

## Integration Configuration

### Configure in Audit Log System

Fill in the following parameters as required by the system:

| Parameter | Value | Description |
|-----------|-------|-------------|
| **Domain** | `localhost` or server IP | Server address running the simulator |
| **Port** | `8088` | Splunk HEC standard port |
| **Token** | `your-hec-token-here` | Valid token configured in code |
| **Enable SSL verification** | Uncheck | SSL verification not needed in HTTP mode |

### Configure Valid Tokens

Modify `VALID_TOKENS` in `splunk_simulator.py`:

```python
VALID_TOKENS = {
    "your-hec-token-here",  # Default token
    "my-custom-token",      # Add custom token
    "github-audit-token",   # Other tokens
}
```

## API Endpoints

### 1. Receive Event Data
```
POST /services/collector/event
```

Receive JSON format event data (single or batch)

**Request Headers:**
```
Authorization: Splunk your-hec-token-here
Content-Type: application/json
```

**Request Body Example:**
```json
{
  "event": {
    "action": "user.login",
    "user": "john@example.com",
    "timestamp": "2025-10-25T10:30:00Z"
  },
  "sourcetype": "audit",
  "index": "main"
}
```

**Response:**
```json
{
  "text": "Success",
  "code": 0,
  "ackId": "uuid-here"
}
```

### 2. Receive Raw Data
```
POST /services/collector/raw
```

Receive raw text data

### 3. Health Check
```
GET /services/collector/health
```

**Response:**
```json
{
  "text": "HEC is healthy",
  "code": 17,
  "event_count": 42
}
```

### 4. Statistics (Extended Feature)
```
GET /stats
```

**Response:**
```json
{
  "status": "running",
  "event_count": 42,
  "stored_files": 42,
  "total_size_bytes": 1024000,
  "storage_dir": "C:\\workspace\\audit_logs"
}
```

## Test Examples

### Test with curl

```bash
# Send event
curl -X POST http://localhost:8088/services/collector/event \
  -H "Authorization: Splunk your-hec-token-here" \
  -H "Content-Type: application/json" \
  -d '{
    "event": {
      "action": "test",
      "message": "Test event"
    }
  }'

# Health check
curl http://localhost:8088/services/collector/health

# View statistics
curl http://localhost:8088/stats
```

### Test with PowerShell

```powershell
# Send event
$headers = @{
    "Authorization" = "Splunk your-hec-token-here"
    "Content-Type" = "application/json"
}
$body = @{
    event = @{
        action = "test"
        message = "Test event"
    }
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8088/services/collector/event" `
    -Method Post -Headers $headers -Body $body

# Health check
Invoke-RestMethod -Uri "http://localhost:8088/services/collector/health"
```

## Data Storage

All received audit logs are saved in the `audit_logs/` directory:

```
audit_logs/
├── 20251025_103045_a1b2c3d4-e5f6-7890-abcd-ef1234567890.json
├── 20251025_103046_b2c3d4e5-f6a7-8901-bcde-f12345678901.json
└── ...
```

Each file contains complete event information:

```json
{
  "event_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "timestamp": "2025-10-25T10:30:45.123456",
  "source_ip": "192.168.1.100",
  "event_data": {
    "event": {
      "action": "user.login",
      "user": "john@example.com"
    }
  }
}
```

## Enable SSL

### 1. Generate Self-Signed Certificate

```bash
# Using OpenSSL
openssl req -x509 -newkey rsa:4096 -nodes \
  -keyout key.pem -out cert.pem -days 365 \
  -subj "/CN=localhost"
```

In Windows PowerShell:
```powershell
# Using New-SelfSignedCertificate
$cert = New-SelfSignedCertificate -DnsName "localhost" -CertStoreLocation "cert:\CurrentUser\My"
```

### 2. Modify Configuration

In `splunk_simulator.py`:

```python
ENABLE_SSL = True
SSL_CERT_FILE = "cert.pem"
SSL_KEY_FILE = "key.pem"
```

### 3. Enable SSL Verification During Configuration

In audit log system:
- Domain: `localhost`
- Port: `8088`
- Token: `your-hec-token-here`
- **Enable SSL verification**: ✅ Check (or uncheck when using self-signed certificate)

## Advanced Configuration

### Change Port

```python
PORT = 8088  # Change to other port, e.g. 9088
```

### Change Storage Directory

```python
STORAGE_DIR = Path("audit_logs")  # Change to other directory
```

### Adjust Maximum Payload Size

```python
MAX_PAYLOAD_SIZE = 50 * 1024 * 1024  # 50MB, can be adjusted
```

### Allow External Access

Default configuration `HOST = "0.0.0.0"` allows access from all network interfaces.

To allow local access only:
```python
HOST = "127.0.0.1"
```

## Troubleshooting

### Token Verification Failed

**Error Response:**
```json
{
  "text": "Invalid authorization",
  "code": 3,
  "invalid-event-number": 0
}
```

**Solution:**
- Check if the configured Token is in `VALID_TOKENS`
- Confirm request header format: `Authorization: Splunk <token>`

### Port Already in Use

**Error Message:** `OSError: [Errno 48] Address already in use`

**Solution:**
- Change `PORT` configuration to another port
- Or stop other services using port 8088

### JSON Parsing Failed

**Error Response:**
```json
{
  "text": "Invalid JSON",
  "code": 6,
  "invalid-event-number": 0
}
```

**Solution:**
- Confirm sent data is valid JSON format
- Check if Content-Type is `application/json`

## Log Viewing

Service runtime logs are output to console in real-time:

```
2025-10-25 10:30:45 - __main__ - INFO - Audit log storage directory: C:\workspace\audit_logs
2025-10-25 10:30:45 - __main__ - INFO - Configured valid tokens: 3
2025-10-25 10:30:45 - __main__ - INFO - Splunk HEC Simulator Started
2025-10-25 10:31:20 - __main__ - INFO - Saved event a1b2c3d4... to 20251025_103120_a1b2c3d4.json
2025-10-25 10:31:20 - __main__ - INFO - Successfully processed 1 events, source: 192.168.1.100
```

## Performance Optimization

- ✅ Async I/O operations, non-blocking main thread
- ✅ Supports concurrent request processing
- ✅ Batch event processing
- ✅ Large file support (default 50MB)

## Security Recommendations

1. **Use Strong Tokens in Production**: Replace default token with complex string
2. **Enable SSL**: Encrypt audit log data transmission
3. **Restrict Access Source**: Use firewall to limit accessible IPs
4. **Regular Log Cleanup**: Avoid disk space exhaustion

## Differences from Real Splunk

| Feature | Simulator | Real Splunk |
|---------|-----------|-------------|
| HEC Endpoint | ✅ | ✅ |
| Token Authentication | ✅ | ✅ |
| SSL Support | ✅ | ✅ |
| Data Indexing | Save as files | Index to database |
| Search Query | ❌ | ✅ |
| Data Analysis | ❌ | ✅ |
| Real-time Monitoring | ❌ | ✅ |

The simulator focuses on **receiving and storing** audit logs, and does not provide search and analysis capabilities.

## Post-Processing

Received JSON log files can be:
- Batch processed and analyzed using scripts
- Imported to database
- Sent to real Splunk or other log analysis systems
- Analyzed using Python for data analysis

## Support

If you have problems, please check:
1. Log output information
2. Network connection and port status
3. Token configuration is correct
4. SSL certificate is valid (if enabled)
