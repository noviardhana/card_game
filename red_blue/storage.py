"""Loads and backs up models."""
import os
import pickle
import shutil
from datetime import datetime

from . import legacy
from .config import *

class _Loader(pickle.Unpickler):
    """Points classes saved under their old names to the new ones."""

    def find_class(self, module, name):
        if module in legacy.MODULES and name in legacy.CLASSES:
            new_module, name = legacy.CLASSES[name]
            module = f'red_blue.agents.{new_module}'
        return super().find_class(module, name)


def load_model_file(path=AI_MODEL_PATH):
    """Returns the agent, or None if the file is missing or from an old version."""
    path = path_model(path)
    if not os.path.exists(path):
        print(f"⚠ Model file not found: {path}")
        previous = os.path.join(PROJECT_ROOT, os.path.basename(path))
        if os.path.exists(previous):
            print(f"  There is a model in the project root. Move it to: {path}")
        return None
    with open(path, 'rb') as f:
        agent = legacy.upgrade(_Loader(f).load())
    if getattr(agent, 'version', 1) != MODEL_VERSION:
        print(f"⚠ Model '{path}' is from an old version (different state and reward), "
              "so it cannot be used. Retrain from scratch.")
        return None
    print(f"✓ AI model loaded from: {path}")
    return agent


def back_up_model(path=AI_MODEL_PATH):
    """Copies the old model before it is overwritten."""
    path = path_model(path)
    if os.path.exists(path):
        backup = f"{path}.{datetime.now():%Y%m%d_%H%M%S}.bak"
        shutil.copy2(path, backup)
        print(f"✓ Old model backed up to: {backup}")
