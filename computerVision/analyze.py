"""Vieno bandymo sujungimas ir analizė: ginklo paketai + V4 tracking + VM vaizdas + akinių vaizdas.

Naudojimas (iš computerVision aplanko):
  python analyze.py <bandymas> [--hmd <akiniu.mp4>] [--tracking <V4.csv>]
  pvz.: python analyze.py 20261202-151919

Jei --hmd / --tracking nenurodyti, randami automatiškai pagal laiką
(data/video/akiniai/*.mp4 ir data/sr_tracking/*_HK416.csv).
Kadrų signalai (signals.py) suskaičiuojami, jei jų dar nėra.

Rezultatai: out/<bandymas>/
  timeline.csv   visi įvykiai viena UTC laiko ašimi (V4 šūviai, ginklo paketai, žybsniai VM ir akiniuose)
  summary.md     pagrindiniai skaičiai
  timeline.png, latency.png
"""
import argparse
import datetime as dt
import re
import struct
import sys
from pathlib import Path

import numpy as np
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "ShootingRange" / "data"
UTC = dt.timezone.utc

# Žybsnio aptikimo parametrai (žr. README.md)
FLASH_WIN_S = 0.5     # slenkančios medianos langas
FLASH_THR = {"vm": 8.0, "hmd": 12.0}   # warm šuolis virš medianos bent viename 4x4 langelyje
MATCH_TOL_MS = 20     # žybsnis laikomas V4 šūviu, jei atstumas iki šūvio pradžios <= 20 ms
FREEZE_MOTION = 0.001 # kadras laikomas identišku ankstesniam


# ---------- laikas ----------
def utc_ms(d: dt.datetime) -> float:
    return d.timestamp() * 1000.0


def fmt_utc(ms: float) -> str:
    return dt.datetime.fromtimestamp(ms / 1000, UTC).strftime("%H:%M:%S.%f")[:-3]


def mp4_times(path: Path):
    """(pradžia_utc_ms, trukmė_s) iš MP4 mvhd. creation_time = įrašo pabaiga (PICO), sekundžių tikslumu."""
    with open(path, "rb") as f:
        f.seek(0, 2)
        end = f.tell()
        pos = 0
        while pos < end:
            f.seek(pos)
            size, typ = struct.unpack(">I4s", f.read(8))
            hdr = 8
            if size == 1:
                size = struct.unpack(">Q", f.read(8))[0]
                hdr = 16
            if typ == b"moov":
                p, mend = pos + hdr, pos + size
                while p < mend:
                    f.seek(p)
                    s2, t2 = struct.unpack(">I4s", f.read(8))
                    if t2 == b"mvhd":
                        v = f.read(1)[0]
                        f.read(3)
                        if v == 1:
                            c, _, ts, du = struct.unpack(">QQIQ", f.read(28))
                        else:
                            c, _, ts, du = struct.unpack(">IIII", f.read(16))
                        created = dt.datetime(1904, 1, 1, tzinfo=UTC) + dt.timedelta(seconds=c)
                        dur = du / ts
                        return utc_ms(created) - dur * 1000, dur
                    p += s2
            pos += size
    raise ValueError(f"mvhd nerastas: {path}")


def read_text(path: Path) -> str:
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    return raw.decode("utf-8", errors="ignore")


def vm_video_start(folder: Path) -> tuple[float, str]:
    """Pirmo VM kadro UTC ms: gdigrab 'start:' iš ffmpeg log'o (sienos laikrodis), kitaip video_vm_start_utc.txt."""
    log = folder / "ffmpeg_vm.log"
    if log.exists():
        m = re.search(r"Input #0, gdigrab.*?start:\s*([\d.]+)", read_text(log), re.S)
        if m:
            return float(m.group(1)) * 1000, "gdigrab start (ffmpeg_vm.log)"
    return float((folder / "video_vm_start_utc.txt").read_text().strip()), "video_vm_start_utc.txt (apytiksliai)"


def vm_tz_hours(folder: Path, capture_start_ms: float) -> int:
    """VM laiko juosta (val.) iš gpu.csv pirmos eilutės (VM vietinis laikas) ir capture_start (UTC)."""
    gpu = pd.read_csv(folder / "gpu.csv", skipinitialspace=True)
    local = dt.datetime.strptime(gpu.iloc[0, 0].strip(), "%Y/%m/%d %H:%M:%S.%f").replace(tzinfo=UTC)
    return round((utc_ms(local) - capture_start_ms) / 3_600_000)


