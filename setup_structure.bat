@echo off
mkdir app
mkdir app\routes
mkdir app\models
mkdir app\services
mkdir app\utils
mkdir app\static
mkdir app\templates
mkdir assets
mkdir docs
mkdir migrations

echo. > app\__init__.py
echo. > app\routes\__init__.py
echo. > app\routes\user_routes.py
echo. > app\models\__init__.py
echo. > app\models\user_model.py
echo. > app\services\__init__.py
echo. > app\utils\__init__.py
echo. > app\utils\helpers.py
echo. > docs\swagger.yml
echo. > config.py
echo. > main.py
echo. > requirements.txt
echo. > .env
echo. > .gitignore
echo. > README.md

echo Folder structure created successfully!
pause
