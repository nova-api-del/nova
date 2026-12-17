#!/usr/bin/env python3
"""Cinematic DEEP UNKNOWN anglerfish preview: real NOAA footage, clean titles, no subtitles."""
from __future__ import annotations
import asyncio, json, math, subprocess
from pathlib import Path
import requests
import edge_tts
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output" / "deep-unknown-preview"
W, H, FPS = 1920, 1080, 30
UA = "DEEP-UNKNOWN-documentary/2.0"

# Both clips are published by NOAA Ocean Exploration and are specifically about anglerfish.
SOURCES = [
    {
        "name": "Schaefer's Anglerfish — NOAA Ocean Exploration, 2019 Southeastern U.S. Deep-Sea Exploration",
        "url": "https://oceanexplorer.noaa.gov/wp-content/uploads/2019/11/dive12-anglerfish-1280x720-1.mp4",
        "credit": "NOAA Ocean Exploration, 2019 Southeastern U.S. Deep-Sea Exploration"
    },
    {
        "name": "One of My Favorites — NOAA Deep Connections 2019 (HD)",
        "url": "https://oceanexplorer.noaa.gov/wp-content/uploads/2025/05/one-of-my-favorites-1920x1080-1.mp4",
        "credit": "NOAA Office of Ocean Exploration and Research, Deep Connections 2019"
    },
    {
        "name": "One of My Favorites — NOAA Deep Connections 2019 (alternate HD)",
        "url": "https://oceanexplorer.noaa.gov/wp-content/uploads/2025/05/one-of-my-favorites-1920x1080-2.mp4",
        "credit": "NOAA Office of Ocean Exploration and Research, Deep Connections 2019"
    }
]

# Each chapter has its own narration and a selected part of genuine anglerfish footage.
CHAPTERS = [
    ("THE WORLD WITHOUT SUNLIGHT",
     "Imagine descending into an ocean where the last traces of sunlight disappear. The blue above you becomes black. The pressure rises. And life has to solve a problem that almost nothing on the surface can understand: how do you find food when you cannot see it coming?",
     0, 0.0),
    ("A FISH BUILT FOR THE DARK",
     "This is an anglerfish. The name describes a remarkable group of fish, not just one species. Some live on the seafloor. Others drift through the open water. Their bodies can look almost unreal, but every strange feature has a purpose in an environment where every meal matters.",
     1, 0.0),
    ("THE LIGHT THAT ATTRACTS",
     "In some deep-sea anglerfish, a modified fin ray grows from the head like a fishing rod. At its tip is a structure called the esca. In certain species, bacteria living there produce light. The fish does not need to chase every meal. It can wait, and let curiosity bring prey closer.",
     1, 7.0),
    ("WAITING FOR THE WRONG MOVE",
     "The lure is not a flashlight. It is bait. A small animal sees a point of light in the darkness and approaches. The anglerfish stays still until the distance is small enough. Then its enormous mouth opens, drawing water and prey inward in a sudden ambush.",
     0, 8.0),
    ("NOT ALL ANGLERFISH ARE THE SAME",
     "There are more than two hundred known species in the anglerfish order, and their shapes and hunting strategies vary. Not every anglerfish has the familiar glowing lure. Some use different lures, some live on the bottom, and some have adaptations that are easy to miss until a research camera gets close.",
     0, 16.0),
    ("A RARE GLIMPSE",
     "These encounters are difficult to film. Deep-sea research vehicles must descend through darkness, withstand immense pressure, and use lights without disturbing the scene more than necessary. Each clear observation can reveal behavior that scientists could not learn from a specimen alone.",
     1, 18.0),
    ("THE DARKNESS IS THEIR WORLD",
     "To us, the deep ocean looks empty and hostile. To an anglerfish, it is home. Its strange lure, patient hunting, and unusual body are not accidents. They are solutions shaped by evolution. And the deeper we look, the more we discover that darkness is full of life.",
     0, 24.0)
]

def run(args):
    subprocess.run([str(x) for x in args], check=True)

