from config import api
from config import app
from .routes import routes as _routes
from app.api.v2.routes import routes as routes_v2

# Initialize all api routes.
for api_route, api_class in _routes.items():
    if isinstance(api_class, dict):
        app.add_route(api_route, api_class['view'], suffix=api_class['suffix'])
    else:
        app.add_route(api_route, api_class)

for api_route, api_class in routes_v2.items():
    if isinstance(api_class, dict):
        app.add_route(api_route, api_class['view'], suffix=api_class['suffix'])
    else:
        app.add_route(api_route, api_class)

api.register(app)
