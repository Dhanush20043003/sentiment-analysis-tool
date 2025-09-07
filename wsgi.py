import sys
import os

# Add your project directory to the Python path
path = '/home/yourusername/sentiment-analysis-tool'
if path not in sys.path:
    sys.path.append(path)

# Import your Flask app
from app import app as application

# Initialize database
with application.app_context():
    from app import db
    db.create_all()