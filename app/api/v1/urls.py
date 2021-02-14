from config import api
from config import app
from .routes import routes as _routes

# Initialize all api routes.
for api_route, api_class in _routes.items():
    app.add_route(api_route, api_class)

api.register(app)
