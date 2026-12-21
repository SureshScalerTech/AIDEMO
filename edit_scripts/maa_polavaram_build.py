"""Build the 2-minute 'Maa Polavaram' cinematic montage.

Step 1: render every shot as a graded 1000x750 segment (trim, slow-mo, Ken Burns for photos).
Step 2: join segments with transitions (cuts, whip blur, zoom, dips) via xfade.
Step 3: compose into 1080x1920: black canvas, rounded window, gold Telugu title, section tags.
"""
import glob
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

U = "/root/.claude/uploads/bf927586-6788-5529-bb6b-345f8c9da0f7"
W = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.join(W, "seg")
os.makedirs(SEG, exist_ok=True)
FONTS = os.path.join(os.path.dirname(W), "fonts")
FPS = 30
WW, WH = 1000, 750           # window size (4:3)
WX, WY = 40, 560             # window position on the 1080x1920 canvas

GRADE = (
    "eq=contrast=1.16:saturation=1.30:gamma=0.96:brightness=-0.01,"
    "colorbalance=rs=-0.03:bs=0.04:rh=0.07:gh=0.02:bh=-0.07,"
    "curves=all='0/0 0.30/0.26 0.70/0.74 1/1',"
    "unsharp=5:5:0.5,vignette=PI/5"
)


def src(prefix):
    if prefix.startswith("/"):
        return prefix
    return glob.glob(f"{U}/{prefix}-*")[0]


# kind: L = landscape video, P = portrait video (120fps slo-mo), I = photo
# (id, kind, start_s, out_dur_s, speed (out/src), focus 0..1, section tag or None)
SHOTS = [
    # --- opening: kodi, dog, jama kaya, bike ride ---
    ("8b129f59", "P", 1.0, 3.0, 2.0, 0.6, "మా ఊరు"),
    ("84744499", "I", 0, 2.2, 1, 0.50, None),
    ("88803fba", "L", 2.0, 2.6, 1.0, 0.55, None),
    ("7966020a", "I", 0, 2.2, 1, 0.62, None),
    ("11563614", "L", 1.0, 2.8, 1.0, 0.45, None),
    ("b25449c0", "P", 0.5, 3.0, 1.5, 0.4, None),
    ("a3a87983", "L", 1.0, 3.0, 1.0, 0.6, None),
    # --- on the way to Polavaram: vantena, then school girls ---
    ("48c19100", "P", 0.2, 2.8, 2.0, 0.75, None),
    ("c67bebe9", "I", 0, 2.8, 1, 0.75, None),
    ("9c344aa4", "L", 0.0, 2.8, 1.6, 0.5, None),
    # --- Polavaram board, Polavaram circle ---
    ("/tmp/claude-0/s/538277200167/scratchpad/edit/polavaram_sign.jpg", "I", 0, 2.6, 1, 0.5, None),
    ("77eeaa5b", "L", 0.4, 3.0, 1.0, 0.5, "పోలవరం"),
    # --- Pattiseema board, lift irrigation ---
    ("117dda9c", "L", 0.0, 3.2, 1.0, 0.45, "పట్టిసీమ"),
    ("63a4e0b6", "L", 0.5, 2.8, 1.0, 0.4, None),
    ("1fc98d37", "P", 0.2, 3.0, 2.0, 0.65, None),
    # --- entering Pattiseema ---
    ("8cb1411f", "L", 1.0, 2.8, 1.0, 0.5, None),
    ("ed56f620", "L", 0.3, 2.6, 1.0, 0.5, None),
    ("6a30c4fa", "L", 0.0, 2.4, 1.0, 0.5, None),
    # --- Ramalayam and statues ---
    ("7c8eaf7c", "L", 0.5, 3.0, 1.0, 0.35, "శ్రీ రామాలయం"),
    ("c0f61972", "L", 2.0, 3.6, 1.0, 0.5, None),
    ("c0f61972", "L", 8.5, 3.0, 1.0, 0.5, None),
    ("3fb29cd7", "L", 0.0, 3.4, 1.0, 0.5, None),
    # --- man walking to the ghat, then Godavari ---
    ("3e1d89df", "L", 1.0, 3.0, 1.0, 0.5, None),
    ("a4ce1033", "L", 1.0, 3.0, 1.0, 0.5, "గోదావరి"),
    ("021268d1", "L", 1.0, 3.6, 1.0, 0.5, None),
    ("6f46afd9", "L", 0.0, 2.6, 1.0, 0.5, None),
    # --- boating ---
    ("7b395658", "L", 1.0, 3.0, 1.0, 0.45, None),
    ("962cd530", "I", 0, 2.4, 1, 0.50, None),
    ("afe4ffb8", "L", 1.0, 2.6, 1.0, 0.5, None),
    ("033ed57e", "P", 1.2, 3.0, 2.0, 0.45, None),
    ("7a62d14c", "L", 0.5, 2.5, 1.0, 0.5, None),
    ("e597a471", "I", 0, 2.4, 1, 0.75, None),
    ("b43fa8d3", "I", 0, 2.6, 1, 0.65, None),
    ("82a63e8f", "L", 0.5, 2.4, 1.0, 0.5, None),
    # --- remaining village shots ---
    ("a4a44ed4", "P", 0.2, 2.8, 2.0, 0.5, None),
    ("de12e58e", "L", 0.0, 3.0, 1.0, 0.5, None),
    ("de12e58e", "L", 5.6, 2.8, 1.0, 0.5, None),
    ("9b0302a2", "I", 0, 2.8, 1, 0.50, None),
    ("7149fba0", "I", 0, 2.6, 1, 0.50, None),
    # --- ending ---
    ("5cd085a4", "L", 0.3, 3.0, 1.0, 0.5, None),
    ("b6b21501", "L", 1.0, 5.0, 1.0, 0.5, None),
]

