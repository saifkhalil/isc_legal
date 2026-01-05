#!/usr/bin/env python3
"""
Test script to verify MCP endpoint is working
"""
import requests
import time
import sys

def test_mcp_endpoint():
    """Test the MCP endpoint with timeout handling"""
    base_url = "http://localhost:8000"
    mcp_url = f"{base_url}/mcp/"
    health_url = f"{base_url}/mcp/health_check"
    
    print("Testing MCP endpoint...")
    print(f"Base URL: {base_url}")
    print(f"MCP URL: {mcp_url}")
    print(f"Health URL: {health_url}")
    print()
    
    # Wait a bit for server to start
    print("Waiting 10 seconds for server to start...")
    time.sleep(10)
    
    try:
        # Test basic connectivity
        print("1. Testing basic connectivity...")
        response = requests.get(base_url, timeout=30)
        print(f"   Status: {response.status_code}")
        print(f"   Response time: {response.elapsed.total_seconds():.2f}s")
        
        # Test MCP endpoint
        print("\n2. Testing MCP endpoint...")
        try:
            response = requests.get(mcp_url, timeout=60)
            print(f"   Status: {response.status_code}")
            print(f"   Response time: {response.elapsed.total_seconds():.2f}s")
            if response.status_code == 200:
                print("   ✅ MCP endpoint is working!")
            else:
                print(f"   ❌ MCP endpoint returned status {response.status_code}")
        except requests.exceptions.Timeout:
            print("   ⚠️  MCP endpoint timed out (this is the issue we're fixing)")
        except requests.exceptions.ConnectionError:
            print("   ❌ Cannot connect to MCP endpoint")
        
        # Test health check if available
        print("\n3. Testing health check...")
        try:
            response = requests.get(health_url, timeout=30)
            print(f"   Status: {response.status_code}")
            print(f"   Response time: {response.elapsed.total_seconds():.2f}s")
            if response.status_code == 200:
                print("   ✅ Health check is working!")
                print(f"   Response: {response.text[:200]}...")
            else:
                print(f"   ❌ Health check returned status {response.status_code}")
        except requests.exceptions.Timeout:
            print("   ⚠️  Health check timed out")
        except requests.exceptions.ConnectionError:
            print("   ❌ Cannot connect to health check")
            
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server. Make sure Django is running on localhost:8000")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
    
    print("\n" + "="*50)
    print("MCP endpoint test completed!")
    return True

if __name__ == "__main__":
    test_mcp_endpoint()
