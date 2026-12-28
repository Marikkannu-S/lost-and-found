import os

class Config:
    SECRET_KEY = "campus_portal_secret_key"
    SQLALCHEMY_DATABASE_URI = "sqlite:///campus_portal.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
