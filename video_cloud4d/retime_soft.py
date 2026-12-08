"""Ralentit le montage pour la version « douceur » : voix étirée (atempo), timing mis à l'échelle, plans en ralenti doux.
usage: python3 -I retime_soft.py <work_src> <work_dst> [tempo=0.87]"""
import sys, json, subprocess, os
src, dst = sys.argv[1:3]; tempo = float(sys.argv[3]) if len(sys.argv) > 3 else 0.87; k = 1 / tempo
os.makedirs(dst, exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{src}/voice.wav", "-af", f"atempo={tempo}", f"{dst}/voice.wav"], check=True)
T = json.load(open(f"{src}/timing.json"))
T["total"] = round(T["total"] * k + .6, 3); T["voice_total"] *= k          # petite respiration finale
T["cuts"] = [c * k for c in T["cuts"]]
T["words"] = [[w, a * k, b * k] for w, a, b in T["words"]]
for c in T["chunks"]: c["t0"] *= k; c["t1"] *= k
for s in T["shots"]:
    s["t0"] *= k; s["t1"] = s["t1"] * k + (.6 if s is T["shots"][-1] else 0); s["spd"] = .86
for e in T["events"]:
    for key in ("t", "t1", "dur"):
        if key in e: e[key] *= k
T["events"] = [e for e in T["events"] if e["kind"] != "zoompunch"]
json.dump(T, open(f"{dst}/timing.json", "w"), ensure_ascii=False)
print("ok", T["total"])
