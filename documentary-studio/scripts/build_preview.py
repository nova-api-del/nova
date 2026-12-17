#!/usr/bin/env python3
"""Build a short, free-first DEEP UNKNOWN anglerfish documentary preview."""
from __future__ import annotations
import asyncio, json, re, subprocess, textwrap
from pathlib import Path
from urllib.parse import quote
import requests
import edge_tts
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output" / "deep-unknown-preview"
W, H, FPS = 1920, 1080, 30
UA = "DeepUnknownDocumentary/1.0 (educational preview)"
SCENES = [
    ("THE WORLD BELOW", "deep sea ocean twilight zone underwater sunlight rays",
     "For most of human history, the deep ocean was a place we could imagine, but barely see. Sunlight fades above it. The water grows colder. And the pressure becomes powerful enough to destroy machines that were not built for this world."),
    ("A LIGHT IN THE DARK", "anglerfish deep sea bioluminescent lure",
     "Yet life survives here in extraordinary forms. Among the strangest is the anglerfish. In some species, a modified spine extends from the head and ends in a glowing lure. In a world where food can be rare, that tiny light can become a deadly invitation."),
    ("THE PERFECT AMBUSH", "anglerfish open mouth teeth underwater",
     "The lure does not work like a lamp simply lighting the way. It is part of a hunting strategy. A curious animal approaches the glow, comes close enough, and the anglerfish can strike with a sudden opening of its jaws."),
    ("LIGHT MADE BY LIFE", "bioluminescent deep sea jellyfish glowing",
     "The light itself is called bioluminescence. It comes from chemistry, not fire or electricity. In some anglerfish, luminous bacteria live in the lure. The exact arrangement differs between groups, which is why scientists are careful not to describe every anglerfish as if it were the same animal."),
    ("A WORLD OF EXTREMES", "deep sea research submersible ocean trench",
     "Studying these animals is difficult. They live far below ordinary diving depth, and bringing them to the surface can change the conditions they depend on. Cameras, remotely operated vehicles, and carefully designed research missions help scientists observe a world that remains largely hidden."),
    ("THE QUESTION REMAINS", "dark deep ocean blue marine snow underwater",
     "The anglerfish is not a monster from a myth. It is an example of evolution working with the limits of an extreme environment. In the deep ocean, even a small light can change the odds of survival. And beneath the darkness, there are still stories we have not learned how to see.")

]

# Genuine motion footage: NOAA federal-government footage and a CC0 NOAA Okeanos clip.
VIDEO_ASSETS = {
    2: ("https://oceanexplorer.noaa.gov/wp-content/uploads/2019/11/dive12-anglerfish-640x360-1.mp4",
        "NOAA Ocean Exploration, 2019 Southeastern U.S. Deep-sea Exploration (public-domain U.S. government work)"),
    5: ("https://commons.wikimedia.org/wiki/Special:FilePath/Ex1402-dive11%20fish.webm",
        "NOAA Okeanos Explorer; CC0 1.0, via Wikimedia Commons"),
}

def run(cmd):
    subprocess.run([str(x) for x in cmd], check=True)

def commons_asset(query: str, dest: Path):
    api = "https://commons.wikimedia.org/w/api.php"
    params = {"action":"query","format":"json","generator":"search","gsrsearch":query+" filetype:bitmap",
              "gsrnamespace":6,"gsrlimit":30,"prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":1920}
    r=requests.get(api,params=params,headers={"User-Agent":UA},timeout=40); r.raise_for_status()
    pages=(r.json().get("query") or {}).get("pages") or {}
    for page in pages.values():
        info=(page.get("imageinfo") or [{}])[0]
        url=info.get("thumburl") or info.get("url")
        if not url: continue
        try:
            data=requests.get(url,headers={"User-Agent":UA},timeout=90); data.raise_for_status()
            if len(data.content)<12000: continue
            dest.write_bytes(data.content)
            with Image.open(dest) as im: im.verify()
            meta=info.get("extmetadata") or {}
            def clean(k):
                return re.sub(r"<[^>]+>","",str((meta.get(k) or {}).get("value",""))).strip()
            return {"file":page.get("title",""),"url":url,"license":clean("LicenseShortName"),
                    "artist":clean("Artist"),"credit":clean("Credit")}
        except Exception:
            dest.unlink(missing_ok=True)
    raise RuntimeError("No usable Wikimedia Commons image found for: "+query)

def nasa_asset(query: str, dest: Path):
    api="https://images-api.nasa.gov/search"
    terms=[" ".join(query.split()[:4]),"deep sea fish","ocean underwater"]
    for term in dict.fromkeys(terms):
        try:
            r=requests.get(api,params={"q":term,"media_type":"image","page_size":30},
                           headers={"User-Agent":UA},timeout=45)
            r.raise_for_status()
            for item in (r.json().get("collection") or {}).get("items") or []:
                meta=(item.get("data") or [{}])[0]
                link=next((x.get("href") for x in (item.get("links") or []) if x.get("rel")=="preview"),None)
                if not link: continue
                try:
                    data=requests.get(link,headers={"User-Agent":UA},timeout=90); data.raise_for_status()
                    if len(data.content)<12000: continue
                    dest.write_bytes(data.content)
                    with Image.open(dest) as im: im.verify()
                    return {"file":meta.get("title",""),"url":link,"license":"NASA media; verify item credit",
                            "artist":meta.get("photographer",""),"credit":"NASA"}
                except Exception:
                    dest.unlink(missing_ok=True)
        except Exception:
            pass
    raise RuntimeError("No usable NASA image found for: "+query)

