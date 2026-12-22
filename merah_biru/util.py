"""Fungsi bantu umum."""
import argparse

def bulat_positif(teks):
    try:
        nilai = int(teks)
    except ValueError:
        nilai = 0
    if nilai <= 0:
        raise argparse.ArgumentTypeError("harus bilangan bulat positif")
    return nilai
