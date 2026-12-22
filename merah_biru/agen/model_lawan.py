"""Opponent modeling: Q-Learning yang juga mengenali gaya lawan."""
from .q_learning import AgenML


class AgenModelLawan(AgenML):
    """
    Menghitung frekuensi raise tiap kursi selama satu meja, lalu menambahkan
    gaya rata-rata lawan yang masih bertahan ke state. Hanya memakai aksi
    publik, tidak pernah melihat kartu atau nama profil lawan.
    """
    MIN_AMATAN = 5

    def __init__(self, nama, **opsi):
        super().__init__(nama, **opsi)
        self.amatan = {}              # kursi -> [jumlah raise, jumlah aksi]

    def mulai_meja(self):
        self.amatan = {}

    def amati(self, kursi, aksi):
        data = self.amatan.setdefault(kursi, [0, 0])
        data[0] += aksi == 'raise'
        data[1] += 1

    def gaya_lawan(self, id_lawan):
        rasio = [r / n for r, n in (self.amatan.get(j, (0, 0)) for j in id_lawan)
                 if n >= self.MIN_AMATAN]
        if not rasio:
            return 'Asing'
        rata = sum(rasio) / len(rasio)
        return 'Pasif' if rata < 0.1 else 'Normal' if rata < 0.3 else 'Agresif'

    def dapatkan_state(self, *args, id_lawan=None):
        return f"{super().dapatkan_state(*args)}_{self.gaya_lawan(id_lawan or [])}"
