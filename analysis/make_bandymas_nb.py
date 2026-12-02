"""Sugeneruoja analysis/bandymas.ipynb. Paleisti: ..\\.venv\\Scripts\\python.exe make_bandymas_nb.py"""
from pathlib import Path
import nbformat as nbf

nb = nbf.v4.new_notebook()
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []

C.append(md("""# Shooting Range V4: bandymo analizė

Šis notebook'as sujungia vieno `gun-capture.ps1` bandymo duomenis į vieną laiko juostą:

| Duomenys | Failas | Ką rodo |
|---|---|---|
| Ginklo paketai | `gun.pcapng` | šūviai, šoviniai, ginklo kryptis (kvaternionas, ~460 mėginių/s) |
| GPU | `gpu.csv` | vm2001 GPU ir NVENC (koduotojo) apkrova kas 1 s |
| Tinklas | `net.csv` | kiek vm2001 siunčia (= PBS vaizdo srautas į akinius) kas 1 s |
| Žymės | `markers.csv` | ką operatorius tuo metu darė |

**Kaip naudoti:** žemiau pakeiskite `BANDYMAS` ir meniu pasirinkite *Run → Run All Cells*."""))

C.append(code('BANDYMAS = "20261202-130415"     # aplankas data/gun/ viduje'))

C.append(md("## 1. Duomenų įkėlimas"))
C.append(code(r'''import sys, re, struct, csv, datetime as dt
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path("..").resolve()
sys.path.insert(0, str(ROOT / "tools"))
from pcap_tool import load, decode_status

D = ROOT / "ShootingRange" / "data" / "gun" / BANDYMAS
GUN_MAC = bytes.fromhex("44b176a8e97c")

pkts, markers = load(D)
T0 = markers[0][0] if markers else pkts[0]["ts"]          # capture_start, UTC ms
sec = lambda utc_ms: (utc_ms - T0) / 1000.0              # sekundės nuo įrašo pradžios

marks = pd.DataFrame(markers, columns=["utc_ms", "zyme"])
marks["utc_ms"] = marks["utc_ms"].astype("int64")
marks["t"] = sec(marks["utc_ms"])
marks["iki"] = marks["t"].shift(-1)
print(f"Paketų: {len(pkts)}   Žymių: {len(marks)}   Trukmė: {sec(pkts[-1]['ts']):.0f} s")
marks[["t", "zyme"]]'''))

C.append(code(r'''# --- Ginklo būsena (šoviniai, šūvių skaitiklis) ---
rows = []
for p in pkts:
    b = p["payload"]
    if p["proto"] == "UDP" and len(b) >= 75 and b[2:8] == GUN_MAC and b[8:14] != b"\xff" * 6 and b[15] == 0:
        s = decode_status(b)
        rows.append({"t": sec(p["ts"]), "soviniai": s["ammo"], "suviu_skaitiklis": s["shots_total"]})
status = pd.DataFrame(rows, columns=["t", "soviniai", "suviu_skaitiklis"])
shots = status[status["suviu_skaitiklis"].diff() > 0][["t", "soviniai", "suviu_skaitiklis"]].reset_index(drop=True)

# --- vm2001 GPU ir tinklas (laikas CSV failuose - VM vietinis; poslinkis iš net.csv antraštės) ---
net_raw = list(csv.reader(open(D / "net.csv", encoding="utf-8", errors="ignore")))
bias_min = int(re.search(r"\((-?\d+)\)", net_raw[0][0]).group(1))        # -120 = UTC+2
to_utc = lambda local: (local + dt.timedelta(minutes=bias_min)).replace(tzinfo=dt.timezone.utc).timestamp() * 1000

net = []
for r in net_raw[1:]:
    try:
        net.append({"t": sec(to_utc(dt.datetime.strptime(r[0], "%m/%d/%Y %H:%M:%S.%f"))),
                    "siunciama_Mbps": float(r[1]) * 8 / 1e6, "gaunama_Mbps": float(r[2]) * 8 / 1e6})
    except (ValueError, IndexError):
        pass
net = pd.DataFrame(net)

gpu = []
for r in list(csv.reader(open(D / "gpu.csv", encoding="utf-8")))[1:]:
    try:
        gpu.append({"t": sec(to_utc(dt.datetime.strptime(r[0].strip(), "%Y/%m/%d %H:%M:%S.%f"))),
                    "GPU_%": int(r[1].split()[0]), "NVENC_%": int(r[2].split()[0]), "temp_C": float(r[5])})
    except (ValueError, IndexError):
        pass
gpu = pd.DataFrame(gpu)
print(f"Šūvių: {len(shots)}   GPU eilučių: {len(gpu)}   Tinklo eilučių: {len(net)}")'''))

