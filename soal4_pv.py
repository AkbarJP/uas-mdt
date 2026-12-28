"""UAS-MDT Soal 4. Jalankan: python soal4_pv.py (Python 3.9+, tanpa paket tambahan).
Keputusan diambil setelah konsumsi hari ini, sebelum cuaca esok diketahui.
Biaya dalam rupiah, energi dalam kWh. Simulasi mencakup 30 malam dan 30 siang.
"""
from random import Random
from statistics import mean, stdev
from math import sqrt
from fractions import Fraction as Q

C, B, H = range(3)
NAMA = ("Cerah", "Berawan", "Hujan")
P = ((.7, .2, .1), (.3, .4, .3), (.2, .3, .5))
PV = (400, 250, 100)
KAP, LANGKAH, BEBAN = 200, 50, 350
ISI = range(0, KAP + 1, LANGKAH)
STATE = [(b, w) for b in ISI for w in range(3)]
T, N, SEED = 30, 10000, 42
AWAL = (0, H)


def markov():
    """Hitung dua langkah dan selesaikan pi P = pi dengan eliminasi Gauss."""
    p = [[Q(str(x)) for x in row] for row in P]
    assert all(sum(row) == 1 for row in p)
    dua = sum(p[H][j] * p[j][C] for j in range(3))
    a = [[p[j][i] - int(i == j) for j in range(3)] + [Q(0)] for i in range(2)]
    a.append([Q(1)] * 4)
    for i in range(3):
        a[i] = [x / a[i][i] for x in a[i]]
        for j in range(3):
            if j != i:
                a[j] = [x - a[j][i]*y for x, y in zip(a[j], a[i])]
    pi = [row[-1] for row in a]
    assert all(sum(pi[i]*p[i][j] for i in range(3)) == pi[j] for j in range(3))
    return dua, pi, sum(pi[i]*PV[i] for i in range(3))


def transisi(b, u, j):
    """j adalah cuaca esok. Keluaran: isi akhir, biaya, PLN siang, PV terbuang."""
    assert u in ISI and b + u <= KAP
    net = b + u + PV[j] - BEBAN
    beli, buang = max(0, -net), max(0, net - KAP)
    akhir = min(KAP, max(0, net))
    assert b + u + PV[j] + beli == BEBAN + akhir + buang
    return akhir, 1000*u + 1600*beli, beli, buang


def staf(b, w):
    return KAP - b if w == H else 0


def bellman(hari, aturan=None):
    """Indeks t menyatakan sisa hari. Jika aturan diberikan, evaluasi tanpa optimasi."""
    nilai = [{s: 0.0 for s in STATE}]
    aksi = [{}]
    for t in range(1, hari+1):
        v, a = {}, {}
        for b, w in STATE:
            opsi = range(0, KAP-b+1, LANGKAH) if aturan is None else [aturan(b, w)]
            kandidat = []
            for u in opsi:
                total = 0.0
                for j, peluang in enumerate(P[w]):
                    akhir, biaya, _, _ = transisi(b, u, j)
                    total += peluang * (biaya + nilai[t-1][akhir, j])
                kandidat.append((total, u))
            v[b, w], a[b, w] = min(kandidat)
        nilai.append(v)
        aksi.append(a)
    return nilai, aksi


def simulasi(aksi, n=N, seed=SEED):
    """Satu undian cuaca per hari dipakai bersama oleh kedua kebijakan."""
    rng = Random(seed)
    hasil = []
    for _ in range(n):
        b0, w = AWAL
        isi = [b0, b0]
        biaya, beli, buang = [0, 0], [0, 0], [0, 0]
        for t in range(T, 0, -1):
            tindakan = (staf(isi[0], w), aksi[t][isi[1], w])
            j = rng.choices(range(3), weights=P[w])[0]
            for k, u in enumerate(tindakan):
                isi[k], c, d, r = transisi(isi[k], u, j)
                biaya[k] += c
                beli[k] += d
                buang[k] += r
            w = j
        hasil.append((*biaya, *beli, *buang, biaya[0]-biaya[1]))
    kolom = list(zip(*hasil))
    rata = list(map(mean, kolom))
    galat = 1.96*stdev(kolom[-1])/sqrt(n)
    return rata, (rata[-1]-galat, rata[-1]+galat)


if __name__ == "__main__":
    dua, pi, pv = markov()
    print("Peluang dua hari:", float(dua), "pi:", [str(x) for x in pi], "PV:", float(pv))
    v, aksi = bellman(T)
    vs, _ = bellman(T, staf)
    print("Jumlah state:", len(STATE))
    for t in (1, T):
        print("Sisa hari:", t, "aksi untuk isi", list(ISI))
        for w in range(3):
            print(NAMA[w], [aksi[t][b, w] for b in ISI])
    print("Ekspektasi model staf dan DP:", vs[T][AWAL], v[T][AWAL])
    print("N, seed:", N, SEED)
    rata, ci = simulasi(aksi)
    for k, nama in enumerate(("Biaya (Rp)", "PLN siang (kWh)", "PV terbuang (kWh)")):
        print(nama, "staf dan DP:", *rata[2*k:2*k+2])
    print("Penghematan (Rp):", rata[-1], "persen:", 100*rata[-1]/rata[0])
    print("Interval kepercayaan 95% selisih (Rp):", ci)
