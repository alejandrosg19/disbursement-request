from app.core.common.exceptions import AppOrUrlsNotFound
from config import app as application
from app.api.v1 import urls

if not application or not urls:
    raise AppOrUrlsNotFound
