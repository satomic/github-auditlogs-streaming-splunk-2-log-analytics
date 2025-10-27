"""
Splunk HEC (HTTP Event Collector) Simulator
Simulates Splunk HEC receiving endpoint for receiving audit log streams

Compliant with Splunk HEC API specifications:
- POST /services/collector/event - Receive single or batch events
- POST /services/collector/raw - Receive raw data
- GET /services/collector/health - Health check
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
import uuid
import ssl

from aiohttp import web
import aiofiles

# Import Azure Log Analytics DCR sending function
try:
    from log_analytics_workspace_sender import send_event_to_dcr
    DCR_ENABLED = True
    print("✅ Azure Log Analytics DCR sending module imported")
except ImportError as e:
    DCR_ENABLED = False
    print(f"⚠️  Failed to import DCR sending module: {e}")
    print("   Events will only be saved to local files")

# =============================================================================
# Configuration Loading - Prioritize config.py
# =============================================================================
try:
    import config
    config_loaded = True
    print("✅ config.py configuration file loaded")
except ImportError:
    # If config.py doesn't exist, use config.example as default configuration module
    try:
        import config_example as config
        config_loaded = False
        print("ℹ️  config.py not found, using config.example configuration")
        print("💡 Tip: Copy config.example.py to config.py for custom configuration")
    except ImportError:
        # If even config.example.py doesn't exist, define basic default configuration
        class config:
            from pathlib import Path
            HOST = "0.0.0.0"
            PORT = 8088
            STORAGE_DIR = Path("audit_logs")
            MAX_PAYLOAD_SIZE = 50 * 1024 * 1024
            VALID_TOKENS = {"your-hec-token-here", "github-audit-token"}
            ENABLE_SSL = False
            SSL_CERT_FILE = "cert.pem"
            SSL_KEY_FILE = "key.pem"
            LOG_LEVEL = logging.INFO
        config_loaded = False
        print("⚠️  Configuration file not found, using built-in default configuration")

# Configure logging
LOG_LEVEL = getattr(config, 'LOG_LEVEL', logging.INFO)
logging.basicConfig(
    level=LOG_LEVEL,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Get configuration from config module
STORAGE_DIR = config.STORAGE_DIR
HOST = config.HOST
PORT = config.PORT
MAX_PAYLOAD_SIZE = config.MAX_PAYLOAD_SIZE
VALID_TOKENS = config.VALID_TOKENS
ENABLE_SSL = config.ENABLE_SSL
SSL_CERT_FILE = config.SSL_CERT_FILE
SSL_KEY_FILE = config.SSL_KEY_FILE


class SplunkHECSimulator:
    """Splunk HEC Simulator"""
    
    def __init__(self, storage_dir: Path, valid_tokens: set):
        self.storage_dir = storage_dir
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.valid_tokens = valid_tokens
        self.event_count = 0
        logger.info(f"Audit log storage directory: {self.storage_dir.absolute()}")
        logger.info(f"Configured valid tokens: {len(self.valid_tokens)}")
    
    def verify_token(self, request: web.Request) -> bool:
        """Verify HEC Token"""
        auth_header = request.headers.get('Authorization', '')
        
        # Splunk HEC uses "Splunk <token>" format
        if auth_header.startswith('Splunk '):
            token = auth_header[7:].strip()
            return token in self.valid_tokens
        
        return False
    
    async def save_event(self, event_data: Dict[str, Any], source_ip: str) -> str:
        """Save event to file and send to Azure Log Analytics DCR"""
        event_id = str(uuid.uuid4())
        timestamp = datetime.utcnow()
        filename = f"{timestamp.strftime('%Y%m%d_%H%M%S')}_{event_id}.json"
        filepath = self.storage_dir / filename
        
        # Construct complete event record
        full_event = {
            "event_id": event_id,
            "timestamp": timestamp.isoformat(),
            "source_ip": source_ip,
            "event_data": event_data
        }
        
        # Write file asynchronously
        async with aiofiles.open(filepath, 'w', encoding='utf-8') as f:
            await f.write(json.dumps(full_event, indent=2, ensure_ascii=False))
        
        self.event_count += 1
        logger.info(f"Saved event {event_id} to {filename}")
        
        # Send to Azure Log Analytics DCR
        if DCR_ENABLED:
            try:
                # Extract raw event data (GitHub audit log format)
                raw_event = event_data.get('event', event_data)
                
                # Send to DCR in background without blocking main flow
                asyncio.create_task(self._send_to_dcr_async(raw_event, event_id))
                
            except Exception as e:
                logger.error(f"Error sending to DCR: {e}", exc_info=True)
        
        return event_id
    
    async def _send_to_dcr_async(self, raw_event: Dict[str, Any], event_id: str):
        """Asynchronously send event to Azure Log Analytics DCR"""
        try:
            # Call synchronous DCR sending function in async environment
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, send_event_to_dcr, raw_event)
            logger.info(f"✅ Event {event_id} sent to Azure DCR")
        except Exception as e:
            logger.error(f"❌ Failed to send event {event_id} to DCR: {e}")
    
    async def handle_event(self, request: web.Request) -> web.Response:
        """
        Handle /services/collector/event endpoint
        Receive JSON format event data
        """
        # Verify Token
        if not self.verify_token(request):
            logger.warning(f"Token verification failed, source: {request.remote}")
            return web.json_response(
                {
                    "text": "Invalid authorization",
                    "code": 3,
                    "invalid-event-number": 0
                },
                status=403
            )
        
        try:
            # Read request body
            body = await request.read()
            
            # Parse JSON
            try:
                data = json.loads(body)
            except json.JSONDecodeError as e:
                logger.error(f"JSON parsing failed: {e}")
                return web.json_response(
                    {
                        "text": "Invalid JSON",
                        "code": 6,
                        "invalid-event-number": 0
                    },
                    status=400
                )
            
            # Splunk HEC supports single event or event array
            events = []
            if isinstance(data, list):
                events = data
            else:
                events = [data]
            
            # Save all events
            source_ip = request.remote or "unknown"
            saved_ids = []
            
            for event in events:
                event_id = await self.save_event(event, source_ip)
                saved_ids.append(event_id)
            
            # Return Splunk HEC standard response
            response = {
                "text": "Success",
                "code": 0,
                "ackId": saved_ids[0] if saved_ids else None
            }
            
            logger.info(f"Successfully processed {len(events)} events, source: {source_ip}")
            
            return web.json_response(response, status=200)
            
        except Exception as e:
            logger.error(f"Error processing event: {e}", exc_info=True)
            return web.json_response(
                {
                    "text": f"Error processing event: {str(e)}",
                    "code": 5,
                    "invalid-event-number": 0
                },
                status=500
            )
    
    async def handle_raw(self, request: web.Request) -> web.Response:
        """
        Handle /services/collector/raw endpoint
        Receive raw data
        """
        # Verify Token
        if not self.verify_token(request):
            logger.warning(f"Token verification failed, source: {request.remote}")
            return web.json_response(
                {
                    "text": "Invalid authorization",
                    "code": 3
                },
                status=403
            )
        
        try:
            # Read raw data
            body = await request.read()
            raw_data = body.decode('utf-8', errors='replace')
            
            # Wrap in event format for saving
            event_data = {
                "event_type": "raw",
                "raw_data": raw_data,
                "content_type": request.headers.get('Content-Type', 'unknown')
            }
            
            source_ip = request.remote or "unknown"
            event_id = await self.save_event(event_data, source_ip)
            
            response = {
                "text": "Success",
                "code": 0,
                "ackId": event_id
            }
            
            logger.info(f"Successfully processed raw data, size: {len(body)} bytes, source: {source_ip}")
            
            return web.json_response(response, status=200)
            
        except Exception as e:
            logger.error(f"Error processing raw data: {e}", exc_info=True)
            return web.json_response(
                {
                    "text": f"Error processing raw data: {str(e)}",
                    "code": 5
                },
                status=500
            )
    
    async def handle_collector(self, request: web.Request) -> web.Response:
        """
        Handle generic /services/collector endpoint
        Automatically identify content type and route to corresponding handler
        This is a compatibility endpoint as some clients use this instead of /event or /raw
        """
        # Verify Token
        if not self.verify_token(request):
            logger.warning(f"Token verification failed, source: {request.remote}")
            return web.json_response(
                {
                    "text": "Invalid authorization",
                    "code": 3,
                    "invalid-event-number": 0
                },
                status=403
            )
        
        try:
            # Read request body
            body = await request.read()
            content_type = request.headers.get('Content-Type', '').lower()
            
            # Debug logging
            logger.debug(f"Received request - Content-Type: {content_type}, Body length: {len(body)}")
            logger.debug(f"Request headers: {dict(request.headers)}")
            
            # If body is empty, return error
            if not body:
                logger.warning(f"Received empty request body, source: {request.remote}")
                return web.json_response(
                    {
                        "text": "No data received",
                        "code": 5,
                        "invalid-event-number": 0
                    },
                    status=400
                )
            
            # Try to parse as JSON
            try:
                data = json.loads(body)
                # Successfully parsed as JSON, process as event
                logger.info(f"Parsed as JSON data, processing as event")
                
                # Splunk HEC supports single event or event array
                events = []
                if isinstance(data, list):
                    events = data
                else:
                    events = [data]
                
                # Save all events
                source_ip = request.remote or "unknown"
                saved_ids = []
                
                for event in events:
                    event_id = await self.save_event(event, source_ip)
                    saved_ids.append(event_id)
                
                # Return success response
                response = {
                    "text": "Success",
                    "code": 0,
                    "ackId": saved_ids[0] if saved_ids else None
                }
                
                logger.info(f"Successfully processed {len(events)} events, source: {source_ip}")
                return web.json_response(response, status=200)
                
            except json.JSONDecodeError as e:
                # JSON parsing failed, try processing as raw data
                logger.info(f"JSON parsing failed, processing as raw data: {e}")
                logger.debug(f"First 100 bytes of raw data: {body[:100]}")
                
                # Wrap in event format for saving
                raw_data = body.decode('utf-8', errors='replace')
                event_data = {
                    "event_type": "raw",
                    "raw_data": raw_data,
                    "content_type": content_type
                }
                
                source_ip = request.remote or "unknown"
                event_id = await self.save_event(event_data, source_ip)
                
                response = {
                    "text": "Success",
                    "code": 0,
                    "ackId": event_id
                }
                
                logger.info(f"Successfully processed raw data, size: {len(body)} bytes, source: {source_ip}")
                return web.json_response(response, status=200)
                
        except Exception as e:
            logger.error(f"Error processing request: {e}", exc_info=True)
            return web.json_response(
                {
                    "text": f"Error processing request: {str(e)}",
                    "code": 5
                },
                status=500
            )
    
    async def handle_health(self, request: web.Request) -> web.Response:
        """
        Handle health check endpoint
        """
        return web.json_response(
            {
                "text": "HEC is healthy",
                "code": 17,
                "event_count": self.event_count
            },
            status=200
        )
    
    async def handle_stats(self, request: web.Request) -> web.Response:
        """
        Statistics endpoint (extended functionality, not Splunk HEC standard)
        """
        # Count stored files
        files = list(self.storage_dir.glob("*.json"))
        total_size = sum(f.stat().st_size for f in files)
        
        return web.json_response({
            "status": "running",
            "event_count": self.event_count,
            "stored_files": len(files),
            "total_size_bytes": total_size,
            "storage_dir": str(self.storage_dir.absolute())
        })


async def create_app() -> web.Application:
    """Create aiohttp application"""
    # Initialize simulator
    simulator = SplunkHECSimulator(STORAGE_DIR, VALID_TOKENS)
    
    # Create application
    app = web.Application(client_max_size=MAX_PAYLOAD_SIZE)
    
    # Configure routes - Splunk HEC standard endpoints
    # Generic collector endpoint (some clients use this)
    app.router.add_post('/services/collector', simulator.handle_collector)
    # Specific endpoints
    app.router.add_post('/services/collector/event', simulator.handle_event)
    app.router.add_post('/services/collector/raw', simulator.handle_raw)
    app.router.add_get('/services/collector/health', simulator.handle_health)
    
    # Additional statistics endpoint
    app.router.add_get('/stats', simulator.handle_stats)
    
    return app


def create_ssl_context() -> Optional[ssl.SSLContext]:
    """Create SSL context"""
    if not ENABLE_SSL:
        return None
    
    cert_file = Path(SSL_CERT_FILE)
    key_file = Path(SSL_KEY_FILE)
    
    if not cert_file.exists() or not key_file.exists():
        logger.warning(f"SSL certificate files not found: {cert_file} or {key_file}")
        logger.warning("Will run in HTTP mode")
        return None
    
    ssl_context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    ssl_context.load_cert_chain(cert_file, key_file)
    
    logger.info("SSL enabled")
    return ssl_context


async def main():
    """Main function"""
    app = await create_app()
    
    # Create SSL context
    ssl_context = create_ssl_context()
    
    # Start server
    runner = web.AppRunner(app)
    await runner.setup()
    
    site = web.TCPSite(runner, HOST, PORT, ssl_context=ssl_context)
    await site.start()
    
    protocol = "https" if ssl_context else "http"
    logger.info(f"")
    logger.info(f"{'='*60}")
    logger.info(f"Splunk HEC Simulator Started")
    logger.info(f"{'='*60}")
    logger.info(f"Configuration source: {'config.py (custom configuration)' if config_loaded else 'default configuration'}")
    logger.info(f"Listening address: {protocol}://{HOST}:{PORT}")
    logger.info(f"")
    logger.info(f"Endpoint list:")
    logger.info(f"  - POST {protocol}://localhost:{PORT}/services/collector (generic endpoint)")
    logger.info(f"  - POST {protocol}://localhost:{PORT}/services/collector/event")
    logger.info(f"  - POST {protocol}://localhost:{PORT}/services/collector/raw")
    logger.info(f"  - GET  {protocol}://localhost:{PORT}/services/collector/health")
    logger.info(f"  - GET  {protocol}://localhost:{PORT}/stats")
    logger.info(f"")
    logger.info(f"Configuration details:")
    logger.info(f"  Domain: localhost (or server IP)")
    logger.info(f"  Port: {PORT}")
    logger.info(f"  Token: {list(VALID_TOKENS)[0]}")
    logger.info(f"  Total tokens: {len(VALID_TOKENS)}")
    logger.info(f"  SSL: {'Enabled' if ssl_context else 'Disabled'}")
    logger.info(f"")
    logger.info(f"Integration features:")
    logger.info(f"  Azure DCR: {'✅ Enabled' if DCR_ENABLED else '❌ Disabled'}")
    logger.info(f"")
    logger.info(f"Log storage directory: {STORAGE_DIR.absolute()}")
    if not config_loaded:
        logger.info(f"")
        logger.info(f"💡 Tip: Copy config.example.py to config.py for custom configuration")
    logger.info(f"{'='*60}")
    logger.info(f"")
    
    # Keep running
    try:
        await asyncio.Event().wait()
    except KeyboardInterrupt:
        logger.info("Shutting down server...")
    finally:
        await runner.cleanup()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Service stopped")
