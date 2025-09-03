from flask import Flask, redirect
from flask_cors import CORS
from config import Config
from models import db  # Import database instance
from flasgger import Swagger
from routes.user_routes import user_bp
from routes.fitness_routes import fitness_bp
from routes.analytics_routes import analytics_bp
from routes.history_routes import history_bp
from routes.exercise_routes import exercise_bp
from routes.image_routes import image
import os  # <-- for directory handling

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# CORS configuration
CORS(app, resources={
    r"/*": {
        "origins": "*",
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["*"]
    }
})

# Ensure required directories exist
required_dirs = [
    os.path.abspath(os.path.join('assets', 'Content')),
    os.path.abspath(os.path.join('assets', 'files'))
]
for directory in required_dirs:
    os.makedirs(directory, exist_ok=True)

# Initialize MySQL Database
db.init_app(app)

# Swagger (optional)
# swagger = Swagger(app, template_file="docs/swagger.yml")

# Register blueprints
app.register_blueprint(user_bp, url_prefix="/user")
app.register_blueprint(image, url_prefix="/image")
app.register_blueprint(exercise_bp, url_prefix="/exercise")
app.register_blueprint(fitness_bp, url_prefix="/fitness")
app.register_blueprint(analytics_bp)
app.register_blueprint(history_bp)

@app.route("/")
def home():
    return redirect("/apidocs/")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
