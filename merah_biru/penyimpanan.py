"""Memuat dan mencadangkan model."""
import os
import pickle
import shutil
from datetime import datetime

from .konfigurasi import *

class _Pembaca(pickle.Unpickler):
    """Model lama disimpan sebagai __main__.AgenML; arahkan ke lokasi baru."""

    def find_class(self, module, name):
        if name == 'AgenML' and module in ('__main__', 'simulasi_turnamen'):
            module = 'merah_biru.agen.q_learning'
        return super().find_class(module, name)


def muat_model(path=MODEL_AI_PATH):
    """Mengembalikan agen, atau None jika file tidak ada / versinya lama."""
    path = path_model(path)
    if not os.path.exists(path):
        print(f"⚠ File model tidak ditemukan: {path}")
        lama = os.path.join(AKAR_PROYEK, os.path.basename(path))
        if os.path.exists(lama):
            print(f"  Ada model di root proyek. Pindahkan ke: {path}")
        return None
    with open(path, 'rb') as f:
        agen = _Pembaca(f).load()
    if getattr(agen, 'versi', 1) != VERSI_MODEL:
        print(f"⚠ Model '{path}' dari versi lama (state & reward berbeda), "
              "tidak bisa dipakai. Latih ulang dari nol.")
        return None
    print(f"✓ Model AI dimuat dari: {path}")
    return agen


def cadangkan_model(path=MODEL_AI_PATH):
    """Menyalin model lama sebelum ditimpa."""
    path = path_model(path)
    if os.path.exists(path):
        cadangan = f"{path}.{datetime.now():%Y%m%d_%H%M%S}.bak"
        shutil.copy2(path, cadangan)
        print(f"✓ Model lama dicadangkan ke: {cadangan}")
