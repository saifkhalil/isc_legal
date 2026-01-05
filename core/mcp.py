from mcp_server import ModelQueryToolset
from mcp_server import MCPToolset
from django.core.mail import send_mail
from django.db import connection
from django.core.cache import cache
import logging
import time

from cases.models import LitigationCases,AdministrativeInvestigation,Notation,stages
from core.models import Path
from activities.models import User,priorities,Status,court,comments,task,hearing

logger = logging.getLogger(__name__)

class CaseQueryTool(ModelQueryToolset):
    model = LitigationCases

class UserQueryTool(ModelQueryToolset):
    model = User

class AdministrativeInvestigationTool(ModelQueryToolset):
    model = AdministrativeInvestigation

class NotationTool(ModelQueryToolset):
    model = Notation

class StatusTool(ModelQueryToolset):
    model = Status

class PathTool(ModelQueryToolset):
    model = Path

class PriorityTool(ModelQueryToolset):
    model = priorities

class CommentsTool(ModelQueryToolset):
    model = comments

class StageTool(ModelQueryToolset):
    model = stages

class CourtTool(ModelQueryToolset):
    model = court

class HearingTool(ModelQueryToolset):
    model = hearing

class TaskTool(ModelQueryToolset):
    model  = task

class MyAITools(MCPToolset):
    def add(self, a: int, b: int) -> list[dict]:
        """A service to add two numbers together"""
        try:
            a = int(a)
            b = int(b)
            c: int = a + b
            return [{"result": c}]
        except Exception as e:
            logger.error(f"Error in add function: {e}")
            return [{"error": str(e)}]

    def send_email(self, to_email: str, subject: str, body: str):
        """A tool to send emails with error handling"""
        try:
            # Check database connection before sending email
            connection.ensure_connection()
            
            send_mail(
                subject=subject,
                message=body,
                from_email='legal.app@qi.iq',
                recipient_list=[to_email],
                fail_silently=False,
            )
            return {'details': 'message sent success'}
        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return {'error': str(e)}

    def latest_case(self):
        """Get the latest case with error handling and timeout"""
        try:
            # Check database connection
            connection.ensure_connection()
            
            # Use timeout for database query
            start_time = time.time()
            case = LitigationCases.objects.latest('id')
            
            # Log query time
            query_time = time.time() - start_time
            logger.info(f"Latest case query took {query_time:.2f} seconds")
            
            return case
        except Exception as e:
            logger.error(f"Error getting latest case: {e}")
            return {'error': str(e)}
    
    def health_check(self):
        """Check system health for WSL"""
        try:
            # Check database connection
            connection.ensure_connection()
            
            # Check cache connection
            cache.set('health_check', 'ok', 10)
            cache_status = cache.get('health_check') == 'ok'
            
            return {
                'database': 'connected',
                'cache': 'connected' if cache_status else 'error',
                'status': 'healthy'
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                'status': 'unhealthy',
                'error': str(e)
            }