# transition INTO shot i (index of incoming shot): (xfade type, duration)
CUT = ("fade", 1 / FPS)
TRANS = {
    4: ("hblur", 0.35),      # dog
    6: ("hblur", 0.35),      # bike ride
    7: ("fade", 0.4),        # vantena
    9: ("fade", 0.5),        # school girls
    10: ("zoomin", 0.45),    # Polavaram board
    11: ("hblur", 0.35),     # Polavaram circle
    12: ("zoomin", 0.5),     # Pattiseema board
    15: ("hblur", 0.35),     # entering Pattiseema
    18: ("fadewhite", 0.5),  # golden flash into Ramalayam
    21: ("zoomin", 0.45),    # Hanuman
    22: ("fadeblack", 0.6),  # man walking to the ghat
    23: ("fade", 0.4),       # Godavari
    26: ("hblur", 0.35),     # boating
    31: ("fade", 0.4),
    34: ("fadeblack", 0.6),  # village shots
    36: ("hblur", 0.35),
    37: ("fade", 0.5),
    39: ("fadeblack", 0.6),  # ending
    40: ("fade", 0.9),       # final dissolve
}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-3000:])
        sys.exit(1)


def render_segment(i, shot):
    sid, kind, start, dur, speed, focus, _ = shot
    out = f"{SEG}/s{i:02d}.mp4"
    frames = int(round(dur * FPS))
    if kind == "I":
        vf = (
            f"scale=2000:1500:force_original_aspect_ratio=increase,"
            f"crop=2000:1500:(iw-2000)/2:(ih-1500)*{focus},"
            f"zoompan=z='1+0.0016*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s={WW}x{WH}:fps={FPS},"
            f"{GRADE},format=yuv420p"
        )
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", src(sid), "-vf", vf, "-frames:v", str(frames)]
    else:
        src_len = dur / speed
        if kind == "L":
            crop = f"crop=ih*4/3:ih:(iw-ih*4/3)*{focus}:0"
        else:
            crop = f"crop=iw:iw*3/4:0:(ih-iw*3/4)*{focus}"
        vf = (
            f"trim=start={start}:duration={src_len:.3f},setpts=(PTS-STARTPTS)*{speed},fps={FPS},"
            f"{crop},scale={WW}:{WH}:flags=lanczos,setsar=1,{GRADE},format=yuv420p"
        )
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", src(sid), "-vf", vf, "-an", "-frames:v", str(frames)]
    cmd += ["-r", str(FPS), "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", out]
    run(cmd)
    return out


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v",
                        "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return int(r.stdout.strip()) / FPS


