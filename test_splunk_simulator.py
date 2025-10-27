"""
Splunk HEC Simulator Test Script
For testing various endpoints of splunk_simulator.py
"""

import requests
import json
import time

# Configuration
BASE_URL = "http://localhost:8088"
TOKEN = "your-hec-token-here"
HEADERS = {
    "Authorization": f"Splunk {TOKEN}",
    "Content-Type": "application/json"
}


def test_health():
    """Test health check endpoint"""
    print("\n" + "="*60)
    print("Test 1: Health Check")
    print("="*60)
    
    url = f"{BASE_URL}/services/collector/health"
    response = requests.get(url)
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    assert response.status_code == 200
    print("✅ Health check passed")


def test_single_event():
    """Test sending a single event"""
    print("\n" + "="*60)
    print("Test 2: Send Single Event")
    print("="*60)
    
    url = f"{BASE_URL}/services/collector/event"
    
    event_data = {
        "event": {
            "action": "user.login",
            "user": "test@example.com",
            "ip": "192.168.1.100",
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        },
        "sourcetype": "audit",
        "index": "main"
    }
    
    print(f"Sending data: {json.dumps(event_data, indent=2, ensure_ascii=False)}")
    
    response = requests.post(url, headers=HEADERS, json=event_data)
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    assert response.status_code == 200
    assert response.json()["code"] == 0
    print("✅ Single event sent successfully")


def test_multiple_events():
    """Test sending multiple events"""
    print("\n" + "="*60)
    print("Test 3: Send Batch Events")
    print("="*60)
    
    url = f"{BASE_URL}/services/collector/event"
    
    events = [
        {
            "event": {
                "action": "file.created",
                "file": "test1.txt",
                "user": "alice"
            }
        },
        {
            "event": {
                "action": "file.deleted",
                "file": "test2.txt",
                "user": "bob"
            }
        },
        {
            "event": {
                "action": "user.logout",
                "user": "charlie"
            }
        }
    ]
    
    print(f"Sending {len(events)} events")
    
    response = requests.post(url, headers=HEADERS, json=events)
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    assert response.status_code == 200
    assert response.json()["code"] == 0
    print("✅ Batch events sent successfully")


def test_raw_data():
    """Test sending raw data"""
    print("\n" + "="*60)
    print("Test 4: Send Raw Data")
    print("="*60)
    
    url = f"{BASE_URL}/services/collector/raw"
    
    raw_data = "2025-10-25 10:30:00 INFO User logged in: test@example.com"
    
    print(f"Sending raw data: {raw_data}")
    
    response = requests.post(
        url, 
        headers={"Authorization": f"Splunk {TOKEN}"}, 
        data=raw_data
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    assert response.status_code == 200
    assert response.json()["code"] == 0
    print("✅ Raw data sent successfully")


def test_invalid_token():
    """Test invalid token"""
    print("\n" + "="*60)
    print("Test 5: Invalid Token")
    print("="*60)
    
    url = f"{BASE_URL}/services/collector/event"
    
    invalid_headers = {
        "Authorization": "Splunk invalid-token",
        "Content-Type": "application/json"
    }
    
    event_data = {"event": {"test": "data"}}
    
    response = requests.post(url, headers=invalid_headers, json=event_data)
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    assert response.status_code == 403
    assert response.json()["code"] == 3
    print("✅ Token verification working correctly")


def test_stats():
    """Test statistics endpoint"""
    print("\n" + "="*60)
    print("Test 6: Statistics")
    print("="*60)
    
    url = f"{BASE_URL}/stats"
    response = requests.get(url)
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    assert response.status_code == 200
    print("✅ Statistics retrieved successfully")


def test_github_audit_format():
    """Test GitHub audit log format"""
    print("\n" + "="*60)
    print("Test 7: GitHub Audit Log Format")
    print("="*60)
    
    url = f"{BASE_URL}/services/collector/event"
    
    # Simulate GitHub audit log format
    github_event = {
        "event": {
            "@timestamp": int(time.time() * 1000),
            "action": "repo.create",
            "actor": "octocat",
            "actor_location": {
                "country_code": "US"
            },
            "created_at": int(time.time() * 1000),
            "repo": "octocat/Hello-World",
            "org": "github"
        }
    }
    
    print(f"Sending GitHub format event: {json.dumps(github_event, indent=2)}")
    
    response = requests.post(url, headers=HEADERS, json=github_event)
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    assert response.status_code == 200
    assert response.json()["code"] == 0
    print("✅ GitHub format event sent successfully")


def main():
    """Run all tests"""
    print("\n")
    print("╔" + "="*58 + "╗")
    print("║" + " "*10 + "Splunk HEC Simulator Test Suite" + " "*16 + "║")
    print("╚" + "="*58 + "╝")
    
    tests = [
        test_health,
        test_single_event,
        test_multiple_events,
        test_raw_data,
        test_invalid_token,
        test_stats,
        test_github_audit_format
    ]
    
    passed = 0
    failed = 0
    
    for test_func in tests:
        try:
            test_func()
            passed += 1
            time.sleep(0.5)  # Brief delay for easier output viewing
        except AssertionError as e:
            print(f"❌ Test failed: {e}")
            failed += 1
        except Exception as e:
            print(f"❌ Test error: {e}")
            failed += 1
    
    # Summary
    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)
    print(f"Total: {len(tests)} tests")
    print(f"✅ Passed: {passed}")
    print(f"❌ Failed: {failed}")
    
    if failed == 0:
        print("\n🎉 All tests passed!")
    else:
        print(f"\n⚠️  {failed} test(s) failed")
    
    print("\nTip: Check audit_logs/ directory to confirm log files were saved")


if __name__ == '__main__':
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("\n❌ Connection failed!")
        print("Please make sure splunk_simulator.py is running:")
        print("  python splunk_simulator.py")
    except KeyboardInterrupt:
        print("\n\nTests interrupted")
