"""Red-Blue Card Tournament."""
import warnings

import matplotlib

# No chart windows: every chart is only saved as a PNG.
matplotlib.use('Agg')
warnings.filterwarnings('ignore', message='.*non-interactive.*')
