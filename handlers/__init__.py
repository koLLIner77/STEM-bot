from .errors.error_handler import router as errors_router
from .users.test import router as test_router
from .users.help import router as help_router
from .users.start import router as start_router

# Tartib muhim: echo hamma matnni ushlaydi, shuning uchun oxirida turadi.
routers = [
    errors_router,
    start_router,
    help_router,
    test_router,
]

__all__ = ("routers",)