C.append(code(r'''# --- Ginklo judesio telemetrija ---
# Mėginys: 38 <įrenginio laikas, s> 0e.. 0f.. 10.. 11.. 12.. 13.. 32 w 33 x 34 y 35 z (float32 LE).
# 32..35 yra orientacijos kvaternionas (ilgis = 1). Mėginiai kas ~2 ms, keli viename pakete.
SPAT = re.compile(rb"\x38(.{4})\x0e(.{4})\x0f(.{4})\x10(.{4})\x11(.{4})\x12(.{4})\x13(.{4})\x32(.{4})\x33(.{4})\x34(.{4})\x35(.{4})", re.S)
q = []
for p in pkts:
    b = p["payload"]
    if p["proto"] != "UDP" or len(b) < 100 or b[2:8] != GUN_MAC or b[8:14] != b"\xff" * 6:
        continue
    first = SPAT.search(b, 16)
    if not first:
        continue
    grp = f"0x{b[first.start() - 1]:02x}"          # įrenginio ID prieš pirmą mėginį (0x2a, 0x1d, 0x10)
    for m in SPAT.finditer(b, 16):
        f = [struct.unpack("<f", m.group(i))[0] for i in range(1, 12)]
        w, x, y, z = f[7:11]
        n = (w * w + x * x + y * y + z * z) ** 0.5
        if 0.98 < n < 1.02:                      # atmetami netikri atitikmenys
            q.append({"t": sec(p["ts"]), "t_dev": f[0], "grupe": grp, "w": w / n, "x": x / n, "y": y / n, "z": z / n})
quat = pd.DataFrame(q, columns=["t", "t_dev", "grupe", "w", "x", "y", "z"])
quat = quat.sort_values(["grupe", "t_dev"]).drop_duplicates(["grupe", "t_dev"])

def euler(df, smooth=20):
    """Ginklo kryptis: posūkis (yaw), polinkis (pitch), pasvirimas (roll) laipsniais.
    Ašys nekalibruotos - svarbūs pokyčiai, ne absoliučios reikšmės. Išlyginta per ~smooth*2 ms."""
    df = df.sort_values("t_dev").copy()
    w, x, y, z = (df[c].to_numpy() for c in "wxyz")
    df["roll"] = np.degrees(np.unwrap(np.arctan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y))))
    df["pitch"] = np.degrees(np.arcsin(np.clip(2 * (w * y - z * x), -1, 1)))
    df["yaw"] = np.degrees(np.unwrap(np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))))
    for c in ("yaw", "pitch", "roll"):
        df[c] = df[c].rolling(smooth, min_periods=3, center=True).median()
    return df

print("Orientacijos mėginiai pagal įrenginio grupę:")
print(quat["grupe"].value_counts().to_string() if len(quat) else "nėra")'''))

