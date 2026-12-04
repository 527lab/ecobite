from .auth import bp as auth_bp
from .listings import bp as listings_bp
from .merchant import bp as merchant_bp
from .orders import bp as orders_bp
from .stats import bp as stats_bp

ALL_BLUEPRINTS = [auth_bp, listings_bp, orders_bp, merchant_bp, stats_bp]
