#!/usr/bin/env python3
"""
Simple MCP Client to test session handling
Simulates the exact request that was hanging
"""
import requests
import json
import uuid
import time

class MCPClient:
    """Simple MCP client for testing"""
    
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.mcp_url = f"{base_url}/mcp/"
        self.session_id = str(uuid.uuid4())
        self.session = requests.Session()
        
    def test_hanging_request(self):
        """Test the exact request that was hanging"""
        print(f"Testing MCP request that was hanging...")
        print(f"Session ID: {self.session_id}")
        print(f"URL: {self.mcp_url}")
        
        headers = {
            'Mcp-Session-Id': self.session_id,
            'Accept': 'application/json, text/event-stream',
            'Content-Type': 'application/json',
            'User-Agent': 'MCP-Client/1.0'
        }
        
        print(f"Headers: {headers}")
        print("Making GET request...")
        
        try:
            start_time = time.time()
            response = self.session.get(
                self.mcp_url, 
                headers=headers, 
                timeout=60,  # 1 minute timeout
                stream=False  # Don't stream the response
            )
            end_time = time.time()
            
            print(f"✅ Request completed!")
            print(f"Status: {response.status_code}")
            print(f"Response time: {end_time - start_time:.2f} seconds")
            print(f"Response headers: {dict(response.headers)}")
            print(f"Response body: {response.text}")
            
            return response
            
        except requests.exceptions.Timeout:
            print("❌ Request timed out (this was the original issue)")
            return None
        except requests.exceptions.ConnectionError:
            print("❌ Connection error")
            return None
        except Exception as e:
            print(f"❌ Error: {e}")
            return None
    
    def test_tools_list(self):
        """Test tools/list request"""
        print("\nTesting tools/list request...")
        
        headers = {
            'Mcp-Session-Id': self.session_id,
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
        
        request_data = {
            'type': 'tools/list'
        }
        
        try:
            response = self.session.post(
                self.mcp_url,
                headers=headers,
                json=request_data,
                timeout=30
            )
            
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text}")
            return response
            
        except Exception as e:
            print(f"Error: {e}")
            return None
    
    def test_tool_call(self, tool_name, arguments=None):
        """Test tool call"""
        print(f"\nTesting tool call: {tool_name}")
        
        headers = {
            'Mcp-Session-Id': self.session_id,
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
        
        request_data = {
            'type': 'tools/call',
            'name': tool_name,
            'arguments': arguments or {}
        }
        
        try:
            response = self.session.post(
                self.mcp_url,
                headers=headers,
                json=request_data,
                timeout=30
            )
            
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text}")
            return response
            
        except Exception as e:
            print(f"Error: {e}")
            return None

def main():
    """Main test function"""
    print("MCP Client Test")
    print("=" * 50)
    
    client = MCPClient()
    
    # Test the hanging request
    response = client.test_hanging_request()
    
    if response and response.status_code == 200:
        print("\n✅ MCP session is working! Testing additional functionality...")
        
        # Test tools list
        client.test_tools_list()
        
        # Test tool calls
        client.test_tool_call('add', {'a': 5, 'b': 3})
        client.test_tool_call('health_check')
        
    else:
        print("\n❌ MCP session is not working properly")
        print("Check if Django server is running and MCP endpoint is configured")

if __name__ == "__main__":
    main()
