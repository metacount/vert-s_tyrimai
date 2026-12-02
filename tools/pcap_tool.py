"""pcap_tool.py - pktmon pcapng analizė be papildomų bibliotekų.

Naudojimas:
  python pcap_tool.py flows   <aplankas>          # srautai: iš -> į, kiekis, dydžiai, dažnis
  python pcap_tool.py periods <aplankas>          # paketų kiekis pagal markers.csv periodus
  python pcap_tool.py dump    <aplankas> [filtras] [--limit N]
        filtras pvz.: "src=172.16.43.139" "dport=5006" "len=72"
  python pcap_tool.py gunevents <aplankas>        # ginklo įvykiai -> <aplankas>/gun_events.csv

<aplankas> - gun-capture.ps1 įrašo aplankas (gun.pcapng + markers.csv).
"""
import csv
import struct
import sys
from collections import defaultdict
from pathlib import Path


def read_pcapng(path):
    """Grąžina (utc_ms: float, frame: bytes) sąrašą."""
    data = Path(path).read_bytes()
    out, pos, endian, tsres = [], 0, "<", {}
    if_count = 0
    while pos + 12 <= len(data):
        btype, blen = struct.unpack_from(endian + "II", data, pos)
        if btype == 0x0A0D0D0A:  # Section Header
            bom = data[pos + 8:pos + 12]
            endian = "<" if bom == b"\x4d\x3c\x2b\x1a" else ">"
            btype, blen = struct.unpack_from(endian + "II", data, pos)
            if_count = 0
            tsres = {}
        elif btype == 1:  # Interface Description
            res = 1e-6
            opos = pos + 16
            while opos + 4 <= pos + blen - 4:
                code, olen = struct.unpack_from(endian + "HH", data, opos)
                if code == 0:
                    break
                if code == 9:  # if_tsresol
                    v = data[opos + 4]
                    res = 2.0 ** -(v & 0x7F) if v & 0x80 else 10.0 ** -v
                opos += 4 + ((olen + 3) & ~3)
            tsres[if_count] = res
            if_count += 1
        elif btype == 6:  # Enhanced Packet
            iface, th, tl, caplen = struct.unpack_from(endian + "IIII", data, pos + 8)
            ts = ((th << 32) | tl) * tsres.get(iface, 1e-6)
            out.append((ts * 1000.0, data[pos + 28:pos + 28 + caplen]))
        if blen == 0:
            break
        pos += blen
    return out


def parse(frame):
    """Ethernet/IPv4/UDP|TCP -> dict arba None."""
    if len(frame) < 34:
        return None
    eth_type = struct.unpack_from(">H", frame, 12)[0]
    off = 14
    if eth_type == 0x8100:  # VLAN
        eth_type = struct.unpack_from(">H", frame, 16)[0]
        off = 18
    p = {"smac": frame[6:12].hex("-").upper(), "dmac": frame[0:6].hex("-").upper()}
    if eth_type != 0x0800:
        p.update(proto=f"eth0x{eth_type:04x}", src="", dst="", sport=0, dport=0, payload=frame[off:])
        return p
    ihl = (frame[off] & 0x0F) * 4
    proto = frame[off + 9]
    p["src"] = ".".join(map(str, frame[off + 12:off + 16]))
    p["dst"] = ".".join(map(str, frame[off + 16:off + 20]))
    l4 = off + ihl
    if proto == 17 and len(frame) >= l4 + 8:
        p["sport"], p["dport"], ulen = struct.unpack_from(">HHH", frame, l4)
        p["proto"] = "UDP"
        p["payload"] = frame[l4 + 8:l4 + ulen] if ulen >= 8 else frame[l4 + 8:]
    elif proto == 6 and len(frame) >= l4 + 20:
        p["sport"], p["dport"] = struct.unpack_from(">HH", frame, l4)
        doff = (frame[l4 + 12] >> 4) * 4
        p["proto"] = "TCP"
        p["payload"] = frame[l4 + doff:]
    else:
        p.update(proto=f"ip{proto}", sport=0, dport=0, payload=frame[l4:])
    return p


