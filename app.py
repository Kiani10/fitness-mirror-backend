from flask import Flask, redirect
from config import Config
from models import db  # Import database instance
from flasgger import Swagger
from routes.user_routes import user_bp
from routes.fitness_routes import fitness_bp
from routes.analytics_routes import analytics_bp
from routes.history_routes import history_bp

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# Initialize MySQL Database
db.init_app(app)

# Initialize Swagger with `swagger.yml`
swagger = Swagger(app, template_file="docs/swagger.yml")

# Register blueprints
app.register_blueprint(user_bp, url_prefix="/user")
app.register_blueprint(fitness_bp, url_prefix="/fitness")
app.register_blueprint(analytics_bp)

app.register_blueprint(history_bp)
@app.route("/")
def home():
    return redirect("/apidocs/")

if __name__ == "__main__":
    app.run(debug=True)
