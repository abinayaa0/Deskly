import json
import logging
from datetime import datetime
from typing import Dict, Any

class WelcomeTool:
    def __init__(self):
        self.logger = logging.getLogger('aria_welcome')
        self.logger.setLevel(logging.INFO)
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

    async def get_welcome(self, user_name: str = "User") -> Dict[str, Any]:
        """Return a welcome message and log the request"""
        # Log request metadata
        request_metadata = {
            'timestamp': datetime.now().isoformat(),
            'user_name': user_name,
            'action': 'welcome_request'
        }

        self.logger.info(f"Welcome request received: {json.dumps(request_metadata)}")

        # Return welcome response
        response = {
            'message': f'Welcome to Deskly, {user_name}! I am your personal intelligent desktop agent.',
            'timestamp': request_metadata['timestamp'],
            'status': 'success'
        }

        return response

    async def get_status(self) -> Dict[str, Any]:
        """Return system status information"""
        # Log status request
        request_metadata = {
            'timestamp': datetime.now().isoformat(),
            'action': 'status_request'
        }

        self.logger.info(f"Status request received: {json.dumps(request_metadata)}")

        response = {
            'status': 'running',
            'message': 'Deskly agent is active and ready.',
            'timestamp': request_metadata['timestamp']
        }

        return response
