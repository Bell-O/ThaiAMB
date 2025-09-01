#!/usr/bin/env python3
"""
WSGI entry point for ThaiAMB application
Used for production deployment with Gunicorn
"""

import os
from app import create_app

# Get environment configuration
env = os.environ.get('FLASK_ENV', 'production')
app = create_app(env)

if __name__ == "__main__":
    app.run()