C.append(md("""## 1a. Duomenų peržiūra: kas surinkta ir iš kur

Visi failai yra bandymo aplanke `ShootingRange/data/gun/<BANDYMAS>/`. Juos sukuria `Admin/gun-capture.ps1`, paleistas vm2001.
Žemiau pirmiausia yra visų šaltinių suvestinė, o po jos kiekvieno failo **žalios eilutės** (taip, kaip įrašyta) ir **išanalizuota lentelė** (kaip ją naudoja notebook'as)."""))
C.append(code(r'''pd.set_option("display.max_columns", 30); pd.set_option("display.width", 200)

def raw_lines(name, n=4):
    """Pirmos failo eilutės, kaip jos įrašytos diske."""
    with open(D / name, encoding="utf-8-sig", errors="replace") as f:
        return "".join(next(f, "") for _ in range(n))

gun_events_file = D / "gun_events.csv"
catalog = pd.DataFrame([
    ["markers.csv", "gun-capture.ps1 -Action mark (operatorius)", "pagal komandą", "utc_ms, note", len(marks)],
    ["gpu.csv", "nvidia-smi --query-gpu ... -lms 1000 (vm2001)", "1 s", "laikas (VM vietinis), GPU %, NVENC %, NVDEC %, atmintis, temp., dažnis, galia", len(gpu)],
    ["net.csv", "typeperf Network Interface Bytes Sent/Received/sec (vm2001)", "1 s", "laikas (VM vietinis), siunčiama B/s, gaunama B/s", len(net)],
    ["gun.pcapng", "pktmon: UDP 5005 + ginklo MAC (vm2001 tinklo plokštė)", "kiekvienas paketas", "dvejetainis: laikas UTC + Ethernet/IP/UDP paketas", len(pkts)],
    ["  → ginklo būsena", "gun.pcapng, 81/105 B paketai (decode_status)", "~17 Hz", "šoviniai, šūvių skaitiklis", len(status)],
    ["  → šūviai", "ginklo būsena: šūvių skaitiklis padidėjo", "pagal įvykį", "laikas, šoviniai", len(shots)],
    ["  → ginklo telemetrija", "gun.pcapng, 162–238 B paketai (kvaternionas)", "~460 mėg./s", "įrenginio laikas, w x y z", len(quat)],
    ["gun_events.csv", "tools/pcap_tool.py gunevents (savo kompiuteryje)", "pagal įvykį", "events.csv schema: shot, reload, gun_connected", sum(1 for _ in open(gun_events_file, encoding="utf-8")) - 1 if gun_events_file.exists() else 0],
    ["state-start.txt / state-stop.txt", "gun-capture.ps1 (UDP klausytojai, procesai, multicast)", "pradžioje ir pabaigoje", "tekstas", None],
], columns=["failas / lentelė", "kaip renkama (šaltinis)", "dažnis", "turinys", "eilučių"])
catalog'''))

C.append(md("### markers.csv: operatoriaus žymės"))
C.append(code(r'''print(raw_lines("markers.csv", 10))
marks'''))

C.append(md("### gpu.csv: vm2001 vaizdo plokštė (nvidia-smi)\n\nLaikas yra VM vietinis (UTC+2), notebook'as jį perskaičiuoja į sekundes nuo įrašo pradžios (`t`)."))
C.append(code(r'''print(raw_lines("gpu.csv"))
gpu.head()'''))

C.append(md("### net.csv: vm2001 tinklo srautas (typeperf)\n\n`siunciama_Mbps` iš esmės yra PICO Business Streaming vaizdo srautas į akinius (kitas srautas mažas)."))
C.append(code(r'''print(raw_lines("net.csv"))
net.head()'''))

C.append(md("### gun.pcapng: visi pagauti paketai\n\nDvejetainis failas (galima atidaryti ir Wireshark'e). Čia jis išskaidytas į lentelę: vienas paketas = viena eilutė."))
C.append(code(r'''packets = pd.DataFrame([{
    "t": round(sec(p["ts"]), 3), "iš": f'{p["src"]}:{p["sport"]}', "į": f'{p["dst"]}:{p["dport"]}',
    "baitai": len(p["payload"]), "turinys (pirmi 24 B, hex)": p["payload"][:24].hex(" ")} for p in pkts])
print("Paketai pagal srautą:")
display(packets.groupby(["iš", "į"]).agg(kiekis=("t", "size"), dydziai=("baitai", lambda s: sorted(set(s))[:6])))
packets.head(10)'''))

C.append(md("### Ginklo būsena ir šūviai (išgauta iš gun.pcapng)\n\nBūsenos paketas ateina ~17 kartų per sekundę. Šūvis = šūvių skaitiklis padidėjo."))
C.append(code(r'''display(status.head())
shots'''))

C.append(md("### Ginklo telemetrija (išgauta iš gun.pcapng)\n\n`t` yra paketo gavimo laikas, `t_dev` yra ginklo vidinis laikrodis (sekundės). `w x y z` yra orientacijos kvaternionas."))
C.append(code(r'''quat.head()'''))