def join(segs):
    """Plain cuts are concatenated; real transitions use xfade between runs."""
    out = f"{W}/window.mp4"
    runs, cur = [], [0]
    for i in range(1, len(segs)):
        if i in TRANS:
            runs.append(cur)
            cur = [i]
        else:
            cur.append(i)
    runs.append(cur)
    run_files, run_starts = [], []
    for k, r in enumerate(runs):
        lst = f"{SEG}/run{k:02d}.txt"
        with open(lst, "w") as f:
            f.writelines(f"file '{segs[i]}'\n" for i in r)
        rf = f"{SEG}/run{k:02d}.mp4"
        run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", rf])
        run_files.append(rf)
    inputs, parts = [], []
    for rf in run_files:
        inputs += ["-i", rf]
    durs = [probe(rf) for rf in run_files]
    t = durs[0]
    run_offsets = [0.0]
    prev = "[0:v]"
    for k in range(1, len(run_files)):
        ttype, d = TRANS[runs[k][0]]
        offset = t - d
        run_offsets.append(offset)
        label = f"[x{k}]"
        parts.append(f"{prev}[{k}:v]xfade=transition={ttype}:duration={d:.3f}:offset={offset:.3f}{label}")
        prev = label
        t = offset + durs[k]
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(parts), "-map", prev,
         "-r", str(FPS), "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", out])
    # start time of every shot (for section tags)
    starts = [0.0] * len(segs)
    for k, r in enumerate(runs):
        acc = run_offsets[k]
        for i in r:
            starts[i] = acc
            acc += SHOTS[i][3]
    return out, starts, probe(out)


def text_png(path, text, font_path, size, fill, y, canvas=(1080, 1920), glow=(0, 0, 0)):
    img = Image.new("RGBA", canvas, (0, 0, 0, 0))
    font = ImageFont.truetype(font_path, size)
    d = ImageDraw.Draw(img)
    d.text((canvas[0] / 2, y), text, font=font, fill=fill, anchor="mm")
    sh = Image.new("RGBA", canvas, glow + (0,))
    sh.putalpha(img.getchannel("A").filter(ImageFilter.GaussianBlur(10)).point(lambda a: int(a * 0.85)))
    Image.alpha_composite(sh, img).save(path)


def assets():
    # rounded-corner mask for the window
    m = Image.new("L", (WW, WH), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, WW - 1, WH - 1], radius=38, fill=255)
    m.save(f"{W}/mask.png")
    # thin gold outline around the window
    o = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    ImageDraw.Draw(o).rounded_rectangle([WX - 3, WY - 3, WX + WW + 2, WY + WH + 2], radius=41,
                                        outline=(214, 170, 80, 150), width=3)
    o.save(f"{W}/outline.png")
    title = f"{FONTS}/Ramaraja-Regular.ttf"
    sans = glob.glob(f"{FONTS}/NotoSansTelugu*.ttf")[0]
    text_png(f"{W}/title.png", "మా పోలవరం", title, 150, (246, 196, 82), WY - 170)
    text_png(f"{W}/sub.png", "GODAVARI  •  PATTISEEMA  •  POLAVARAM",
             "/usr/share/fonts/opentype/inter/Inter-Medium.otf", 30, (230, 230, 230), WY - 60)
    tags = {}
    for k, s in enumerate(sh[6] for sh in SHOTS if sh[6]):
        p = f"{W}/tag{k}.png"
        text_png(p, s, sans, 64, (246, 214, 140), WY + WH + 110)
        tags[s] = p
    text_png(f"{W}/end.png", "మా పోలవరం", title, 190, (246, 196, 82), 900)
    text_png(f"{W}/end2.png", "ప్రకృతి ఒడిలో మా ఊరు", sans, 56, (235, 235, 235), 1060)
    return tags


