"""Garde-fou MuAPI : chiffre chaque génération AVANT de la lancer, refuse si le budget est dépassé, note chaque dépense.
usage :
  python3 -I muapi.py nouvelle <nom> [1.00]   # démarre une vidéo (budget par défaut : 1 $)
  python3 -I muapi.py budget 1.50            # change le budget de la vidéo en cours (en $)
  python3 -I muapi.py devis jobs.json        # affiche le coût total, ne dépense rien
  python3 -I muapi.py lancer jobs.json       # lance seulement si (dépensé + devis) <= budget ; écrit jobs_sub.json
  python3 -I muapi.py verifier               # remet à 0 les générations en échec (non facturées)
  python3 -I muapi.py etat                   # budget, dépensé, solde du compte
jobs.json = [{"id": "...", "ep": "veo3.1-lite-image-to-video", "body": {...}}, ...]"""
import sys, json, os, subprocess, datetime
D = os.path.dirname(os.path.abspath(__file__)); LEDGER = f"{D}/depenses.json"; API = "https://api.muapi.ai/api/v1"
def call(method, path, body=None):
    cmd = ["curl", "-sS", "-m", "60", "-X", method, "-H", "content-type: application/json"] + (["-d", json.dumps(body)] if body is not None else []) + [f"{API}/{path}"]
    return json.loads(subprocess.run(cmd, capture_output=True, text=True).stdout)
def ledger():
    return json.load(open(LEDGER)) if os.path.exists(LEDGER) else {"budget": 0.0, "lignes": []}
def spent(L): return round(sum(l["cout"] for l in L["lignes"]), 3)
def devis(jobs):
    tot = 0.0
    for j in jobs:
        c = call("POST", f"models/{j['ep']}/estimate-cost", j["body"]).get("cost")
        if c is None: sys.exit(f"devis impossible pour {j['id']}")
        j["cout"] = c; tot += c; print(f"  {j['id']:<22} {j['ep']:<40} {c:.3f} $")
    print(f"  TOTAL {tot:.2f} $"); return tot
if __name__ == "__main__":
    L = ledger(); cmd = sys.argv[1]
    if cmd == "budget": L["budget"] = float(sys.argv[2]); json.dump(L, open(LEDGER, "w"), indent=1); print("budget", L["budget"], "$")
    elif cmd == "nouvelle":                                     # nouvelle vidéo : archive les dépenses, budget par défaut 1 $
        L.setdefault("archives", []).append(dict(nom=L.get("nom", "?"), budget=L["budget"], depense=spent(L), lignes=L["lignes"]))
        L.update(nom=sys.argv[2], budget=float(sys.argv[3]) if len(sys.argv) > 3 else 1.0, lignes=[]); json.dump(L, open(LEDGER, "w"), indent=1)
        print(f"vidéo « {L['nom']} » : budget {L['budget']:.2f} $")
    elif cmd == "verifier":                                     # échecs non facturés -> remis à 0 dans le compteur
        for l in L["lignes"]:
            j = call("GET", f"predictions/{l['req']}/result"); j = j["detail"] if isinstance(j.get("detail"), dict) else j
            if j.get("status") == "failed" and l["cout"]: print("échec non facturé :", l["id"]); l["cout"] = 0.0
        json.dump(L, open(LEDGER, "w"), indent=1); print(f"dépensé {spent(L):.2f} / {L['budget']:.2f} $")
    elif cmd == "etat": print(f"budget {L['budget']:.2f} $ | dépensé {spent(L):.2f} $ | reste {L['budget'] - spent(L):.2f} $ | solde compte {call('GET', 'account/balance').get('balance')} $")
    elif cmd in ("devis", "lancer"):
        jobs = json.load(open(sys.argv[2])); tot = devis(jobs)
        if cmd == "lancer":
            if spent(L) + tot > L["budget"] + 1e-9: sys.exit(f"REFUSÉ : {spent(L):.2f} + {tot:.2f} > budget {L['budget']:.2f} $")
            sub = {}
            for j in jobs:
                r = call("POST", j["ep"], j["body"]); sub[j["id"]] = r
                if "request_id" in r:
                    L["lignes"].append(dict(date=datetime.datetime.now().isoformat(timespec="seconds"), id=j["id"], ep=j["ep"], cout=j["cout"], req=r["request_id"]))
            json.dump(L, open(LEDGER, "w"), indent=1); json.dump(sub, open(sys.argv[2].replace(".json", "_sub.json"), "w"), indent=1)
            print(f"lancé ; dépensé {spent(L):.2f} / {L['budget']:.2f} $")
