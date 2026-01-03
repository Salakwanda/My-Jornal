from flask import Blueprint

trades_bp = Blueprint('trades', __name__, url_prefix='/trades', template_folder='templates')

from . import routes  # noqa: E402,F401