def title_card(path: Path, title: str, index: int):
    im=Image.new("RGB",(W,H),(4,13,25)); d=ImageDraw.Draw(im)
    # layered ocean-blue light shafts
    for x in range(120, W, 260):
        d.polygon([(x,0),(x+90,0),(x+340,H),(x+170,H)],fill=(7,28,48))
    try:
        big=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",82)
        small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",30)
    except OSError:
        big=small=ImageFont.load_default()
    d.text((110, H-310), title, font=big, fill=(235,246,255), stroke_width=2, stroke_fill=(0,0,0))
    d.text((115,H-205), "DEEP UNKNOWN  /  FIELD NOTE 001",font=small,fill=(85,207,224))
    im.save(path,quality=94)

def make_srt(path: Path, total: float):
    sentences=[s.strip() for _,_,p in SCENES for s in re.split(r"(?<=[.!?])\s+",p) if s.strip()]
    weights=[max(1,len(re.findall(r"\w+",s))) for s in sentences]
    allw=sum(weights); t=0.0; rows=[]
    def stamp(v):
        ms=int(v*1000); h=ms//3600000; m=(ms//60000)%60; sec=(ms//1000)%60; milli=ms%1000
        return f"{h:02}:{m:02}:{sec:02},{milli:03}"
    for i,(s,w) in enumerate(zip(sentences,weights),1):
        dur=total*w/allw
        rows += [str(i),f"{stamp(t)} --> {stamp(min(total,t+dur))}",s,""]
        t+=dur
    path.write_text("\n".join(rows),encoding="utf-8")

async def main_async():
    OUT.mkdir(parents=True,exist_ok=True)
    assets=[]; ledger=[]
    for i,(title,query,narration) in enumerate(SCENES,1):
        if i in VIDEO_ASSETS:
            url, credit = VIDEO_ASSETS[i]
            suffix = ".webm" if ".webm" in url.lower() else ".mp4"
            p=OUT/f"scene_{i:02}{suffix}"
            response=requests.get(url,headers={"User-Agent":UA},timeout=120); response.raise_for_status()
            if len(response.content)<50000:
                raise RuntimeError(f"Downloaded video is unexpectedly small: {url}")
            p.write_bytes(response.content)
            subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(p)],
                           check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            assets.append(p)
            ledger.append({"scene":i,"title":title,"media_type":"real_video","url":url,"credit":credit})
        else:
            p=OUT/f"scene_{i:02}.jpg"
            try:
                meta=commons_asset(query,p)
            except Exception as commons_error:
                print(f"Wikimedia search fallback to NASA for scene {i}: {commons_error}",flush=True)
                meta=nasa_asset(query,p)
            with Image.open(p) as im:
                im.convert("RGB").resize((1920,1080),Image.Resampling.LANCZOS).save(p,"JPEG",quality=93)
            assets.append(p); ledger.append({"scene":i,"title":title,"media_type":"still_with_camera_motion",**meta})
        print(f"Asset {i}/{len(SCENES)}: {title}",flush=True)
    narration=" ".join(x[2] for x in SCENES)
    audio=OUT/"narration.mp3"
    await edge_tts.Communicate(narration,"en-US-GuyNeural",rate="-8%",volume="+0%").save(str(audio))
    probe=lambda p: float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(p)],text=True).strip())
    duration=probe(audio)
    # Create a restrained title card, then animated scene clips with gentle camera movement.
    card=OUT/"opening.jpg"; title_card(card,"A CREATURE THAT HUNTS IN THE DARK",1)
    clips=[]
    all_assets=[card]+assets
    seg_dur=duration/len(all_assets)
    for i,img in enumerate(all_assets):
        clip=OUT/f"clip_{i:02}.mp4"; clips.append(clip)
        frames=max(1,int(seg_dur*FPS))
        if img.suffix.lower() in {".mp4",".webm",".ogv"}:
            vf=f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps={FPS},format=yuv420p"
            run(["ffmpeg","-hide_banner","-loglevel","error","-y","-stream_loop","-1","-i",img,"-t",f"{seg_dur:.3f}","-vf",vf,"-an","-c:v","libx264","-preset","veryfast","-crf","19",clip])
        else:
            vf=f"scale=2200:-2,crop=1920:1080,zoompan=z='min(zoom+0.00035,1.09)':x='iw/2-(iw/zoom/2)+sin(on/100)*14':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={FPS},format=yuv420p"
            run(["ffmpeg","-hide_banner","-loglevel","error","-y","-loop","1","-i",img,"-t",f"{seg_dur:.3f}","-vf",vf,"-an","-c:v","libx264","-preset","veryfast","-crf","19",clip])
    concat=OUT/"concat.txt"
    concat.write_text("".join(f"file '{p.resolve()}'\n" for p in clips),encoding="utf-8")
    silent=OUT/"picture.mp4"
    run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",concat,"-c","copy",silent])
    srt=OUT/"captions.srt"; make_srt(srt,duration)
    final=OUT/"deep_unknown_anglerfish_preview.mp4"
    run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",silent,"-i",audio,
         "-vf",f"subtitles={srt}:force_style='FontName=DejaVu Sans,FontSize=24,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=55'",
         "-map","0:v:0","-map","1:a:0","-t",f"{duration:.3f}","-c:v","libx264","-preset","veryfast","-crf","19",
         "-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",final])
    meta={"title":"A Creature That Hunts in the Dark","channel":"DEEP UNKNOWN","duration_seconds":round(probe(final),2),
          "resolution":"1920x1080","fps":FPS,"scenes":ledger,"narration_voice":"en-US-GuyNeural",
          "visual_note":"Includes genuine NOAA underwater video clips plus licensed Wikimedia Commons stills with animated camera movement; not AI-generated video."}
    (OUT/"sources_and_metadata.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    print(json.dumps(meta,indent=2),flush=True)

if __name__=="__main__":
    asyncio.run(main_async())
