# Tyrimai – XR tyrimų platforma

Privatus repo: skriptai, įrankiai, dokumentacija ir duomenų schemos.

## Struktūra

- `Admin/` – PowerShell skriptai darbui su test VM (maia-2001): prisijungimas, inventorius, capture.
- `tools/` – duomenų apdorojimo įrankiai (pvz. `pcap_tool.py`).
- `ShootingRange/docs/` – darbo eiga (`vm2001-darbo-eiga.md`), duomenų šaltiniai.
- `ShootingRange/schema/` – duomenų lentelių schemos (CSV antraštės).

## Kas NĖRA šiame repo

- `ShootingRange/data/` – žali matavimai (pcapng, etl, txt dump'ai). Laikomi atskirai.
- Dalyvių duomenys (klausimynai, sesijos) – niekada nekeliami į git.
- Slaptažodžiai / API raktai – skriptai naudoja `Get-Credential`, raktai lieka VM'e.
