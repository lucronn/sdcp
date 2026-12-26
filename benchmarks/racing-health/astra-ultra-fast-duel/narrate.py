"""Produce the human-facing narration and closed captions for the recorded race on macOS."""
import argparse
import json
from pathlib import Path
import subprocess
import wave
import numpy as np
from film import DURATION, Film

def stamp(t):
    ms=round(t*1000)
    return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d}.{ms%1000:03d}"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("work","study","fonts"):p.add_argument(n,type=Path)
    p.add_argument("--voice",default="Zoe (Premium)")
    a=p.parse_args();film=Film(a.work,a.study,a.fonts);r=film.focus
    sd,model=film.summary["sdcp"],film.summary["astra"]
    steer_frame=film.steer["receipt"]["frame"]
    keys=[]
    for i in range(4):
        held=film.camera["sdcp"].rows[steer_frame+i][-1]
        keys.append(" and ".join(k.removeprefix("Arrow").lower() for k in held) or "neutral")
    late=next(x for x in film.log["astra"] if x["receipt"].get("missed_end"))
    rows=[
        (.35,"Two drivers. One minute. Same road."),
        (5.7,"SDCP drives on the left. GPT six point three Astra drives on the right, with Ultra reasoning and Fast service."),
        (14.2,"The tan squares are the live roads. Beside each road is the picture that driver is working with."),
        (23.0,"SDCP measures the green stripe, orange obstacles, and blue pickups. The white cross marks the car it found."),
        (32.6,"Watch the picture on the far right. It stays still until Astra gets another screenshot. The game has no such courtesy."),
        (43.2,"Under each road is the key the game actually held. Under each pair is the latest returned call."),
        (53.7,f"Astra’s last call took {late['milliseconds']/1000:.0f} seconds. It came back after this one-minute game was over."),
        (65.3,"Four frames of steering. "+", ".join(keys).capitalize()+". One fifth of a second from the game’s key log."),
        (73.4,f"Here's one Astra call up close. The image on the left was {((r['returned']-r['source'])/20):.2f} seconds old when the command came back."),
        (81.3,f"Best scores on this course: {sd['best']} for SDCP, {model['best']} for Astra. A local specialist against a hosted general model.")
    ]
    folder=a.work/"voice";folder.mkdir(exist_ok=True)
    hz=48000;sound=np.zeros(DURATION*hz,dtype=np.float32)
    vtt=["WEBVTT",""];last_end=0
    for i,(start,s) in enumerate(rows):
        speech=folder/f"{i}.aiff"
        subprocess.run(["say","-v",a.voice,"-r","166","-o",str(speech),"--",s],check=True)
        buf=subprocess.check_output(["ffmpeg","-v","error","-i",str(speech),"-f","f32le","-ar",str(hz),"-ac","1","pipe:1"])
        raw=np.frombuffer(buf,dtype="<f4").copy()
        idx=np.flatnonzero(np.abs(raw)>.0015)
        if len(idx)==0:raise ValueError("Empty narration")
        raw=raw[max(0,idx[0]-500):idx[-1]+850]
        raw*=min(1.4,.85/max(abs(raw)))
        t=round(start*hz); end=(t+len(raw))/hz
        if start<last_end or end>DURATION:raise ValueError(f"Narration overlap at {s}: {start} through {end}, previous {last_end}")
        sound[t:t+len(raw)]=raw;last_end=end
        vtt.extend([str(i+1),stamp(start)+" --> "+stamp(end),s,""])
    with wave.open(str(folder/"narration.wav"),"wb") as out:
        out.setnchannels(1);out.setsampwidth(2);out.setframerate(hz);out.writeframes((sound*32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg","-loglevel","error","-y","-i",str(folder/"narration.wav"),"-c:a","aac","-b:a","128k",str(a.work/"narration.m4a")],check=True)
    (a.study/"narration.vtt").write_text("\n".join(vtt).rstrip()+"\n")

if __name__=="__main__":main()
