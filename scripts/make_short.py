#!/usr/bin/env python3
"""FlowSite 쇼츠 렌더러: content/social/YYYY-MM-DD.md 의 대본 표 -> public/shorts/YYYY-MM-DD.mp4 (1080x1920, 30fps)
사용: python3 scripts/make_short.py 2026-12-05 [narration.mp3]
대본 표 형식: | 초 | 화면 자막 | 내레이션 |  (초는 '0–3' 처럼 시작–끝)
내레이션 파일을 주면 장면 길이를 음성 길이에 맞춰 비례 조정한다. 없으면 무음 자막 영상."""
import re, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1080, 1920, 30
NAVY, BLUE, MINT, CORAL, B200, WHITE = "#031A65", "#295AFE", "#7EE2CE", "#FF6B6B", "#C8D5F6", "#FFFFFF"
FONTS = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]
FONT = next((f for f in FONTS if Path(f).exists()), None) or sys.exit("한글 폰트 없음: fonts-noto-cjk 설치 필요")
ENC = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS)]


def font(size):
    return ImageFont.truetype(FONT, size, index=1)  # index 1 = KR


def wrap(d, text, f, maxw):
    lines = []
    for part in re.split(r"\s*·\s*", text):  # '·' 는 강제 줄바꿈
        cur = ""
        for word in part.split():
            t = (cur + " " + word).strip()
            if d.textlength(t, font=f) <= maxw:
                cur = t
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


def frame(i, n, caption, sub, last):
    im = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(im)
    for r, a in ((620, 34), (780, 22), (940, 14)):  # 표지용 동심원 라인
        d.ellipse((W - 260 - r, 300 - r, W - 260 + r, 300 + r), outline=(126, 162, 254), width=1)
    ov = Image.new("RGB", (W, H), NAVY)
    im = Image.blend(ov, im, 0.28)
    d = ImageDraw.Draw(im)
    d.text((80, 120), "FlowSite 2.0", font=font(52), fill=WHITE)
    d.text((80, 190), "by CloudHospital", font=font(28), fill=B200)
    d.rectangle((80, 560, 160, 566), fill=BLUE if not last else MINT)
    d.text((80, 590), "%02d / %02d" % (i + 1, n), font=font(34), fill=MINT)
    size = 118
    while True:
        f = font(size)
        lines = wrap(d, caption, f, W - 160)
        if len(lines) <= 4 or size <= 72:
            break
        size -= 8
    y = 680
    for k, line in enumerate(lines):
        color = MINT if (last or k == len(lines) - 1) else WHITE
        if i == 0 and k == 0:
            color = CORAL
        d.text((80, y), line, font=f, fill=color)
        y += int(size * 1.28)
    if sub:
        f2 = font(44)
        y += 50
        for line in wrap(d, sub, f2, W - 160):
            d.text((80, y), line, font=f2, fill=B200)
            y += 64
    x0, x1 = 80, W - 80
    d.rounded_rectangle((x0, H - 250, x1, H - 240), 5, fill=(30, 52, 130))
    d.rounded_rectangle((x0, H - 250, x0 + (x1 - x0) * (i + 1) // n, H - 240), 5, fill=MINT)
    d.text((80, H - 210), SOURCE, font=font(26), fill=B200)
    return im


SOURCE = "출처: CloudHospital 「Code Red, Golden Hour」(2026) 인용 · 해외 조사 기준"  # 기본값


def parse(date):
    global SOURCE
    md = (ROOT / "content/social" / (date + ".md")).read_text(encoding="utf-8")
    m = re.search(r"^영상 출처 표기:\s*(.+?)\s*$", md, re.M)  # 팩에 이 줄이 있으면 하단 출처를 교체
    if m:
        SOURCE = "출처: " + m.group(1)
    rows = re.findall(r"^\|\s*(\d+)\s*[–-]\s*(\d+)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$", md, re.M)
    if not rows:
        sys.exit("대본 표를 찾지 못함: content/social/%s.md" % date)
    return [(int(a), int(b), cap, nar) for a, b, cap, nar in rows]


def dur(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]))


def main():
    date = sys.argv[1]
    audio = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    rows = parse(date)
    total = rows[-1][1] - rows[0][0]
    if audio:  # 장면 길이를 내레이션 글자 수 비율로 음성 길이에 맞춤
        chars = [len(r[3]) for r in rows]
        full = dur(audio) + 1.2
        durs = [full * c / sum(chars) for c in chars]
    else:
        durs = [float(b - a) for a, b, _, _ in rows]
    out = ROOT / "public/shorts"
    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    parts = []
    for i, (a, b, cap, nar) in enumerate(rows):
        png = tmp / ("s%02d.png" % i)
        frame(i, len(rows), cap, nar, i == len(rows) - 1).save(png)
        if i == 0:
            frame(i, len(rows), cap, "", False).save(out / (date + ".jpg"), quality=90)  # 썸네일
        seg = tmp / ("s%02d.part.mp4" % i)
        t = durs[i]
        vf = "format=yuv420p,loop=-1:1,trim=duration=%.3f" % t
        if i:  # 첫 장면은 페이드 없이 시작: 인스타 릴스 커버가 0초 프레임(검은 화면)으로 잡히는 것을 막는다
            vf += ",fade=t=in:st=0:d=0.25"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(png), "-vf", vf] + ENC + [str(seg)], check=True)
        done = tmp / ("s%02d.mp4" % i)
        seg.rename(done)
        parts.append(done)
    lst = tmp / "list.txt"
    lst.write_text("".join("file '%s'\n" % p for p in parts))
    silent = tmp / "silent.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(silent)], check=True)
    final = out / (date + ".mp4")
    part = out / (date + ".part.mp4")
    if audio:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-af", "adelay=300:all=1,apad", "-shortest", "-movflags", "+faststart", str(part)]
    else:  # 일부 플랫폼은 오디오 트랙이 없는 영상을 거부하므로 무음 트랙을 넣는다
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-c:v", "copy", "-c:a", "aac", "-shortest", "-movflags", "+faststart", str(part)]
    subprocess.run(cmd, check=True)
    part.rename(final)
    print("%s  %.1fs  %.1fMB  (%d장면, %s)" % (final.relative_to(ROOT), dur(final), final.stat().st_size / 1e6, len(rows), "내레이션" if audio else "무음"))


if __name__ == "__main__":
    main()
