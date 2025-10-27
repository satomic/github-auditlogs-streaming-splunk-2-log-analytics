# Splunk HEC 模拟器使用指南

**中文** | [English](README.md)

一个完整的 Splunk HTTP Event Collector (HEC) 模拟器，用于接收和存储审计日志流。

## 功能特性

- ✅ **完全兼容 Splunk HEC API**: 实现标准的 Splunk HEC 端点
- ✅ **Token 认证**: 支持 Splunk 标准的 Token 验证
- ✅ **SSL 支持**: 可选的 HTTPS 加密传输
- ✅ **高性能异步**: 基于 aiohttp 异步框架
- ✅ **事件和原始数据**: 支持两种数据格式
- ✅ **自动保存**: 所有接收的日志自动保存为 JSON 文件
- ✅ **健康检查**: 标准的健康检查端点

## 快速开始

### 1. 安装依赖

```bash
pip install aiohttp aiofiles
```

### 2. 启动服务

```bash
python splunk_simulator.py
```

服务将在 `http://0.0.0.0:8088` 启动（Splunk HEC 默认端口）

### 3. 配置参数

启动后，控制台会显示配置信息：

```
Splunk HEC 模拟器已启动
监听地址: http://0.0.0.0:8088

配置说明:
  Domain: localhost (或服务器IP)
  Port: 8088
  Token: your-hec-token-here
  SSL: 未启用
```

## 对接配置

### 在审计日志系统中配置

根据系统要求填写以下参数：

| 参数 | 值 | 说明 |
|------|-----|------|
| **Domain** | `localhost` 或服务器IP | 运行模拟器的服务器地址 |
| **Port** | `8088` | Splunk HEC 标准端口 |
| **Token** | `your-hec-token-here` | 在代码中配置的有效token |
| **Enable SSL verification** | 取消勾选 | HTTP模式下不需要SSL验证 |

### 配置有效的 Token

在 `splunk_simulator.py` 中修改 `VALID_TOKENS`：

```python
VALID_TOKENS = {
    "your-hec-token-here",  # 默认token
    "my-custom-token",      # 添加自定义token
    "github-audit-token",   # 其他token
}
```

## API 端点

### 1. 接收事件数据
```
POST /services/collector/event
```

接收 JSON 格式的事件数据（单个或批量）

**请求头:**
```
Authorization: Splunk your-hec-token-here
Content-Type: application/json
```

**请求体示例:**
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

**响应:**
```json
{
  "text": "Success",
  "code": 0,
  "ackId": "uuid-here"
}
```

### 2. 接收原始数据
```
POST /services/collector/raw
```

接收原始文本数据

### 3. 健康检查
```
GET /services/collector/health
```

**响应:**
```json
{
  "text": "HEC is healthy",
  "code": 17,
  "event_count": 42
}
```

### 4. 统计信息（扩展功能）
```
GET /stats
```

**响应:**
```json
{
  "status": "running",
  "event_count": 42,
  "stored_files": 42,
  "total_size_bytes": 1024000,
  "storage_dir": "C:\\workspace\\audit_logs"
}
```

## 测试示例

### 使用 curl 测试

```bash
# 发送事件
curl -X POST http://localhost:8088/services/collector/event \
  -H "Authorization: Splunk your-hec-token-here" \
  -H "Content-Type: application/json" \
  -d '{
    "event": {
      "action": "test",
      "message": "测试事件"
    }
  }'

# 健康检查
curl http://localhost:8088/services/collector/health

# 查看统计
curl http://localhost:8088/stats
```

### 使用 PowerShell 测试

```powershell
# 发送事件
$headers = @{
    "Authorization" = "Splunk your-hec-token-here"
    "Content-Type" = "application/json"
}
$body = @{
    event = @{
        action = "test"
        message = "测试事件"
    }
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8088/services/collector/event" `
    -Method Post -Headers $headers -Body $body

# 健康检查
Invoke-RestMethod -Uri "http://localhost:8088/services/collector/health"
```

## 数据存储

所有接收到的审计日志保存在 `audit_logs/` 目录下：

```
audit_logs/
├── 20251025_103045_a1b2c3d4-e5f6-7890-abcd-ef1234567890.json
├── 20251025_103046_b2c3d4e5-f6a7-8901-bcde-f12345678901.json
└── ...
```

每个文件包含完整的事件信息：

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

## 启用 SSL

### 1. 生成自签名证书

```bash
# 使用 OpenSSL
openssl req -x509 -newkey rsa:4096 -nodes \
  -keyout key.pem -out cert.pem -days 365 \
  -subj "/CN=localhost"