def compose(window, starts, total, tags):
    end_len = 3.0
    full = total + end_len
    inputs = ["-i", window, "-loop", "1", "-i", f"{W}/mask.png",
              "-loop", "1", "-i", f"{W}/outline.png", "-loop", "1", "-i", f"{W}/title.png",
              "-loop", "1", "-i", f"{W}/sub.png", "-loop", "1", "-i", f"{W}/end.png",
              "-loop", "1", "-i", f"{W}/end2.png"]
    fc = [
        f"color=black:s=1080x1920:r={FPS}:d={full:.2f}[bg]",
        f"[1:v]format=gray,trim=0:{total:.2f}[m]",
        f"[0:v]format=rgba[wv];[wv][m]alphamerge,fade=out:st={total - 1.0:.2f}:d=1.0:alpha=1[win]",
        f"[bg][win]overlay={WX}:{WY}:eof_action=pass[c0]",
        f"[2:v]format=rgba,trim=0:{total:.2f},fade=out:st={total - 1.0:.2f}:d=1.0:alpha=1[ol]",
        f"[c0][ol]overlay=0:0:eof_action=pass[c1]",
        f"[3:v]format=rgba,trim=0:{total:.2f},fade=in:st=0.6:d=0.8:alpha=1,fade=out:st={total - 1.0:.2f}:d=1.0:alpha=1[ti]",
        f"[c1][ti]overlay=0:0:eof_action=pass[c2]",
        f"[4:v]format=rgba,trim=0:{total:.2f},fade=in:st=1.2:d=0.8:alpha=1,fade=out:st={total - 1.0:.2f}:d=1.0:alpha=1[su]",
        f"[c2][su]overlay=0:0:eof_action=pass[c3]",
        f"[5:v]format=rgba,trim=0:{full:.2f},fade=in:st={total + 0.2:.2f}:d=0.8:alpha=1[e1]",
        f"[c3][e1]overlay=0:0:enable='gte(t,{total:.2f})'[c4]",
        f"[6:v]format=rgba,trim=0:{full:.2f},fade=in:st={total + 0.8:.2f}:d=0.8:alpha=1[e2]",
        f"[c4][e2]overlay=0:0:enable='gte(t,{total:.2f})'[c5]",
    ]
    last = "c5"
    n = 7
    for i, shot in enumerate(SHOTS):
        if not shot[6]:
            continue
        t0 = starts[i] + 0.3
        t1 = t0 + 2.6
        inputs += ["-loop", "1", "-i", tags[shot[6]]]
        fc.append(f"[{n}:v]format=rgba,trim=0:{full:.2f},fade=in:st={t0:.2f}:d=0.4:alpha=1,"
                  f"fade=out:st={t1 - 0.4:.2f}:d=0.4:alpha=1[t{n}]")
        fc.append(f"[{last}][t{n}]overlay=0:0:enable='between(t,{t0:.2f},{t1:.2f})'[k{n}]")
        last = f"k{n}"
        n += 1
    fc.append(f"[{last}]noise=alls=6:allf=t,fade=in:st=0:d=0.6,fade=out:st={full - 0.8:.2f}:d=0.8,"
              f"format=yuv420p[v]")
    out = os.path.join(W, "maa_polavaram_2min.mp4")
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[v]",
         "-t", f"{full:.2f}", "-r", str(FPS), "-c:v", "libx264", "-crf", "20", "-preset", "medium",
         "-maxrate", "14M", "-bufsize", "28M", "-movflags", "+faststart", "-an", out])
    return out, full


if __name__ == "__main__":
    segs = []
    for i, s in enumerate(SHOTS):
        out = f"{SEG}/s{i:02d}.mp4"
        segs.append(out if os.path.exists(out) and "--rerender" not in sys.argv else render_segment(i, s))
    window, starts, total = join(segs)
    print("window done", total)
    tags = assets()
    out, full = compose(window, starts, total, tags)
    print("DONE", out, full)
