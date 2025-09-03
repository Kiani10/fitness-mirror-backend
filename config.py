import os
from dotenv import load_dotenv
import urllib

# Load environment variables
load_dotenv()

class Config:
    params = urllib.parse.quote_plus("DRIVER={ODBC Driver 17 for SQL Server};"
                                 "SERVER=DESKTOP-TUTDVJ9\SQLEXPRESS;"
                                 "DATABASE=GYM_APP;"
                                 "UID=waleed;"  # Add the username here
                                 "PWD=waleed;"  # Add the password here
                                 "Trusted_Connection=no;")  # Set Trusted_Connection to no

    SQLALCHEMY_DATABASE_URI = f"mssql+pyodbc:///?odbc_connect={params}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False


