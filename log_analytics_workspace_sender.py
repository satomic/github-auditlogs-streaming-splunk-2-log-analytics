# Import required modules
from azure.identity import ClientSecretCredential
from azure.monitor.ingestion import LogsIngestionClient
from azure.core.exceptions import HttpResponseError

# Import configuration
try:
    import config
    # Load Azure DCR configuration from config.py
    endpoint_uri = config.AZURE_DCR_ENDPOINT_URI
    dcr_immutableid = config.AZURE_DCR_IMMUTABLE_ID
    stream_name = config.AZURE_DCR_STREAM_NAME
    tenant_id = config.AZURE_TENANT_ID
    client_id = config.AZURE_CLIENT_ID
    client_secret = config.AZURE_CLIENT_SECRET
except ImportError:
    # Fallback to config_example if config.py doesn't exist
    try:
        import config_example as config
        endpoint_uri = config.AZURE_DCR_ENDPOINT_URI
        dcr_immutableid = config.AZURE_DCR_IMMUTABLE_ID
        stream_name = config.AZURE_DCR_STREAM_NAME
        tenant_id = config.AZURE_TENANT_ID
        client_id = config.AZURE_CLIENT_ID
        client_secret = config.AZURE_CLIENT_SECRET
    except ImportError:
        # Use default values if no config file exists
        print("Warning: No configuration file found. Using placeholder values.")
        endpoint_uri = "https://your-dce-endpoint.region.ingest.monitor.azure.com"
        dcr_immutableid = "dcr-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
        stream_name = "Custom-Json-your_table_CL"
        tenant_id = "your-tenant-id-here"
        client_id = "your-client-id-here"
        client_secret = "your-client-secret-here"

# Create Azure credential and client
credential = ClientSecretCredential(
    tenant_id=tenant_id,
    client_id=client_id,
    client_secret=client_secret
)
client = LogsIngestionClient(endpoint=endpoint_uri, credential=credential, logging_enable=True)

# Sample GitHub audit log event for testing
raw_auditlogs_event_sample_rename = {
    "@timestamp": 1760618800673,
    "_document_id": "pL-8vLTennibDw3q8eM6og",
    "action": "repo.rename",
    "actor": "haha",
    "actor_id": 9782493,
    "actor_ip": "156.59.13.5",
    "actor_is_bot": False,
    "actor_location": {
        "country_code": "SG"
    },
    "business": "hellokitty",
    "business_id": 208076,
    "created_at": 1760618800673,
    "old_name": "test11",
    "operation_type": "modify",
    "org": "normal-org",
    "org_id": 194872230,
    "public_repo": False,
    "repo": "normal-org/test12",
    "repo_id": 916395143,
    "request_access_security_header": None,
    "request_id": "1F67:3DEB9E:1063377:11348CC:68F0E92E",
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36 Edg/141.0.0.0",
    "visibility": "internal"
}
    
def get_event_body(raw_event_data):
    # Convert timestamp from milliseconds to ISO format
    timestamp_ms = raw_event_data.get('@timestamp') or raw_event_data.get('created_at')
    if timestamp_ms:
        from datetime import datetime
        time_generated = datetime.utcfromtimestamp(timestamp_ms / 1000.0).isoformat() + 'Z'
    else:
        from datetime import datetime
        time_generated = datetime.utcnow().isoformat() + 'Z'
    
    body = {
        'TimeGenerated': time_generated,
        'Action': raw_event_data.get('action', ''),
        'Actor': raw_event_data.get('actor', ''),
        'ActorId': raw_event_data.get('actor_id'),
        'ActorIp': raw_event_data.get('actor_ip', ''),
        'ActorIsBot': raw_event_data.get('actor_is_bot', False),
        'ActorLocationCountry': raw_event_data.get('actor_location', {}).get('country_code', ''),
        'Business': raw_event_data.get('business', ''),
        'BusinessId': raw_event_data.get('business_id'),
        'CreatedAt': raw_event_data.get('created_at'),
        'DocumentId': raw_event_data.get('_document_id', ''),
        'OldName': raw_event_data.get('old_name', ''),
        'OperationType': raw_event_data.get('operation_type', ''),
        'Organization': raw_event_data.get('org', ''),
        'OrganizationId': raw_event_data.get('org_id'),
        'PublicRepo': raw_event_data.get('public_repo', False),
        'Repository': raw_event_data.get('repo', ''),
        'RepositoryId': raw_event_data.get('repo_id'),
        'RequestId': raw_event_data.get('request_id', ''),
        'UserAgent': raw_event_data.get('user_agent', ''),
        'Visibility': raw_event_data.get('visibility', ''),
        'RawData': raw_event_data  # Keep original JSON for reference
    }

    return body


def send_event_to_dcr(raw_event_data):

    try:
        client.upload(
            rule_id=dcr_immutableid, 
            stream_name=stream_name, 
            logs=[get_event_body(raw_event_data)]
        )
    except HttpResponseError as e:
        print(f"Upload failed: {e}")