def probe_duration(path: Path) -> float:
    value = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        text=True
    ).strip()
    return float(value)

def download_sources():
    paths=[]
    for i, source in enumerate(SOURCES):
        path=OUT / f"noaa_anglerfish_{i+1}.mp4"
        response=requests.get(source["url"], headers={"User-Agent":UA}, timeout=180)
        response.raise_for_status()
        if len(response.content) < 100_000:
            raise RuntimeError(f"NOAA video download was unexpectedly small: {source['url']}")
        path.write_bytes(response.content)
        duration=probe_duration(path)
        if duration < 8:
            raise RuntimeError(f"NOAA video is too short to edit: {source['url']}")
        paths.append((path,duration))
        print(f"Downloaded verified NOAA anglerfish footage {i+1}: {duration:.1f}s", flush=True)
    return paths

def make_opening_card(path: Path):
    # Restrained title treatment: one opening title only, no stacked captions or persistent labels.
    im=Image.new("RGB",(W,H),(2,10,19))
    px=im.load()
    for y in range(H):
        for x in range(W):
            glow=max(0,1-math.sqrt(((x-W*0.53)/(W*0.8))**2+((y-H*0.62)/(H*0.9))**2))
            v=int(2+12*glow)
            px[x,y]=(1,v, min(34,v+17))
    d=ImageDraw.Draw(im)
    try:
        title=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",74)
        brand=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",24)
    except OSError:
        title=brand=ImageFont.load_default()
    d.text((120,735),"A CREATURE THAT HUNTS",font=title,fill=(239,247,251))
    d.text((120,820),"IN THE DARK",font=title,fill=(102,220,232))
    d.line((122,930,430,930),fill=(77,190,208),width=4)
    d.text((122,955),"DEEP UNKNOWN",font=brand,fill=(166,197,211))
    im=im.filter(ImageFilter.GaussianBlur(0.25))
    im.save(path,quality=95)

def make_ambient_audio(path: Path, duration: float):
    # Original, generated low-volume ambient bed; no third-party music.
    import wave, struct, random
    rate=44100
    frames=int(rate*duration)
    random.seed(19)
    with wave.open(str(path),"wb") as wav:
        wav.setnchannels(2); wav.setsampwidth(2); wav.setframerate(rate)
        chunk=44100
        for start in range(0,frames,chunk):
            out=bytearray()
            for n in range(start,min(start+chunk,frames)):
                t=n/rate
                fade=min(1.0,t/3.0,(duration-t)/4.0)
                slow=math.sin(2*math.pi*43*t)*0.012 + math.sin(2*math.pi*57*t)*0.008
                pulse=(0.5+0.5*math.sin(2*math.pi*0.12*t))*0.004
                v=max(-0.04,min(0.04,(slow+pulse)*max(0,fade)))
                sample=int(v*32767)
                out.extend(struct.pack("<hh",sample,sample))
            wav.writeframes(out)

