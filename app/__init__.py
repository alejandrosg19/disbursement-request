from config import app as application
from app.api.v1 import urls

if not application or not urls:
    raise Exception("application or urls not found")