```

在 Windows PowerShell 中：
```powershell
# 使用 New-SelfSignedCertificate
$cert = New-SelfSignedCertificate -DnsName "localhost" -CertStoreLocation "cert:\CurrentUser\My"
```

### 2. 修改配置

在 `splunk_simulator.py` 中：

```python
ENABLE_SSL = True
SSL_CERT_FILE = "cert.pem"
SSL_KEY_FILE = "key.pem"
```

### 3. 配置时启用 SSL 验证

在审计日志系统中：
- Domain: `localhost`
- Port: `8088`
- Token: `your-hec-token-here`
- **Enable SSL verification**: ✅ 勾选（或使用自签名证书时取消勾选）

## 高级配置

### 修改端口

```python
PORT = 8088  # 改为其他端口，如 9088
```

### 修改存储目录

```python
STORAGE_DIR = Path("audit_logs")  # 改为其他目录
```

### 调整最大负载大小

```python
MAX_PAYLOAD_SIZE = 50 * 1024 * 1024  # 50MB，可以调整
```

### 允许外部访问

默认配置 `HOST = "0.0.0.0"` 允许所有网络接口访问。

如果只允许本地访问：
```python
HOST = "127.0.0.1"
```

## 故障排除

### Token 验证失败

**错误响应:**
```json
{
  "text": "Invalid authorization",
  "code": 3,
  "invalid-event-number": 0
}
```

**解决方法:**
- 检查配置的 Token 是否在 `VALID_TOKENS` 中
- 确认请求头格式：`Authorization: Splunk <token>`

### 端口被占用

**错误信息:** `OSError: [Errno 48] Address already in use`

**解决方法:**
- 修改 `PORT` 配置为其他端口
- 或者停止占用 8088 端口的其他服务

### JSON 解析失败

**错误响应:**
```json
{
  "text": "Invalid JSON",
  "code": 6,
  "invalid-event-number": 0
}
```

**解决方法:**
- 确认发送的数据是有效的 JSON 格式
- 检查 Content-Type 是否为 `application/json`

## 日志查看

服务运行日志会实时输出到控制台：

```
2025-10-25 10:30:45 - __main__ - INFO - 审计日志存储目录: C:\workspace\audit_logs
2025-10-25 10:30:45 - __main__ - INFO - 配置的有效 tokens: 3 个
2025-10-25 10:30:45 - __main__ - INFO - Splunk HEC 模拟器已启动
2025-10-25 10:31:20 - __main__ - INFO - 已保存事件 a1b2c3d4... 到 20251025_103120_a1b2c3d4.json
2025-10-25 10:31:20 - __main__ - INFO - 成功处理 1 个事件，来源: 192.168.1.100
```

## 性能优化

- ✅ 异步 I/O 操作，不阻塞主线程
- ✅ 支持并发请求处理
- ✅ 批量事件处理
- ✅ 大文件支持（默认 50MB）

## 安全建议

1. **生产环境使用强 Token**: 替换默认的 token 为复杂字符串
2. **启用 SSL**: 加密传输审计日志数据
3. **限制访问来源**: 使用防火墙限制可访问的 IP
4. **定期清理日志**: 避免磁盘空间耗尽

## 与真实 Splunk 的区别

| 特性 | 模拟器 | 真实 Splunk |
|------|--------|------------|
| HEC 端点 | ✅ | ✅ |
| Token 认证 | ✅ | ✅ |
| SSL 支持 | ✅ | ✅ |
| 数据索引 | 保存为文件 | 索引到数据库 |
| 搜索查询 | ❌ | ✅ |
| 数据分析 | ❌ | ✅ |
| 实时监控 | ❌ | ✅ |

模拟器专注于**接收和存储**审计日志，不提供搜索和分析功能。

## 后续处理

接收到的 JSON 日志文件可以：
- 使用脚本批量处理和分析
- 导入到数据库
- 发送到真实的 Splunk 或其他日志分析系统
- 使用 Python 进行数据分析

## 支持

如有问题，请检查：
1. 日志输出信息
2. 网络连接和端口状态
3. Token 配置是否正确
4. SSL 证书是否有效（如启用）
