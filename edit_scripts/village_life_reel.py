"""Recreate the 'village life isn't boring' reel timeline with the user's own clips.

0.0-4.2  black title card, warm film-burn light leaks, cursive title
4.2-end  8 hard cuts on the bar (~1.1 s), persistent caps caption, punchy saturated grade
Output: 1080x1920, 30 fps, silent (add the trending sound in Instagram, it lines up with the cuts).
"""
import glob
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

U = "/root/.claude/uploads/bf927586-6788-5529-bb6b-345f8c9da0f7"
W = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(os.path.dirname(W), "fonts")
FPS = 30
CW, CH = 1080, 1920
TITLE_END = 4.2
CUTS = [4.2, 5.4, 6.5, 7.6, 8.7, 9.7, 10.8, 11.7, 13.17]

GRADE = (
    "eq=contrast=1.22:saturation=1.5:gamma=0.95,"
    "colorbalance=rs=-0.02:gs=0.02:bs=0.04:rm=0.03:bm=-0.03:rh=0.07:gh=0.03:bh=-0.08,"
    "curves=all='0/0 0.28/0.22 0.72/0.78 1/1',unsharp=5:5:0.6"
)

# (clip id, kind, source start, speed, horizontal/vertical focus 0..1)
SHOTS = [
    ("ed56f620", "L", 0.6, 1.0, 0.45),   # lush green wide (coconut palms)
    ("de12e58e", "L", 0.2, 1.0, 0.40),   # path / road through the fields
    ("a4ce1033", "L", 1.5, 1.0, 0.50),   # irrigation: dam and channel
    ("9b0302a2", "I", 0, 1, 0.12),       # tall trees against the sky
    ("1fc98d37", "P", 0.3, 2.0, 0.5),    # water gushing from the pipes
    ("b25449c0", "P", 0.8, 1.5, 0.4),    # leaves moving
    ("de12e58e", "L", 5.3, 1.0, 0.30),   # lone tree in the fields
    ("a3a87983", "L", 1.5, 1.0, 0.62),   # POV ride, sun through trees
]


def src(p):
    return glob.glob(f"{U}/{p}-*")[0]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-3000:])
        sys.exit(1)


def frames(a, b):
    return round(b * FPS) - round(a * FPS)


def render_shot(i, shot):
    sid, kind, start, speed, focus = shot
    n = frames(CUTS[i], CUTS[i + 1])
    out = f"{W}/s{i}.mp4"
    if kind == "I":
        vf = (f"scale=-2:2200,crop=1238:2200:(iw-1238)*{focus}:0,"
              f"zoompan=z='1+0.002*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={n}:s={CW}x{CH}:fps={FPS},"
              f"{GRADE},format=yuv420p")
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", src(sid), "-vf", vf]
    else:
        crop = ("crop=ih*9/16:ih:(iw-ih*9/16)*%s:0" % focus) if kind == "L" else "null"
        vf = (f"trim=start={start}:duration={n / FPS / speed + 0.1:.3f},setpts=(PTS-STARTPTS)*{speed},"
              f"fps={FPS},{crop},scale={CW}:{CH}:flags=lanczos,setsar=1,{GRADE},format=yuv420p")
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", src(sid), "-vf", vf, "-an"]
    run(cmd + ["-frames:v", str(n), "-r", str(FPS), "-c:v", "libx264", "-crf", "15", "-preset", "veryfast", out])
    return out