def load(folder):
    folder = Path(folder)
    pkts = []
    for ts, fr in read_pcapng(folder / "gun.pcapng"):
        p = parse(fr)
        if p:
            p["ts"] = ts
            pkts.append(p)
    pkts.sort(key=lambda x: x["ts"])
    markers = []
    mfile = folder / "markers.csv"
    if mfile.exists():
        with open(mfile, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                markers.append((float(row["utc_ms"]), row["note"]))
    return pkts, markers


def flow_key(p):
    return f'{p["proto"]} {p["src"]}:{p["sport"]} -> {p["dst"]}:{p["dport"]}'


def cmd_flows(pkts):
    flows = defaultdict(list)
    for p in pkts:
        flows[flow_key(p)].append(p)
    print(f"Paketų: {len(pkts)}")
    if pkts:
        print(f"Laikotarpis: {(pkts[-1]['ts'] - pkts[0]['ts']) / 1000:.1f} s")
    print(f"{'Srautas':58} {'kiekis':>7} {'dydžiai (B)':>18} {'Hz':>7}  MAC")
    for k, v in sorted(flows.items(), key=lambda kv: -len(kv[1])):
        sizes = sorted({len(x["payload"]) for x in v})
        sz = ",".join(map(str, sizes[:5])) + ("…" if len(sizes) > 5 else "")
        dur = (v[-1]["ts"] - v[0]["ts"]) / 1000
        hz = (len(v) - 1) / dur if dur > 0 else 0
        print(f"{k:58} {len(v):7} {sz:>18} {hz:7.1f}  {v[0]['smac']}")


def cmd_periods(pkts, markers):
    if not markers:
        print("markers.csv nerasta")
        return
    flows = sorted({flow_key(p) for p in pkts}, key=lambda k: -sum(1 for p in pkts if flow_key(p) == k))[:8]
    bounds = markers + [(float("inf"), "")]
    print("Periodai (paketų kiekis srautuose):")
    for i, f in enumerate(flows):
        print(f"  [{i}] {f}")
    print(f"{'periodas':16} {'trukmė s':>8} " + " ".join(f"{'[' + str(i) + ']':>7}" for i in range(len(flows))))
    for (t0, name), (t1, _) in zip(bounds, bounds[1:]):
        seg = [p for p in pkts if t0 <= p["ts"] < t1]
        dur = (min(t1, pkts[-1]["ts"]) - t0) / 1000 if pkts else 0
        counts = [sum(1 for p in seg if flow_key(p) == f) for f in flows]
        print(f"{name:16} {dur:8.1f} " + " ".join(f"{c:7}" for c in counts))


def cmd_dump(pkts, markers, flt, limit):
    conds = {}
    for f in flt:
        k, v = f.split("=", 1)
        conds[k] = v
    def ok(p):
        for k, v in conds.items():
            if k == "len":
                if len(p["payload"]) != int(v):
                    return False
            elif str(p.get(k, "")) != v:
                return False
        return True
    mi, shown = 0, 0
    for p in pkts:
        while mi < len(markers) and markers[mi][0] <= p["ts"]:
            print(f"---------- {markers[mi][1]} ----------")
            mi += 1
        if not ok(p):
            continue
        print(f'{p["ts"]:.1f} {flow_key(p):50} {len(p["payload"]):4}B  {p["payload"].hex(" ")}')
        shown += 1
        if shown >= limit:
            break


def decode_status(b):
    """Ginklo būsenos paketas (81 B periodinis / 105 B šūvio metu), adresuotas VM MAC.

    Iššifruota 2026-12-02 (bandymas 20261202-130415), patvirtinta tik HK416:
      [0] ilgis, [1] seka (būsenoje visada 0), [2:8] ginklo MAC, [8:14] gavėjo MAC, [14]=01, [15]=00 tipas
      [51] bendras šūvių skaitiklis (1 B, kas 4 B: 27..63 seka; [51] = 7-as elementas)
      [65:67] u16 LE  šovinių dėtuvėje (30 -> ...)
      [67:69] u16 LE  35/41 ir [69:71] 0/9 - keičiasi kiekvieno šūvio cikle; NE patikimas gaiduko
                      būsenos rodiklis (pirmame dekoderyje davė 11 "paspaudimų" 6 serijoms), nenaudojama
      [71:73] u16 LE  1 = šis paketas yra šūvio įvykis (105 B paketuose)
    """
    if len(b) < 75:
        return None
    return {
        "shots_total": b[51],
        "ammo": struct.unpack_from("<H", b, 65)[0],
        "trigger": struct.unpack_from("<H", b, 69)[0] != 0,
        "shot_flag": struct.unpack_from("<H", b, 71)[0] == 1,
    }


def cmd_gunevents(pkts, folder, markers=None, gun_mac="44b176a8e97c"):
    """Ginklo įvykiai -> gun_events.csv (events.csv schemos stulpeliai)."""
    gun = bytes.fromhex(gun_mac)
    session_id = Path(folder).name
    rows, prev = [], None
    t_start = markers[0][0] if markers else (pkts[0]["ts"] if pkts else 0)   # capture_start
    for p in pkts:
        b = p["payload"]
        if p["proto"] != "UDP" or len(b) < 16 or b[2:8] != gun or b[8:14] == b"\xff" * 6 or b[15] != 0:
            continue
        s = decode_status(b)
        if not s:
            continue
        if prev is not None:
            if s["shots_total"] != prev["shots_total"]:
                rows.append((p["ts"], "shot", s))
            if s["ammo"] > prev["ammo"]:
                rows.append((p["ts"], "reload", s))
        else:
            rows.append((p["ts"], "gun_connected", s))
        prev = s
    cols = ["session_id", "t_utc_ms", "t_session_s", "event_type", "round_id", "target_id", "target_type",
            "target_distance_m", "target_speed_mps", "hand", "hit_x_cm", "hit_y_cm", "score", "reaction_ms",
            "source", "ammo", "shots_total"]
    out = Path(folder) / "gun_events.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for ts, ev, s in rows:
            w.writerow([session_id, f"{ts:.1f}", f"{(ts - t_start) / 1000:.3f}", ev, "", "", "", "", "", "", "", "",
                        "", "", "gun_udp", s["ammo"], s["shots_total"]])
    counts = defaultdict(int)
    for _, ev, _ in rows:
        counts[ev] += 1
    print(f"Įrašyta: {out}")
    print("Įvykiai:", dict(counts))


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return
    cmd, folder = sys.argv[1], sys.argv[2]
    rest = sys.argv[3:]
    limit = 200
    if "--limit" in rest:
        i = rest.index("--limit")
        limit = int(rest[i + 1])
        rest = rest[:i] + rest[i + 2:]
    pkts, markers = load(folder)
    if cmd == "flows":
        cmd_flows(pkts)
    elif cmd == "periods":
        cmd_periods(pkts, markers)
    elif cmd == "dump":
        cmd_dump(pkts, markers, rest, limit)
    elif cmd == "gunevents":
        cmd_gunevents(pkts, folder, markers)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
