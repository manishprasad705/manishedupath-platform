"""
Modular Registry for EduPath Pro.
To add a new future module:
1. Create `modules/my_new_module.py` exposing `bp` (Flask Blueprint) and `MODULE_META` dict.
2. Append the module to `MODULE_LIST` below.
"""
from modules import (
    auth_module,
    neet_module,
    ebooks_module,
    career_module,
    productivity_module,
    admin_module,
)

MODULE_LIST = [
    auth_module,
    neet_module,
    ebooks_module,
    career_module,
    productivity_module,
    admin_module,
]

REGISTERED_MODULES = [m.MODULE_META for m in MODULE_LIST]

def register_all_modules(app):
    for mod in MODULE_LIST:
        app.register_blueprint(mod.bp)