# ---------- signalai ir įvykiai ----------
def ensure_signals(video: Path, out: Path) -> pd.DataFrame:
    if not out.exists():
        from signals import frame_signals
        print(f"Skaičiuojami kadrų signalai: {video.name}")
        frame_signals(video, out)
    return pd.read_csv(out)


def flashes(sig: pd.DataFrame, fps: float, thr: float) -> pd.DataFrame:
    """Žybsniai = vieno kadro „šiltumo“ šuoliai virš slenkančios medianos (bent viename 4x4 langelyje)."""
    c = sig[[f"warm_c{i:02d}" for i in range(16)]].to_numpy()
    win = max(3, int(fps * FLASH_WIN_S) | 1)
    med = pd.DataFrame(c).rolling(win, center=True, min_periods=1).median().to_numpy()
    s = (c - med).max(axis=1)
    i = np.arange(1, len(s) - 1)
    pk = i[(s[i] >= thr) & (s[i] >= s[i - 1]) & (s[i] > s[i + 1])]
    return pd.DataFrame({"frame": pk, "t_ms": sig["t_ms"].to_numpy()[pk], "score": s[pk]})


def nearest(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Kiekvienam a: (artimiausias b) - a."""
    b = np.sort(b)
    j = np.clip(np.searchsorted(b, a), 1, len(b) - 1)
    lo, hi = b[j - 1] - a, b[j] - a
    return np.where(np.abs(lo) <= np.abs(hi), lo, hi)


def best_offset(events: np.ndarray, ref: np.ndarray, lo: float, hi: float, step=1.0, tol=MATCH_TOL_MS):
    """Poslinkis o, kuriam daugiausia events+o patenka per tol nuo ref. Grąžina (o, sutapimų sk.)."""
    best = (0, 0.0, lo)          # (sutapimai, -sum|d|, o)
    for o in np.arange(lo, hi, step):
        d = nearest(events + o, ref)
        ok = np.abs(d) <= tol
        cand = (int(ok.sum()), -float(np.abs(d[ok]).sum()), o)
        if cand[:2] > best[:2]:
            best = cand
    # patikslinti mediana: d = ref - (events + o), todėl o += mediana(d)
    d = nearest(events + best[2], ref)
    ok = np.abs(d) <= tol
    return best[2] + (np.median(d[ok]) if ok.any() else 0.0), best[0]


def bursts(x: np.ndarray, gap_ms=400) -> list[np.ndarray]:
    """Įvykių serijos: nauja serija, kai tarpas > gap_ms."""
    if len(x) == 0:
        return []
    cut = np.where(np.diff(x) > gap_ms)[0] + 1
    return np.split(x, cut)


def pair_bursts(pkts: np.ndarray, fires: np.ndarray):
    """Ginklo paketus ir V4 šūvius poruoja serijomis pagal eilės numerį serijoje.
    Grąžina [(paketas, v4_suvis, eil_nr_serijoje)], nesutapusių serijų skaičių."""
    pb, fb = bursts(pkts), bursts(fires)
    fstarts = np.array([b[0] for b in fb])
    pairs, mismatch = [], 0
    for b in pb:
        j = int(np.argmin(np.abs(fstarts - b[0])))
        f = fb[j]
        if abs(f[0] - b[0]) > 1000:
            mismatch += 1
            continue
        if len(f) != len(b):
            mismatch += 1
        for k in range(min(len(b), len(f))):
            pairs.append((b[k], f[k], k + 1))
    return pairs, mismatch


def frame_stats(sig: pd.DataFrame) -> dict:
    t = sig["t_ms"].to_numpy()
    dtm = np.diff(t)
    mo = sig["motion"].to_numpy()[1:]
    same = mo < FREEZE_MOTION          # identiškas (dekoduotas taip pat: koduotojas praleido kadrą)
    near = mo < 0.05                   # beveik identiškas (gali būti ir labai ramus vaizdas)
    runs, cur = [], 0
    for f in same:
        cur = cur + 1 if f else 0
        if cur:
            runs.append(cur)
    return {
        "kadrai": len(sig),
        "trukme_s": round((t[-1] - t[0]) / 1000, 1),
        "fps": round(1000 / np.median(dtm), 2),
        "identiski_proc": round(100 * same.mean(), 2),
        "beveik_proc": round(100 * near.mean(), 2),
        "ilgiausias_sustingimas_kadru": int(max(runs) if runs else 0),
    }


# ---------- pagrindas ----------
def find_tracking(capture_start, capture_stop, tz_h) -> Path | None:
    best = None
    for p in sorted((DATA / "sr_tracking").glob("*_HK416.csv")):
        m = re.match(r"(\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d)", p.name)
        start = utc_ms(dt.datetime.strptime(m.group(1), "%Y-%m-%d_%H-%M-%S").replace(tzinfo=UTC)) - tz_h * 3_600_000
        if capture_start - 60_000 <= start <= capture_stop:
            best = p
    return best


def find_hmd(capture_start, capture_stop) -> Path | None:
    for p in sorted((DATA / "video" / "akiniai").glob("*.mp4")):
        s, d = mp4_times(p)
        if s < capture_stop and s + d * 1000 > capture_start and d > 10:
            return p
    return None


def build_session(bandymas: str, hmd: Path | None = None, tracking: Path | None = None, verbose=True):
    """Sujungia vieną bandymą. Rašo out/<bandymas>/ failus ir grąžina SimpleNamespace su visais duomenimis:
    cap0 (ginklo įrašo pradžia, UTC ms), shots, fire_utc, trk_path, trk_to_utc (V4 'time (s)'*1000 + trk_to_utc = UTC ms),
    vm, vm0, vmf, hmd, hmd_path, h0_aligned, hmf, timeline, lat, notes, OUT."""
    from types import SimpleNamespace
    a = SimpleNamespace(bandymas=bandymas, hmd=hmd, tracking=tracking)
    G = DATA / "gun" / a.bandymas
    OUT = HERE / "out" / a.bandymas
    OUT.mkdir(parents=True, exist_ok=True)
    notes = []

    # 1. Ginklo įvykiai ir žymės (VM laikrodis)
    if not (G / "gun_events.csv").exists():
        raise SystemExit(f"Nėra {G/'gun_events.csv'}: python tools/pcap_tool.py gunevents {G}")
    ge = pd.read_csv(G / "gun_events.csv")
    mk = pd.read_csv(G / "markers.csv", encoding="utf-8-sig")
    cap0 = float(mk.loc[mk.note == "capture_start", "utc_ms"].iloc[0])
    cap1 = float(mk.loc[mk.note == "capture_stop", "utc_ms"].iloc[-1]) if (mk.note == "capture_stop").any() else ge.t_utc_ms.max()
    shots = ge.loc[ge.event_type == "shot", "t_utc_ms"].to_numpy(float)
    tz_h = vm_tz_hours(G, cap0)

    # 2. V4 tracking: šaudymo pradžios (Unity laikas -> UTC)
    trk = a.tracking or find_tracking(cap0, cap1, tz_h)
    fire_t = None
    if trk:
        tr = pd.read_csv(trk, sep=";", usecols=[1, 4])
        tr.columns = ["t", "firing"]
        f = tr["firing"].to_numpy()
        t = tr["t"].to_numpy() * 1000
        fire_t = t[1:][(f[1:] > 0) & (f[:-1] == 0)]
        m = re.match(r"(\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d)", trk.name)
        name_utc = utc_ms(dt.datetime.strptime(m.group(1), "%Y-%m-%d_%H-%M-%S").replace(tzinfo=UTC)) - tz_h * 3_600_000
        trk_base = name_utc - t[0]          # apytiksliai (sekundžių tikslumu), patikslinama pagal VM žybsnius
    else:
        notes.append("V4 tracking failas nerastas.")

    # 3. VM vaizdas
    vm_video = G / "video_vm.mp4" if (G / "video_vm.mp4").exists() else G / "video_vm.mkv"
    vm = vmf = None
    if vm_video.exists():
        vm0, vm0_src = vm_video_start(G)
        vm = ensure_signals(vm_video, OUT / "vm_signals.csv")
        vm_fps = 1000 / np.median(np.diff(vm.t_ms))
        vmf = flashes(vm, vm_fps, FLASH_THR["vm"])
        vmf["utc_ms"] = vm0 + vmf.t_ms
    else:
        notes.append("VM video nerastas.")

    # 4. V4 laikas -> UTC pagal VM žybsnius (abu iš to paties žaidimo, VM laikrodis)
    fire_utc = trk_to_utc = None
    if fire_t is not None:
        if vmf is not None and len(vmf):
            off, n = best_offset(fire_t + trk_base, vmf.utc_ms.to_numpy(), -2000, 2000)
            trk_to_utc = trk_base + off
            fire_utc = fire_t + trk_to_utc
            notes.append(f"V4 tracking laikas sulygiuotas pagal VM žybsnius: {n} sutapimų, poslinkis nuo failo pavadinimo {off:+.0f} ms.")
        else:
            trk_to_utc = trk_base
            fire_utc = fire_t + trk_base
            notes.append("V4 tracking laikas tik pagal failo pavadinimą (±1 s).")

    # 5. Akinių vaizdas
    hmd_path = a.hmd or find_hmd(cap0, cap1)
    hmd = hmf = None
    if hmd_path:
        h0, hdur = mp4_times(hmd_path)
        hmd = ensure_signals(hmd_path, OUT / "hmd_signals.csv")
        hmf = flashes(hmd, 1000 / np.median(np.diff(hmd.t_ms)), FLASH_THR["hmd"])
        ref = fire_utc if fire_utc is not None else shots
        hoff, hn = best_offset(hmf.t_ms.to_numpy() + h0, ref, -3000, 3000, step=2)
        hmf["utc_ms"] = hmf.t_ms + h0 + hoff
        notes.append(f"Akinių įrašas sulygiuotas pagal žybsnius: {hn} sutapimų; poslinkis nuo MP4 laiko {hoff:+.0f} ms "
                     "(= akinių laikrodžio paklaida + transliacijos ir įrašymo vėlinimas; atskirti negalima).")
    else:
        notes.append("Akinių įrašas nerastas.")

    # 6. Bendra laiko juosta
    rows = [("ginklo_paketas_suvis", x, None) for x in shots]
    rows += [(r.event_type, r.t_utc_ms, None) for r in ge[ge.event_type != "shot"].itertuples()]
    if fire_utc is not None:
        rows += [("v4_suvis", x, None) for x in fire_utc]
    if vmf is not None:
        rows += [("zybsnis_vm", r.utc_ms, round(r.score, 1)) for r in vmf.itertuples()]
    if hmf is not None:
        rows += [("zybsnis_akiniai", r.utc_ms, round(r.score, 1)) for r in hmf.itertuples()]
    tl = pd.DataFrame(rows, columns=["ivykis", "utc_ms", "zybsnio_stiprumas"]).sort_values("utc_ms")
    tl["t_s"] = ((tl.utc_ms - cap0) / 1000).round(3)
    tl["utc"] = tl.utc_ms.map(fmt_utc)
    tl.to_csv(OUT / "timeline.csv", index=False, columns=["t_s", "utc", "utc_ms", "ivykis", "zybsnio_stiprumas"])

    # 7. Vėlinimai
    lat = {}
    if fire_utc is not None:
        pairs, mism = pair_bursts(shots, fire_utc)
        pp = np.array(pairs)
        d = pp[:, 0] - pp[:, 1]                 # paketas - V4 šūvis
        first = pp[:, 2] == 1
        lat["paketas_po_v4_suvio_ms"] = d
        lat["paketas_po_v4_pirmas_serijoje"] = d[first]
        lat["paketas_po_v4_kiti_serijoje"] = d[~first]
        lat["serijos"] = (len(bursts(shots)), len(bursts(fire_utc)), mism)
        pd.DataFrame({"paketas_utc": [fmt_utc(x) for x in pp[:, 0]], "v4_suvis_utc": [fmt_utc(x) for x in pp[:, 1]],
                      "eil_nr_serijoje": pp[:, 2].astype(int), "paketas_po_v4_ms": d.round(1)}
                     ).to_csv(OUT / "suviu_poros.csv", index=False)
        if vmf is not None:
            dv = nearest(vmf.utc_ms.to_numpy(), fire_utc)
            ok = np.abs(dv) <= MATCH_TOL_MS
            lat["zybsnis_vm_po_v4_ms"] = -dv[ok]
            lat["vm_zybsniu_aptikta"] = (int(ok.sum()), len(fire_utc))
        if hmf is not None:
            dh = nearest(hmf.utc_ms.to_numpy(), fire_utc)
            ok = np.abs(dh) <= MATCH_TOL_MS * 2
            lat["zybsnis_akiniai_po_v4_ms"] = -dh[ok]
            lat["akiniu_zybsniu_aptikta"] = (int(ok.sum()), len(fire_utc))

    st = lambda x: f"mediana {np.median(x):.0f}, p10 {np.percentile(x,10):.0f}, p90 {np.percentile(x,90):.0f}, sd {np.std(x):.0f} (n={len(x)})"
    md = [f"# Bandymas {a.bandymas}", "",
          f"- Ginklo įrašas: {fmt_utc(cap0)}–{fmt_utc(cap1)} UTC (VM laiko juosta UTC{tz_h:+d})",
          f"- Ginklo paketai: {len(shots)} šūviai, įvykiai {ge.event_type.value_counts().to_dict()}",
          f"- V4 tracking: {trk.name if trk else '-'}" + (f", {len(fire_t)} šūvių pradžios" if fire_t is not None else ""),
          f"- VM video: {vm_video.name if vm is not None else '-'}" + (f", pirmas kadras {fmt_utc(vm0)} UTC ({vm0_src})" if vm is not None else ""),
          f"- Akinių video: {hmd_path.name if hmd_path else '-'}" + (f", MP4 laikas {fmt_utc(h0)} UTC + {hdur:.1f} s" if hmd_path else ""),
          "", "## Sulygiavimas", ""] + [f"- {n}" for n in notes]
    md += ["", "## Kadrai", "", "| Įrašas | Kadrai | Trukmė s | fps | Identiški % | Beveik identiški % | Ilgiausias sustingimas (kadrai) |", "|---|---|---|---|---|---|---|"]
    for nm, sg in (("VM", vm), ("Akiniai", hmd)):
        if sg is not None:
            s = frame_stats(sg)
            md.append(f"| {nm} | {s['kadrai']} | {s['trukme_s']} | {s['fps']} | {s['identiski_proc']} | {s['beveik_proc']} | {s['ilgiausias_sustingimas_kadru']} |")
    md += ["", "## Vėlinimai (ms, teigiamas = vėliau už V4 šūvį)", ""]
    labels = {
        "paketas_po_v4_suvio_ms": "Ginklo „shot“ paketas po V4 šūvio (visi)",
        "paketas_po_v4_pirmas_serijoje": "… pirmas serijos šūvis",
        "paketas_po_v4_kiti_serijoje": "… kiti serijos šūviai",
        "zybsnis_vm_po_v4_ms": "Žybsnis VM vaizde po V4 šūvio",
        "zybsnis_akiniai_po_v4_ms": "Žybsnis akiniuose po V4 šūvio (tik sklaida; vidurkis = 0 dėl sulygiavimo)",
    }
    for k, lab in labels.items():
        if k in lat and len(lat[k]):
            md.append(f"- **{lab}:** {st(lat[k])}")
    if "serijos" in lat:
        md.append(f"- Serijos: ginklo paketuose {lat['serijos'][0]}, V4 {lat['serijos'][1]}; "
                  f"nesutapusios (skirtingas šūvių skaičius ar nerasta pora): {lat['serijos'][2]}")
    for k, lab in (("vm_zybsniu_aptikta", "VM"), ("akiniu_zybsniu_aptikta", "Akiniuose")):
        if k in lat:
            md.append(f"- {lab} aptikta žybsnių prie V4 šūvių: {lat[k][0]} iš {lat[k][1]}")
    (OUT / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    if verbose:
        print("\n".join(md))

    vm0 = vm0 if vm is not None else None
    h0_aligned = (h0 + hoff) if hmd_path else None
    plots(OUT, cap0, shots, fire_utc, vmf, hmf, vm, hmd, vm0, h0_aligned, lat)
    return SimpleNamespace(bandymas=a.bandymas, G=G, OUT=OUT, cap0=cap0, cap1=cap1, tz_h=tz_h, ge=ge, shots=shots,
                           trk_path=trk, fire_utc=fire_utc, trk_to_utc=trk_to_utc,
                           vm_video=vm_video if vm is not None else None, vm=vm, vm0=vm0, vmf=vmf,
                           hmd_path=hmd_path, hmd=hmd, h0_aligned=h0_aligned, hmf=hmf,
                           timeline=tl, lat=lat, notes=notes, summary_md="\n".join(md))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bandymas")
    ap.add_argument("--hmd", type=Path)
    ap.add_argument("--tracking", type=Path)
    a = ap.parse_args()
    build_session(a.bandymas, a.hmd, a.tracking)


# ---------- grafikai ----------
C = {"v4": "#257de0", "pkt": "#f47230", "vm": "#00b894", "hmd": "#f2a600"}   # kategorinė tvarka (dataviz paletė)
INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"


def _style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def plots(OUT, cap0, shots, fire_utc, vmf, hmf, vm, hmd, vm0, h0, lat):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    s = lambda x: (np.asarray(x) - cap0) / 1000
    # Laiko juosta: įvykių eilės + judesio energija (atskiri grafikai, viena ašis kiekvienam)
    fig, ax = plt.subplots(3, 1, figsize=(14, 7), sharex=True, gridspec_kw={"height_ratios": [2, 1, 1]})
    lanes = [("V4 šūvis (tracking)", fire_utc, C["v4"]), ("Ginklo „shot“ paketas", shots, C["pkt"]),
             ("Žybsnis VM", None if vmf is None else vmf.utc_ms, C["vm"]),
             ("Žybsnis akiniuose", None if hmf is None else hmf.utc_ms, C["hmd"])]
    for k, (lab, x, col) in enumerate(lanes):
        if x is not None:
            ax[0].eventplot(s(x), lineoffsets=len(lanes) - k, linelengths=0.7, colors=col, linewidths=1.2)
    ax[0].set_yticks(range(len(lanes), 0, -1), [l[0] for l in lanes], fontsize=9, color=INK)
    ax[0].set_title("Įvykiai viena laiko ašimi (s nuo ginklo įrašo pradžios)", fontsize=11, color=INK, loc="left")
    for i, (nm, sg, t0, col) in enumerate((("VM", vm, vm0, C["vm"]), ("Akiniai", hmd, h0, C["hmd"]))):
        a = ax[1 + i]
        if sg is not None:
            a.plot(s(t0 + sg.t_ms), sg.motion, color=col, lw=0.8)
        a.set_ylabel(f"{nm}\njudesys", fontsize=9, color=INK)
    ax[2].set_xlabel("s", fontsize=9, color=MUTED)
    for a in ax:
        _style(a)
    plt.tight_layout()
    plt.savefig(OUT / "timeline.png", dpi=110)
    plt.close()

    # Vėlinimų pasiskirstymai (mažos daugybinės, bendra x ašis)
    keys = [("paketas_po_v4_pirmas_serijoje", "Paketas po V4: pirmas serijos šūvis", C["pkt"]),
            ("paketas_po_v4_kiti_serijoje", "Paketas po V4: kiti serijos šūviai", C["pkt"]),
            ("zybsnis_vm_po_v4_ms", "Žybsnis VM po V4 šūvio", C["vm"])]
    keys = [k for k in keys if k[0] in lat and len(lat[k[0]])]
    if keys:
        fig, ax = plt.subplots(len(keys), 1, figsize=(9, 2.2 * len(keys)), sharex=True)
        ax = np.atleast_1d(ax)
        bins = np.arange(-60, 300, 10)
        for a, (k, lab, col) in zip(ax, keys):
            a.hist(np.clip(lat[k], -60, 295), bins=bins, color=col, edgecolor="white", linewidth=1)
            a.axvline(np.median(lat[k]), color=INK, lw=1, ls="--")
            a.set_title(f"{lab}: mediana {np.median(lat[k]):.0f} ms (n={len(lat[k])})", fontsize=10, color=INK, loc="left")
            _style(a)
        ax[-1].set_xlabel("ms (teigiamas = vėliau už V4 šūvį)", fontsize=9, color=MUTED)
        plt.tight_layout()
        plt.savefig(OUT / "latency.png", dpi=110)
        plt.close()


if __name__ == "__main__":
    main()
