"""
MCP Session Handler for Django
Handles MCP protocol sessions and prevents hanging requests
"""
import json
import uuid
import time
import logging
from django.http import JsonResponse, StreamingHttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from django.views import View
from django.core.cache import cache
from django.conf import settings

logger = logging.getLogger(__name__)

class MCPSessionManager:
    """Manages MCP sessions and prevents hanging requests"""
    
    def __init__(self):
        self.session_timeout = 300  # 5 minutes
        self.max_sessions = 100
        
    def create_session(self, session_id=None):
        """Create a new MCP session"""
        if not session_id:
            session_id = str(uuid.uuid4())
        
        session_data = {
            'id': session_id,
            'created_at': time.time(),
            'last_activity': time.time(),
            'status': 'active',
            'tools': [],
            'requests': []
        }
        
        # Store session in cache
        cache.set(f'mcp_session_{session_id}', session_data, self.session_timeout)
        logger.info(f"Created MCP session: {session_id}")
        return session_data
    
    def get_session(self, session_id):
        """Get existing MCP session"""
        session_data = cache.get(f'mcp_session_{session_id}')
        if session_data:
            # Update last activity
            session_data['last_activity'] = time.time()
            cache.set(f'mcp_session_{session_id}', session_data, self.session_timeout)
        return session_data
    
    def update_session(self, session_id, updates):
        """Update session data"""
        session_data = self.get_session(session_id)
        if session_data:
            session_data.update(updates)
            cache.set(f'mcp_session_{session_id}', session_data, self.session_timeout)
        return session_data
    
    def cleanup_sessions(self):
        """Clean up expired sessions"""
        # This would be called by a background task
        pass

# Global session manager
session_manager = MCPSessionManager()

class MCPSessionView(View):
    """Handle MCP session requests"""
    
    def get(self, request):
        """Handle GET requests to /mcp"""
        try:
            # Get session ID from header
            session_id = request.headers.get('Mcp-Session-Id')
            accept_header = request.headers.get('Accept', '')
            
            logger.info(f"MCP GET request - Session: {session_id}, Accept: {accept_header}")
            
            # Handle session
            if session_id:
                session_data = session_manager.get_session(session_id)
                if not session_data:
                    # Create new session
                    session_data = session_manager.create_session(session_id)
                    response_data = {
                        'status': 'new_session',
                        'session_id': session_id,
                        'message': 'New MCP session created',
                        'tools': session_data.get('tools', [])
                    }
                else:
                    # Existing session
                    response_data = {
                        'status': 'session_resumed',
                        'session_id': session_id,
                        'message': 'MCP session resumed',
                        'tools': session_data.get('tools', [])
                    }
            else:
                # No session ID provided
                response_data = {
                    'status': 'error',
                    'message': 'Mcp-Session-Id header required',
                    'tools': []
                }
            
            # Handle content type based on Accept header
            if 'text/event-stream' in accept_header:
                # Return Server-Sent Events
                return self._stream_response(response_data)
            else:
                # Return JSON response
                return JsonResponse(response_data)
                
        except Exception as e:
            logger.error(f"MCP GET error: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)
    
    def post(self, request):
        """Handle POST requests to /mcp"""
        try:
            session_id = request.headers.get('Mcp-Session-Id')
            logger.info(f"MCP POST request - Session: {session_id}")
            
            if not session_id:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Mcp-Session-Id header required'
                }, status=400)
            
            # Get or create session
            session_data = session_manager.get_session(session_id)
            if not session_data:
                session_data = session_manager.create_session(session_id)
            
            # Parse request body
            try:
                request_data = json.loads(request.body)
            except json.JSONDecodeError:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Invalid JSON in request body'
                }, status=400)
            
            # Process the request
            response_data = self._process_mcp_request(session_data, request_data)
            
            return JsonResponse(response_data)
            
        except Exception as e:
            logger.error(f"MCP POST error: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)
    
    def _stream_response(self, data):
        """Create a streaming response for Server-Sent Events"""
        def event_stream():
            yield f"data: {json.dumps(data)}\n\n"
            # Keep connection alive for a short time
            time.sleep(1)
            yield f"data: {json.dumps({'status': 'heartbeat'})}\n\n"
        
        response = StreamingHttpResponse(
            event_stream(),
            content_type='text/event-stream'
        )
        response['Cache-Control'] = 'no-cache'
        response['Connection'] = 'keep-alive'
        return response
    
    def _process_mcp_request(self, session_data, request_data):
        """Process MCP request and return response"""
        try:
            # Add request to session history
            session_data['requests'].append({
                'timestamp': time.time(),
                'data': request_data
            })
            
            # Process based on request type
            request_type = request_data.get('type', 'unknown')
            
            if request_type == 'tools/list':
                return self._handle_tools_list(session_data)
            elif request_type == 'tools/call':
                return self._handle_tool_call(session_data, request_data)
            else:
                return {
                    'status': 'success',
                    'message': f'Processed {request_type} request',
                    'data': request_data
                }
                
        except Exception as e:
            logger.error(f"Error processing MCP request: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }
    
    def _handle_tools_list(self, session_data):
        """Handle tools/list request"""
        tools = [
            {
                'name': 'add',
                'description': 'Add two numbers together',
                'inputSchema': {
                    'type': 'object',
                    'properties': {
                        'a': {'type': 'integer'},
                        'b': {'type': 'integer'}
                    }
                }
            },
            {
                'name': 'send_email',
                'description': 'Send an email',
                'inputSchema': {
                    'type': 'object',
                    'properties': {
                        'to_email': {'type': 'string'},
                        'subject': {'type': 'string'},
                        'body': {'type': 'string'}
                    }
                }
            },
            {
                'name': 'latest_case',
                'description': 'Get the latest case',
                'inputSchema': {
                    'type': 'object',
                    'properties': {}
                }
            },
            {
                'name': 'health_check',
                'description': 'Check system health',
                'inputSchema': {
                    'type': 'object',
                    'properties': {}
                }
            }
        ]
        
        session_data['tools'] = tools
        session_manager.update_session(session_data['id'], {'tools': tools})
        
        return {
            'status': 'success',
            'tools': tools
        }
    
    def _handle_tool_call(self, session_data, request_data):
        """Handle tools/call request"""
        tool_name = request_data.get('name')
        arguments = request_data.get('arguments', {})
        
        # Import MCP tools
        from .mcp import MyAITools
        
        try:
            mcp_tools = MyAITools()
            
            if hasattr(mcp_tools, tool_name):
                method = getattr(mcp_tools, tool_name)
                result = method(**arguments)
                
                return {
                    'status': 'success',
                    'result': result
                }
            else:
                return {
                    'status': 'error',
                    'message': f'Tool {tool_name} not found'
                }
                
        except Exception as e:
            logger.error(f"Error calling tool {tool_name}: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }

# Decorators for the view
mcp_session_view = method_decorator(csrf_exempt, name='dispatch')(MCPSessionView.as_view())