async def main():
    OUT.mkdir(parents=True,exist_ok=True)
    source_paths=download_sources()
    narration=" ".join(ch[1] for ch in CHAPTERS)
    voice=OUT/"narration.mp3"
    await edge_tts.Communicate(narration,"en-US-GuyNeural",rate="-5%",volume="+0%").save(str(voice))
    total=probe_duration(voice)
    weights=[len(ch[1].split()) for ch in CHAPTERS]
    durations=[total*w/sum(weights) for w in weights]

    opening=OUT/"opening.jpg"
    make_opening_card(opening)
    opening_seconds=2.5
    opening_clip=OUT/"opening.mp4"
    run(["ffmpeg","-hide_banner","-loglevel","error","-y","-loop","1","-i",opening,
         "-t",f"{opening_seconds:.3f}","-vf",f"zoompan=z='min(zoom+0.00025,1.035)':d={int(opening_seconds*FPS)}:s=1920x1080:fps={FPS},fade=t=in:st=0:d=0.7,fade=t=out:st=2.8:d=0.7,format=yuv420p",
         "-an","-c:v","libx264","-preset","veryfast","-crf","18",opening_clip])

    clips=[opening_clip]
    source_ledger=[]
    for i,(chapter,seconds) in enumerate(zip(CHAPTERS,durations)):
        title,script,_,_=chapter
        # Editorial montage: short, varied shots instead of stretching one clip across a whole chapter.
        shot_count=max(2,math.ceil(seconds/7.0))
        remaining=seconds
        for shot in range(shot_count):
            shot_seconds=remaining/(shot_count-shot)
            source_index=(i*2+shot)%len(source_paths)
            source_path,source_duration=source_paths[source_index]
            usable=max(1.0,source_duration-shot_seconds-0.5)
            offset=(i*11.7+shot*8.3+3.0)%usable
            clip=OUT/f"chapter_{i+1:02}_shot_{shot+1:02}.mp4"
            vf=("scale=2048:-2:force_original_aspect_ratio=increase,"
                "crop=1920:1080,"
                "eq=contrast=1.10:saturation=0.88:brightness=-0.025,"
                "unsharp=5:5:0.35:3:3:0.0,"
                "zoompan=z='min(zoom+0.00018,1.035)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=30,"
                f"fade=t=in:st=0:d=0.35,fade=t=out:st={max(0,shot_seconds-0.4):.3f}:d=0.4,"
                "fps=30,format=yuv420p")
            run(["ffmpeg","-hide_banner","-loglevel","error","-y","-stream_loop","-1","-ss",f"{offset:.3f}",
                 "-i",source_path,"-t",f"{shot_seconds:.3f}","-vf",vf,"-an","-c:v","libx264",
                 "-preset","veryfast","-crf","18","-movflags","+faststart",clip])
            clips.append(clip)
            source_ledger.append({
                "chapter":i+1,"chapter_title":title,"shot":shot+1,
                "footage":SOURCES[source_index]["name"],"source_url":SOURCES[source_index]["url"],
                "credit":SOURCES[source_index]["credit"],"source_offset_seconds":round(offset,2),
                "shot_duration_seconds":round(shot_seconds,2)
            })
            remaining-=shot_seconds
        print(f"Edited chapter {i+1}/{len(CHAPTERS)} as {shot_count} distinct shots: {title}",flush=True)

    concat=OUT/"concat.txt"
    concat.write_text("".join(f"file '{p.resolve()}'\n" for p in clips),encoding="utf-8")
    picture=OUT/"picture.mp4"
    run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",concat,
         "-c","copy","-movflags","+faststart",picture])

    # Narration stays dominant; subtle original ambient bed sits far below it.
    ambience=OUT/"ambient.wav"
    make_ambient_audio(ambience,total+opening_seconds)
    final=OUT/"DEEP_UNKNOWN_Anglerfish_Cinematic_Preview.mp4"
    run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",picture,"-i",voice,"-i",ambience,
         "-filter_complex","[1:a]adelay=3500|3500,volume=1.0[voice];[2:a]volume=0.22[amb];[voice][amb]amix=inputs=2:duration=first:dropout_transition=2[a]",
         "-map","0:v:0","-map","[a]","-t",f"{total+opening_seconds:.3f}",
         "-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",final])

    meta={
        "title":"A Creature That Hunts in the Dark",
        "channel":"DEEP UNKNOWN",
        "duration_seconds":round(probe_duration(final),2),
        "resolution":"1920x1080","fps":FPS,
        "captions":"none — narration only; no stacked text",
        "visual_approach":"Fast-paced documentary montage built from short varied NOAA anglerfish footage shots, subtle camera motion, clean cuts and one brief opening title. No persistent labels, subtitles, text overlays or static photo cards.",
        "sources":source_ledger
    }
    (OUT/"sources_and_metadata.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    print(json.dumps(meta,indent=2),flush=True)

if __name__=="__main__":
    asyncio.run(main())

# Re-run after synchronizing the workflow's output filename validation.
