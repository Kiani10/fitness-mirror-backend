from flask import Flask
from config import Config
from models import db  # Import database instance
from flasgger import Swagger

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# Initialize MySQL Database
db.init_app(app)

# Initialize Swagger with `swagger.yml`
swagger = Swagger(app, template_file="docs/swagger.yml")

# Register Blueprints (Routes)
from routes.user_routes import user_bp
app.register_blueprint(user_bp, url_prefix="/user")

if __name__ == "__main__":
    app.run(debug=True)