C.append(md("### gun_events.csv: įvykiai bendru `events.csv` formatu\n\nSukuriamas komanda `python tools/pcap_tool.py gunevents <aplankas>`. Tuščių stulpelių (taikinys, pataikymas) iš ginklo paketų gauti negalima: jie bus pildomi iš kitų šaltinių."))
C.append(code(r'''if gun_events_file.exists():
    display(pd.read_csv(gun_events_file).head(10))
else:
    print("Nėra. Sukurti: python tools/pcap_tool.py gunevents", D)'''))

C.append(md("### state-start.txt: būsena įrašo pradžioje"))
C.append(code(r'''print((D / "state-start.txt").read_text(encoding="utf-8-sig", errors="replace"))'''))

C.append(md("""## 2. Santrauka pagal periodus

Kiekvienas periodas trunka nuo žymės iki kitos žymės."""))
C.append(code(r'''summary = []
for _, m in marks[marks["zyme"] != "capture_stop"].iterrows():
    t1 = m["iki"] if pd.notna(m["iki"]) else np.inf
    sel = lambda df: df[(df["t"] >= m["t"]) & (df["t"] < t1)]
    n, g, s = sel(net), sel(gpu), sel(shots)
    summary.append({
        "periodas": m["zyme"], "pradžia s": round(m["t"]), "trukmė s": None if t1 == np.inf else round(t1 - m["t"]),
        "šūviai": len(s), "PBS srautas Mbps": round(n["siunciama_Mbps"].mean(), 1) if len(n) else None,
        "GPU %": round(g["GPU_%"].mean()) if len(g) else None, "NVENC %": round(g["NVENC_%"].mean()) if len(g) else None,
        "GPU temp. max": g["temp_C"].max() if len(g) else None,
    })
pd.DataFrame(summary)'''))

C.append(md("""## 3. Laiko juosta

Visi grafikai turi bendrą laiko ašį (sekundės nuo įrašo pradžios). Spalvotos juostos yra operatoriaus žymės, raudonos linijos yra šūviai."""))
C.append(code(r'''fig, ax = plt.subplots(5, 1, figsize=(15, 13), sharex=True,
                       gridspec_kw={"height_ratios": [0.6, 1, 1, 1, 1.4]})
colors = plt.cm.Pastel1.colors
end = sec(pkts[-1]["ts"])

def bands(a, labels=False):
    for i, m in marks.iterrows():
        t1 = m["iki"] if pd.notna(m["iki"]) else end
        a.axvspan(m["t"], t1, color=colors[i % len(colors)], alpha=0.5, lw=0)
        if labels:
            a.text((m["t"] + t1) / 2, 0.5, m["zyme"], ha="center", va="center", fontsize=9,
                   rotation=0 if t1 - m["t"] > 15 else 90)
    for t in shots["t"]:
        a.axvline(t, color="red", lw=0.6, alpha=0.6)

bands(ax[0], labels=True); ax[0].set_yticks([]); ax[0].set_title(f"Bandymas {BANDYMAS}")

bands(ax[1])
if len(status):
    ax[1].step(status["t"], status["soviniai"], where="post", color="black")
ax[1].set_ylabel("Šoviniai\ndėtuvėje"); ax[1].set_ylim(0, 32)

bands(ax[2])
ax[2].plot(net["t"], net["siunciama_Mbps"], color="tab:blue")
ax[2].set_ylabel("PBS srautas\nį akinius, Mbps"); ax[2].set_ylim(0, max(net["siunciama_Mbps"].max() * 1.2, 1))

bands(ax[3])
ax[3].plot(gpu["t"], gpu["GPU_%"], label="GPU", color="tab:green")
ax[3].plot(gpu["t"], gpu["NVENC_%"], label="NVENC (koduotojas)", color="tab:orange")
ax[3].set_ylabel("Apkrova, %"); ax[3].set_ylim(0, 100); ax[3].legend(loc="upper left")

bands(ax[4])
main = quat["grupe"].value_counts().idxmax() if len(quat) else None
if main:
    e = euler(quat[quat["grupe"] == main])
    for c, col in (("yaw", "tab:purple"), ("pitch", "tab:brown"), ("roll", "tab:gray")):
        ax[4].plot(e["t"], e[c] - e[c].median(), lw=0.8, color=col, label=c)
ax[4].set_ylabel(f"Ginklo kryptis, °\n(įrenginys {main}, nuo vidurkio)"); ax[4].set_xlabel("Sekundės nuo įrašo pradžios")
ax[4].legend(loc="upper left")
plt.tight_layout(); plt.show()'''))