def title_assets():
    script = glob.glob(f"{FONTS}/DancingScript*.ttf")[0]
    serif = glob.glob(f"{FONTS}/CormorantGaramond*.ttf")[0]
    # cursive title: "village" yellow, rest white
    img = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    f = ImageFont.truetype(script, 118)
    f.set_variation_by_name("Bold")
    d = ImageDraw.Draw(img)
    parts = [("village ", (255, 214, 64)), ("life isn't boring", (255, 255, 255))]
    total = sum(d.textlength(t, font=f) for t, _ in parts)
    x = (CW - total) / 2
    for t, c in parts:
        d.text((x, CH / 2), t, font=f, fill=c, anchor="lm")
        x += d.textlength(t, font=f)
    glow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    glow.putalpha(img.getchannel("A").filter(ImageFilter.GaussianBlur(12)).point(lambda a: int(a * 0.6)))
    Image.alpha_composite(glow, img).save(f"{W}/title.png")

    # persistent caption, wide-tracked serif caps + leaf emoji
    cap = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    sf = ImageFont.truetype(serif, 62)
    sf.set_variation_by_name("SemiBold")
    lines = ["YOU JUST HAVE TO", "SEE IT DIFFERENTLY"]
    dc = ImageDraw.Draw(cap)
    track = 12
    y = 1240
    for k, line in enumerate(lines):
        widths = [dc.textlength(ch, font=sf) for ch in line]
        lw = sum(widths) + track * (len(line) - 1)
        extra = 80 if k == 1 else 0
        x = (CW - lw - extra) / 2
        for ch, w in zip(line, widths):
            dc.text((x, y), ch, font=sf, fill=(255, 255, 255), anchor="ls")
            x += w + track
        if k == 1:
            em = Image.new("RGBA", (140, 130), (0, 0, 0, 0))
            ImageDraw.Draw(em).text((0, 0), "🌿", font=ImageFont.truetype(
                "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109), embedded_color=True)
            em = em.crop(em.getbbox()).resize((62, 62), Image.LANCZOS)
            cap.alpha_composite(em, (int(x + 14), y - 54))
        y += 86
    sh = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    sh.putalpha(cap.getchannel("A").filter(ImageFilter.GaussianBlur(7)).point(lambda a: int(a * 0.75)))
    Image.alpha_composite(sh, cap).save(f"{W}/caption.png")


def title_card():
    """Black card with drifting warm light leaks (screen-blended over the title)."""
    out = f"{W}/s_title.mp4"
    n = frames(0, TITLE_END)
    leak = (
        f"color=black:s=270x480:r={FPS}:d={TITLE_END},format=gbrp,"
        "geq="
        "r='255*min(1,1.3*exp(-((X-(60+60*T))^2+(Y-(120+40*sin(T*1.7)))^2)/(5200+2600*sin(T*2.3)))"
        "+0.9*exp(-((X-(260-45*T))^2+(Y-(380-30*T))^2)/4200))':"
        "g='150*min(1,1.2*exp(-((X-(60+60*T))^2+(Y-(120+40*sin(T*1.7)))^2)/(5200+2600*sin(T*2.3)))"
        "+0.8*exp(-((X-(260-45*T))^2+(Y-(380-30*T))^2)/4200))':"
        "b='40*exp(-((X-(60+60*T))^2+(Y-(120+40*sin(T*1.7)))^2)/6000)',"
        f"scale={CW}:{CH},gblur=sigma=30,"
        "format=gbrp,"
        "fade=in:st=0:d=0.6,fade=out:st=3.5:d=0.7"
    )
    fc = (
        f"{leak}[lk];"
        f"color=black:s={CW}x{CH}:r={FPS}:d={TITLE_END}[bg];"
        f"[1:v]format=rgba,fade=in:st=0.3:d=0.6:alpha=1[ti];"
        f"[bg][ti]overlay=0:0,format=gbrp[base];"
        f"[base][lk]blend=all_mode=screen:all_opacity=0.85,noise=alls=10:allf=t,format=yuv420p"
    )
    run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "nullsrc=s=16x16:d=0.1",
         "-loop", "1", "-t", str(TITLE_END), "-i", f"{W}/title.png", "-filter_complex", fc,
         "-frames:v", str(n), "-r", str(FPS), "-c:v", "libx264", "-crf", "15", "-preset", "veryfast", out])
    return out


def assemble(parts):
    lst = f"{W}/list.txt"
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in parts)
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", f"{W}/body.mp4"])
    out = f"{W}/village_life_reel.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-i", f"{W}/body.mp4", "-loop", "1", "-i", f"{W}/caption.png",
         "-filter_complex",
         f"[1:v]format=rgba[c];[0:v][c]overlay=0:0:shortest=1:enable='gte(t,{TITLE_END})',"
         "noise=alls=5:allf=t,format=yuv420p[v]",
         "-map", "[v]", "-r", str(FPS), "-c:v", "libx264", "-crf", "21", "-preset", "slow", "-maxrate", "12M", "-bufsize", "24M",
         "-movflags", "+faststart", "-an", out])
    return out


if __name__ == "__main__":
    title_assets()
    parts = [title_card()]
    for i, s in enumerate(SHOTS):
        parts.append(render_shot(i, s))
    print("DONE", assemble(parts))
