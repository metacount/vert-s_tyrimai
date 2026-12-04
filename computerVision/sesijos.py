"""sr-session.ps1 sesijų rinkinys + akinių video: sulygiavimas, srauto kokybė, kadrai po šūvio kiekvienam profiliui.

  python sesijos.py <sesijų_prefiksas> <akinių_video.mp4> [išvesties_aplankas]
  python sesijos.py 20261203-14 ../ShootingRange/data/video/akiniai/ScreenRecording_2026.12.03-13.28.51.mp4

Kiekvienai data/sr_sessions/<prefiksas>* sesijai:
  - V4 tracking šūvių pradžios (Unity laikas -> UTC pagal failo pavadinimą, VM laiko juosta iš info.json);
  - ginklo „shot“ paketai (gun/gun_events.csv, tools/pcap_tool.py gunevents);
  - akinių žybsniai sulygiuojami su šūviais: pirma bendras poslinkis (akinių laikrodis), tada kiekvienai sesijai
    patikslinama (±1,5 s, nes tracking failo pavadinimas sekundžių tikslumu);
  - akinių srauto kokybė sesijos metu (fps, identiški kadrai, ilgiausias sustingimas);
  - kadrai aplink vieną pavienį šūvį (-100, 0, +100, +250, +500 ms), vaizdo centras: kaip juda taikiklis.
  - klipas kiekvienai sesijai (ffmpeg -c copy, ±2 s): <išvestis>/klipai/NN_<profilis>_<sesija>.mp4
Rezultatai: <išvestis>/sesijos.md, sesijos.csv, kadrai_po_suvio.png, klipai/
"""
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from analyze import (DATA, FLASH_THR, UTC, best_offset, ensure_signals, flashes, fmt_utc, frame_stats, mp4_times,
                     nearest, utc_ms)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TOL = 40                         # ms: akinių 30 fps (33 ms kadras)
SHEET_OFFSETS = [-100, 0, 100, 250, 500]


