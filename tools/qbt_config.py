"""Shooting Range QBTSavedData.json: palyginimas ir sujungimas.

  python qbt_config.py diff  <a.json> <b.json>
  python qbt_config.py merge <musu_stoties.json> <ju_naujas.json> <isvestis.json> [--record] [--profile "HK416 Static"]
  python qbt_config.py profiles <failas.json>                         # profilių parametrų lentelė
  python qbt_config.py add-profile <failas.json> --from "HK416 B4 DZ 2" --name "LT1 DZ1.0" \
         --set "Steady Aim.deadZoneAngle=1.0" [--set "Steady Aim.followTime=0.05"] [--mode smoothing=None]
      Nukopijuoja profilį nauju vardu ir pakeičia parametrus (failas perrašomas, šalia .bak kopija).
      --mode keičia etapų pasirinkimą: fireHold=..., rotation=..., smoothing=...

merge taisyklės (bazė = JŲ naujas failas, nes jame naujo build'o struktūra ir profiliai):
  - shared.network               <- MŪSŲ (kitaip ginklas neprisijungs: mūsų multicast 239.0.0.222, mode 0)
  - shared.hk416.macAddress      <- MŪSŲ
  - shared.pico.trackers         <- MŪSŲ pavadinimai ir enabled; profilis: --profile HK416 sekikliui, kitiems kaip jų faile
  - shared.pico.profiles         <- JŲ (nauji profiliai)
  - shared.pico.recordTracking   <- True, jei --record (tada kiekvienas raundas įrašomas automatiškai)
Senas mūsų failas gali būti senesnio formato (be "shared"): tada tinklo ir sekiklių laukai ieškomi viršutiniame lygyje.
"""
import copy
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def flat(o, prefix=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from flat(v, f"{prefix}.{k}" if prefix else k)
    elif isinstance(o, list) and o and isinstance(o[0], dict):
        for i, v in enumerate(o):
            key = v.get("name", i) if isinstance(v, dict) else i
            yield from flat(v, f"{prefix}[{key}]")
    else:
        yield prefix, o


def section(d, *path):
    """Ieško kelio 'shared.<...>' arba senesnio formato viršutiniame lygyje."""
    for root in (d.get("shared", {}), d):
        cur = root
        for k in path:
            if not isinstance(cur, dict) or k not in cur:
                cur = None
                break
            cur = cur[k]
        if cur is not None:
            return cur
    return None


def cmd_diff(a, b):
    fa, fb = dict(flat(load(a))), dict(flat(load(b)))
    keys = sorted(set(fa) | set(fb))
    n = 0
    for k in keys:
        if fa.get(k, "∅") != fb.get(k, "∅"):
            n += 1
            print(f"{k}\n    A: {fa.get(k, '∅')}\n    B: {fb.get(k, '∅')}")
    print(f"\nSkirtumų: {n}")


def cmd_merge(ours_p, theirs_p, out_p, record=False, profile="HK416 Static"):
    ours, theirs = load(ours_p), load(theirs_p)
    m = copy.deepcopy(theirs)
    sh = m.setdefault("shared", {})

    net = section(ours, "network")
    if net:
        sh["network"] = copy.deepcopy(net)
    else:
        print("DĖMESIO: mūsų faile nerasta 'network' - palikta JŲ (ginklas gali neprisijungti)")

    mac = section(ours, "hk416", "macAddress")
    if mac:
        sh.setdefault("hk416", {})["macAddress"] = mac

    names = {p["name"] for p in sh.get("pico", {}).get("profiles", [])}
    if profile not in names:
        raise SystemExit(f"Profilio '{profile}' nėra. Yra: {sorted(names)}")
    ours_tr = section(ours, "pico", "trackers") or []
    their_tr = {t["trackerNumber"]: t for t in sh.get("pico", {}).get("trackers", [])}
    new_tr = []
    for t in ours_tr:
        nt = copy.deepcopy(their_tr.get(t["trackerNumber"], {}))
        nt.update({"name": t["name"], "trackerNumber": t["trackerNumber"], "enabled": t["enabled"]})
        nt["profile"] = profile if t["name"] == "HK416" else nt.get("profile", "Raw")
        new_tr.append(nt)
    if new_tr:
        sh["pico"]["trackers"] = new_tr
    if record:
        sh["pico"]["recordTracking"] = True

    Path(out_p).write_text(json.dumps(m, indent=4, ensure_ascii=False), encoding="utf-8")
    print(f"Įrašyta: {out_p}")
    print(f"  network: {json.dumps(sh.get('network'))}")
    print(f"  hk416 MAC: {sh.get('hk416', {}).get('macAddress')}")
    for t in sh["pico"]["trackers"]:
        print(f"  sekiklis {t['trackerNumber']}: {t['name']:<11} enabled={t['enabled']}  profilis={t.get('profile')}")
    print(f"  profiliai: {[p['name'] for p in sh['pico']['profiles']]}")
    print(f"  recordTracking: {sh['pico'].get('recordTracking')}")


def cmd_profiles(p):
    profs = load(p)["shared"]["pico"]["profiles"]
    keys = []
    for pr in profs:
        for v in pr.get("values", []):
            k = (v["step"], v["setting"])
            if k not in keys:
                keys.append(k)
    names = [pr["name"] for pr in profs]
    print("etapai:")
    for pr in profs:
        print(f"  {pr['name']:<24} fireHold={pr.get('fireHold')}  rotation={pr.get('rotation')}  smoothing={pr.get('smoothing')}")
    print("\nparametrai (* = skiriasi tarp profilių):")
    print(f"{'':52}" + " | ".join(n[:12] for n in names))
    for k in keys:
        vals = [next((round(v["value"], 3) for v in pr.get("values", []) if (v["step"], v["setting"]) == k), "") for pr in profs]
        mark = "*" if len(set(vals)) > 1 else " "
        print(f"{mark} {k[0][:22]:<22} {k[1][:27]:<27} " + " | ".join(f"{str(x):>12}" for x in vals))


def cmd_add_profile(p, src, name, sets, modes):
    d = load(p)
    profs = d["shared"]["pico"]["profiles"]
    base = next((pr for pr in profs if pr["name"] == src), None)
    if base is None:
        raise SystemExit(f"Nėra profilio '{src}'. Yra: {[pr['name'] for pr in profs]}")
    if any(pr["name"] == name for pr in profs):
        raise SystemExit(f"Profilis '{name}' jau yra")
    new = copy.deepcopy(base)
    new["name"] = name
    for m in modes:
        k, v = m.split("=", 1)
        if k not in ("fireHold", "rotation", "smoothing"):
            raise SystemExit(f"--mode: {k} (galima fireHold, rotation, smoothing)")
        new[k] = v
    for s in sets:
        key, val = s.rsplit("=", 1)
        step, setting = key.split(".", 1)
        hit = [v for v in new["values"] if v["step"] == step and v["setting"] == setting]
        if not hit:
            raise SystemExit(f"Nėra parametro '{step}.{setting}'")
        hit[0]["value"] = float(val)
    profs.append(new)
    Path(p + ".bak").write_text(Path(p).read_text(encoding="utf-8-sig"), encoding="utf-8")
    Path(p).write_text(json.dumps(d, indent=4, ensure_ascii=False), encoding="utf-8")
    print(f"Pridėtas profilis '{name}' (iš '{src}'): {sets} {modes}")


def opts(a, flag):
    return [a[i + 1] for i, x in enumerate(a) if x == flag]


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
    elif a[0] == "profiles":
        cmd_profiles(a[1])
    elif a[0] == "add-profile":
        cmd_add_profile(a[1], opts(a, "--from")[0], opts(a, "--name")[0], opts(a, "--set"), opts(a, "--mode"))
    elif a[0] == "diff":
        cmd_diff(a[1], a[2])
    elif a[0] == "merge":
        rec = "--record" in a
        prof = a[a.index("--profile") + 1] if "--profile" in a else "HK416 Static"
        cmd_merge(a[1], a[2], a[3], record=rec, profile=prof)
    else:
        print(__doc__)
