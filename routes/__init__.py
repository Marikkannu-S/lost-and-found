from auth import auth
from routes.student import student
from routes.admin import admin
from routes.items import items
from routes.claims import claims
from routes.notifications import notification_bp
from routes.resources import resource_bp
from routes.skills import skill_bp


def register_blueprints(app):
    app.register_blueprint(auth)
    app.register_blueprint(student)
    app.register_blueprint(admin)
    app.register_blueprint(items)
    app.register_blueprint(claims)
    app.register_blueprint(notification_bp)
    app.register_blueprint(resource_bp)
    app.register_blueprint(skill_bp)