def load_session(d: Path) -> dict:
    info = json.loads((d / "info.json").read_text(encoding="utf-8-sig"))
    s0 = dt.datetime.fromisoformat(info["start_utc"].replace("Z", "+00:00")[:26] + "+00:00")
    tz_h = round((dt.datetime.strptime(info["start_local"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC) - s0).total_seconds() / 3600)
    trk = sorted((d / "tracking").glob("*_HK416.csv"))
    r = {"sesija": d.name, "profilis": info["profile"], "tz_h": tz_h,
         "start_ms": utc_ms(s0), "stop_ms": utc_ms(dt.datetime.fromisoformat(info["stop_utc"].replace("Z", "+00:00")[:26] + "+00:00")),
         "fire_utc": np.array([]), "packets": np.array([]), "trk": trk[0] if trk else None}
    if trk:
        tr = pd.read_csv(trk[0], sep=";", usecols=[1, 4])
        tr.columns = ["t", "firing"]
        f, t = tr.firing.to_numpy(), tr.t.to_numpy() * 1000
        fire_t = t[1:][(f[1:] > 0) & (f[:-1] == 0)]
        m = re.match(r"(\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d)", trk[0].name)
        name_utc = utc_ms(dt.datetime.strptime(m.group(1), "%Y-%m-%d_%H-%M-%S").replace(tzinfo=UTC)) - tz_h * 3_600_000
        r["fire_utc"] = fire_t + name_utc - t[0]
    ge = d / "gun" / "gun_events.csv"
    if ge.exists():
        g = pd.read_csv(ge)
        r["packets"] = g.loc[g.event_type == "shot", "t_utc_ms"].to_numpy(float)
    return r


def single_shot(fires: np.ndarray) -> tuple[float | None, str]:
    """Pavienis šūvis: be kitų šūvių ±gap ms (1,5 s, tada 0,8 s), imamas vidurinis; kitaip pirmas serijos šūvis."""
    for gap in (1500, 800):
        iso = [x for i, x in enumerate(fires)
               if (i == 0 or x - fires[i - 1] > gap) and (i == len(fires) - 1 or fires[i + 1] - x > gap)]
        if iso:
            return iso[len(iso) // 2], f"pavienis (±{gap / 1000:g} s)"
    starts = [x for i, x in enumerate(fires) if i == 0 or x - fires[i - 1] > 800]
    return (starts[len(starts) // 2], "pirmas serijos") if starts else (None, "")


def grab(ff: str, video: Path, t_s: float, side=320):
    """Kadras tiksliu laiku per ffmpeg (OpenCV CAP_PROP_POS_FRAMES šiuose H.264 failuose prašauna kelias sekundes)."""
    p = subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-ss", f"{t_s:.3f}", "-i", str(video),
                        "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    fr = cv2.imdecode(np.frombuffer(p.stdout, np.uint8), cv2.IMREAD_COLOR) if p.stdout else None
    if fr is None:
        return np.zeros((side, side, 3), np.uint8)
    h, w = fr.shape[:2]
    c = fr[h // 4: 3 * h // 4, w // 4: 3 * w // 4]          # vaizdo centras (taikiklis)
    return cv2.resize(c, (side, side), interpolation=cv2.INTER_AREA)


def label(img, text, scale=0.5):
    cv2.putText(img, text, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(img, text, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255), 1, cv2.LINE_AA)
    return img


def find_ffmpeg() -> str | None:
    import shutil
    p = shutil.which("ffmpeg")
    if p:
        return p
    hits = sorted(Path.home().glob("AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg*/*/bin/ffmpeg.exe"))
    return str(hits[-1]) if hits else None


def video_start_s(ff: str, video: Path) -> float:
    """Vaizdo srauto start_time (s). OpenCV CAP_PROP_POS_MSEC skaičiuoja nuo 0, ffmpeg -ss - nuo failo pradžios,
    todėl ffmpeg laikas = signalų t_ms / 1000 + start_time (pvz., PICO įraše 0,215 s)."""
    probe = str(Path(ff).with_name("ffprobe" + Path(ff).suffix))
    p = subprocess.run([probe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=start_time",
                        "-of", "csv=p=0", str(video)], capture_output=True, text=True)
    try:
        return float(p.stdout.strip().splitlines()[0])
    except (ValueError, IndexError):
        return 0.0


def main():
    prefix, video = sys.argv[1], Path(sys.argv[2])
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).parent / "out" / f"sesijos_{prefix[:8]}"
    out.mkdir(parents=True, exist_ok=True)
    sess = [load_session(d) for d in sorted((DATA / "sr_sessions").glob(prefix + "*")) if (d / "info.json").exists()]
    sess = [s for s in sess if len(s["fire_utc"])]
    print(f"Sesijų su šūviais: {len(sess)}")

    h0, hdur = mp4_times(video)
    sig = ensure_signals(video, out / "hmd_signals.csv")
    fps = 1000 / np.median(np.diff(sig.t_ms))
    hf = flashes(sig, fps, FLASH_THR["hmd"])
    allf = np.sort(np.concatenate([s["fire_utc"] for s in sess]))
    g_off, g_n = best_offset(hf.t_ms.to_numpy() + h0, allf, -20000, 20000, step=5, tol=TOL)
    print(f"Akiniai: {video.name}, MP4 {fmt_utc(h0)} UTC + {hdur:.0f} s; žybsnių {len(hf)}; "
          f"bendras poslinkis {g_off:+.0f} ms ({g_n} sutapimų iš {len(allf)} šūvių)")

    rows = []
    for s in sess:
        w = (hf.t_ms + h0 + g_off > s["start_ms"] - 2000) & (hf.t_ms + h0 + g_off < s["stop_ms"] + 2000)
        ev = hf.t_ms[w].to_numpy() + h0 + g_off
        o, n = best_offset(ev, s["fire_utc"], -1500, 1500, step=2, tol=TOL) if len(ev) else (0.0, 0)
        s["tikslu"] = n >= 3
        if n < 3:
            o = 0.0
        s["h_off"] = g_off + o                                   # akinių t_ms + h0 + h_off = UTC (tracking skalėje)
        d = nearest(ev + o, s["fire_utc"]) if len(ev) else np.array([])
        ok = np.abs(d) <= TOL
        sw = sig[(sig.t_ms + h0 + s["h_off"] >= s["start_ms"]) & (sig.t_ms + h0 + s["h_off"] <= s["stop_ms"])]
        fs = frame_stats(sw) if len(sw) > 10 else {}
        pk, fu = s["packets"], s["fire_utc"]
        pk_d = (pk - fu) if len(pk) == len(fu) else np.array([])
        rows.append({
            "sesija": s["sesija"], "profilis": s["profilis"], "suviai_v4": len(fu), "suviai_ginklas": len(pk),
            "zybsniu_sutapo": int(ok.sum()), "patikslinimas_ms": round(o), "zybsnio_sklaida_ms": round(float(np.std(d[ok])), 1) if ok.sum() > 2 else np.nan,
            "paketas_po_v4_sklaida_ms": round(float(np.std(pk_d)), 1) if len(pk_d) > 2 else np.nan,
            "akiniu_fps": fs.get("fps"), "identiski_proc": fs.get("identiski_proc"), "ilgiausias_sustingimas_kadru": fs.get("ilgiausias_sustingimas_kadru"),
        })
    df = pd.DataFrame(rows)
    df.to_csv(out / "sesijos.csv", index=False)

    # Kadrai po pavienio šūvio
    ff = find_ffmpeg()
    vs0 = video_start_s(ff, video) if ff else 0.0
    tms = sig.t_ms.to_numpy()
    sheet_rows = []
    for s in (sess if ff else []):
        x, kind = single_shot(s["fire_utc"])
        if x is None:
            continue
        # pirmenybė pavieniam šūviui, prie kurio aptiktas akinių žybsnis (patvirtina sulygiavimą)
        fu, flu = s["fire_utc"], hf.t_ms.to_numpy() + h0 + s["h_off"]
        iso = [v for i, v in enumerate(fu) if (i == 0 or v - fu[i - 1] > 1500) and (i == len(fu) - 1 or fu[i + 1] - v > 1500)]
        withf = [v for v in iso if len(flu) and np.min(np.abs(flu - v)) <= TOL]
        if withf:
            x, kind = withf[len(withf) // 2], "pavienis, žybsnis matomas"
        exact = "" if s["tikslu"] else ", laikas apytikslis ±1 s"
        cells = []
        for k in SHEET_OFFSETS:
            vt = x + k - h0 - s["h_off"]
            idx = int(np.argmin(np.abs(tms - vt)))
            cells.append(label(grab(ff, video, tms[idx] / 1000 + vs0), f"{k:+d} ms"))
        row = np.hstack(cells)
        bar = np.full((26, row.shape[1], 3), 255, np.uint8)
        cv2.putText(bar, f"{s['profilis']}  ({s['sesija']}; {kind}{exact})", (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1, cv2.LINE_AA)
        sheet_rows.append(np.vstack([bar, row]))
    if sheet_rows:
        cv2.imwrite(str(out / "kadrai_po_suvio.png"), np.vstack(sheet_rows))

    # Klipai kiekvienai sesijai (be perkodavimo; pradžia pagal artimiausią raktinį kadrą prieš)
    clips = out / "klipai"
    if ff:
        clips.mkdir(exist_ok=True)
        for i, s in enumerate(sess, 1):
            a = max(0.0, (s["start_ms"] - h0 - s["h_off"]) / 1000 - 2 + vs0)
            b = min(hdur, (s["stop_ms"] - h0 - s["h_off"]) / 1000 + 2 + vs0)
            if b - a < 3:
                continue
            name = clips / f"{i:02d}_{re.sub(r'[^\w.-]', '_', s['profilis'])}_{s['sesija'][:15]}.mp4"
            subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{a:.2f}", "-i", str(video),
                            "-t", f"{b - a:.2f}", "-c", "copy", "-movflags", "+faststart", str(name)], check=False)
        print(f"Klipai: {clips} ({len(list(clips.glob('*.mp4')))})")
    else:
        print("ffmpeg nerastas - klipai nedaryti")

    md = [f"# Sesijos {prefix}* ir akinių įrašas", "",
          f"- Akinių video: `{video.name}`, MP4 laikas {fmt_utc(h0)} UTC + {hdur:.0f} s, {fps:.1f} fps, žybsnių aptikta {len(hf)}",
          f"- Bendras akinių poslinkis {g_off:+.0f} ms ({g_n} žybsnių sutapo su {len(allf)} V4 šūviais ±{TOL} ms). "
          "Tai akinių laikrodžio paklaida + transliacijos vėlinimas (atskirti negalima).",
          "- `patikslinimas_ms`: kiek sesijos tracking laikas pataisytas (failo pavadinimas sekundžių tikslumu).",
          "- `zybsnio_sklaida_ms`: akinių žybsnio laiko sklaida apie V4 šūvį (transliacijos ir kadrų jitter, 30 fps = 33 ms kadras).",
          "- `paketas_po_v4_sklaida_ms`: ginklo „shot“ paketo laiko sklaida apie V4 šūvį (tas pats VM laikrodis).",
          "- `identiski_proc`, `ilgiausias_sustingimas_kadru`: akinių srauto sustingimai sesijos metu.", "",
          df.to_markdown(index=False), "",
          "Kadrai po pavienio šūvio (vaizdo centras): `kadrai_po_suvio.png`."]
    (out / "sesijos.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
