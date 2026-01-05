#!/usr/bin/env python3
"""
Test script for MCP session protocol
Tests the specific headers and protocol that were causing hanging
"""
import requests
import json
import time
import uuid

def test_mcp_session():
    """Test MCP session with the specific headers that were causing issues"""
    base_url = "http://localhost:8000"
    mcp_url = f"{base_url}/mcp/"
    
    print("Testing MCP Session Protocol...")
    print(f"MCP URL: {mcp_url}")
    print()
    
    # Generate a session ID
    session_id = str(uuid.uuid4())
    print(f"Generated Session ID: {session_id}")
    print()
    
    # Test 1: GET request with MCP headers (the one that was hanging)
    print("1. Testing GET request with MCP headers...")
    headers = {
        'Mcp-Session-Id': session_id,
        'Accept': 'application/json, text/event-stream',
        'Content-Type': 'application/json'
    }
    
    try:
        print(f"   Headers: {headers}")
        response = requests.get(mcp_url, headers=headers, timeout=30)
        print(f"   Status: {response.status_code}")
        print(f"   Response time: {response.elapsed.total_seconds():.2f}s")
        print(f"   Response headers: {dict(response.headers)}")
        print(f"   Response body: {response.text[:200]}...")
        
        if response.status_code == 200:
            print("   ✅ GET request successful!")
        else:
            print(f"   ❌ GET request failed with status {response.status_code}")
            
    except requests.exceptions.Timeout:
        print("   ⚠️  GET request timed out (this was the original issue)")
    except requests.exceptions.ConnectionError:
        print("   ❌ Cannot connect to MCP endpoint")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print()
    
    # Test 2: POST request with tools/list
    print("2. Testing POST request with tools/list...")
    tools_list_request = {
        'type': 'tools/list',
        'session_id': session_id
    }
    
    try:
        response = requests.post(mcp_url, headers=headers, json=tools_list_request, timeout=30)
        print(f"   Status: {response.status_code}")
        print(f"   Response time: {response.elapsed.total_seconds():.2f}s")
        print(f"   Response: {response.text[:200]}...")
        
        if response.status_code == 200:
            print("   ✅ POST request successful!")
        else:
            print(f"   ❌ POST request failed with status {response.status_code}")
            
    except requests.exceptions.Timeout:
        print("   ⚠️  POST request timed out")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print()
    
    # Test 3: POST request with tool call
    print("3. Testing POST request with tool call...")
    tool_call_request = {
        'type': 'tools/call',
        'name': 'add',
        'arguments': {
            'a': 5,
            'b': 3
        }
    }
    
    try:
        response = requests.post(mcp_url, headers=headers, json=tool_call_request, timeout=30)
        print(f"   Status: {response.status_code}")
        print(f"   Response time: {response.elapsed.total_seconds():.2f}s")
        print(f"   Response: {response.text[:200]}...")
        
        if response.status_code == 200:
            print("   ✅ Tool call successful!")
        else:
            print(f"   ❌ Tool call failed with status {response.status_code}")
            
    except requests.exceptions.Timeout:
        print("   ⚠️  Tool call timed out")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print()
    
    # Test 4: Test with different Accept headers
    print("4. Testing with different Accept headers...")
    test_headers = [
        {'Accept': 'application/json'},
        {'Accept': 'text/event-stream'},
        {'Accept': '*/*'},
    ]
    
    for i, test_header in enumerate(test_headers, 1):
        test_headers_full = {**headers, **test_header}
        print(f"   Test 4.{i}: Accept = {test_header['Accept']}")
        
        try:
            response = requests.get(mcp_url, headers=test_headers_full, timeout=10)
            print(f"      Status: {response.status_code}")
            print(f"      Response time: {response.elapsed.total_seconds():.2f}s")
        except requests.exceptions.Timeout:
            print(f"      ⚠️  Timeout with Accept: {test_header['Accept']}")
        except Exception as e:
            print(f"      ❌ Error: {e}")
    
    print()
    print("="*60)
    print("MCP Session Test Complete!")
    print("="*60)

if __name__ == "__main__":
    test_mcp_session()
