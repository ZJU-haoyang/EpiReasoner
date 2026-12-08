"""Public product names and bundled model locations."""
from pathlib import Path

APP_NAME = 'EpiReasoner'
VISION_NAME = 'EpiVision'
BRAIN_NAME = 'EpiBrain'


def model_paths(project_root):
    model_root = Path(project_root) / 'model'
    return model_root / VISION_NAME / 'EpiVision.pt', model_root / BRAIN_NAME