C.append(md("""## 4. Šūvių ritmas

Tarpas tarp gretimų šūvių. Trumpi tarpai (<300 ms) reiškia šūvius vienoje serijoje, ilgi reiškia pauzes tarp serijų."""))
C.append(code(r'''iv = shots["t"].diff().dropna() * 1000
fig, ax = plt.subplots(1, 2, figsize=(15, 4))
ax[0].bar(range(2, len(shots) + 1), iv, color=["tab:red" if v < 300 else "tab:gray" for v in iv])
ax[0].set_yscale("log"); ax[0].set_xlabel("Šūvio nr."); ax[0].set_ylabel("Tarpas iki ankstesnio, ms (log)")
ax[0].axhline(300, ls="--", color="k", lw=0.8)
short = iv[iv < 300]
ax[1].hist(short, bins=12, color="tab:red")
ax[1].set_xlabel("Tarpas serijoje, ms"); ax[1].set_ylabel("Kiekis")
ax[1].set_title(f"Serijoje: vid. {short.mean():.0f} ms, ~{1000 / short.mean():.1f} šūv./s" if len(short) else "Serijų nėra")
plt.tight_layout(); plt.show()
series = (iv >= 300).sum() + 1 if len(shots) else 0
print(f"Šūvių: {len(shots)}, serijų: {series}")'''))

C.append(md("""## 5. Priartinimas: pirmoji šūvių serija

Ginklo kryptis ±2 s aplink pirmąją seriją (0 = pirmas šūvis). Polinkio (pitch) šuolis aukštyn po šūvio būtų atatranka arba rankos judesys spaudžiant gaiduką.
Pastaba: šūvio metu ginklas siunčia kitokio tipo paketus, todėl telemetrijoje gali būti trumpų spragų."""))
C.append(code(r'''if len(shots) and main:
    t_c = shots["t"].iloc[0]
    e = euler(quat[(quat["grupe"] == main) & (quat["t"] > t_c - 2) & (quat["t"] < t_c + 2)], smooth=10)
    fig, ax = plt.subplots(figsize=(15, 4))
    for c, col in (("yaw", "tab:purple"), ("pitch", "tab:brown"), ("roll", "tab:gray")):
        ax.plot(e["t"] - t_c, e[c] - e[c].iloc[: max(len(e) // 4, 1)].median(), ".-", ms=2, lw=0.8, color=col, label=c)
    for t in shots["t"]:
        if abs(t - t_c) < 2:
            ax.axvline(t - t_c, color="red", lw=1)
    ax.set_xlabel("Sekundės nuo pirmo šūvio"); ax.set_ylabel("Kryptis, ° (nuo pradžios)"); ax.legend(); plt.show()'''))

C.append(md("""## 6. Ką matome (bandymas 20261202-130415)

- **Ginklas** siunčia duomenis tik prisijungęs: pirmos `5 suviai` ir `detuve` žymės liko be duomenų.
- **18 šūvių, 6 serijos po 3**, serijoje ~150–200 ms tarp šūvių. Šoviniai 30 → 12.
- **PBS srautas pastovus ~58 Mbps**, nepriklausomai nuo veiksmo (tikėtina, fiksuotas bitų srautas).
- **GPU ~30 %, NVENC ~21 %**: vm2001 turi didelę atsargą.
- Ginklo orientacija (kvaternionas) matosi: galima sekti, kur nukreiptas ginklas. Taikymo stabilumo ir atatrankos metrikoms dar reikia kalibruoti ašis ir patikrinti triukšmą (neapdoroti mėginiai šokinėja ~1° kas 2 ms).

**Ribos:** GPU ir tinklas matuojami kas 1 s, todėl trumpų šuolių nematyti. Telemetrijos grupių (`0x2a`, `0x1d`, `0x10`) prasmė dar nepatvirtinta (ginklas, dėtuvės?)."""))

nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, str(Path(__file__).with_name("bandymas.ipynb")))
print("ok")
