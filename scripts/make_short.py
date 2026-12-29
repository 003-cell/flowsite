#!/usr/bin/env python3
"""FlowSite 쇼츠 렌더러 v2: content/social/YYYY-MM-DD.md 의 대본 표 -> public/shorts/YYYY-MM-DD.mp4 (1080x1920, 30fps)
사용: python3 scripts/make_short.py 2026-12-05 [narration.wav] [출력.mp4]
대본 표 형식: | 초 | 화면 자막 | 내레이션 |  (초는 '0–3' 처럼 시작–끝)
v2(2026-12-29): 릴스 평균 시청 1초대 이탈을 줄이기 위해 정지 슬라이드를 움직이는 화면으로 바꿈.
 - 첫 프레임부터 큰 자막(훅)이 보이고, 브랜드는 하단에 작게 둔다
 - 내레이션을 2초 안팎의 짧은 구절로 쪼개 말하는 속도에 맞춰 바꿔 보여 준다(소리 없이 봐도 읽힘)
 - 배경이 천천히 움직이고, 장면이 바뀔 때 자막이 올라오며, 상단 진행 막대가 계속 찬다
내레이션 파일을 주면 장면 길이를 음성 길이에 맞춰 비례 조정한다. 없으면 무음 자막 영상."""
import math, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1080, 1920, 30
NAVY, BLUE, MINT, CORAL, B200, WHITE = "#031A65", "#295AFE", "#7EE2CE", "#FF6B6B", "#C8D5F6", "#FFFFFF"
FONTS = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]
FONT = next((f for f in FONTS if Path(f).exists()), None) or sys.exit("한글 폰트 없음: fonts-noto-cjk 설치 필요")
SOURCE = "출처: CloudHospital 「Code Red, Golden Hour」(2026) 인용 · 해외 조사 기준"  # 기본값
MX = 70            # 좌우 여백
AUDIO_DELAY = 0.3  # 음성 시작 지연(초)
_fc = {}


def font(size):
    if size not in _fc:
        _fc[size] = ImageFont.truetype(FONT, size, index=1)  # index 1 = KR
    return _fc[size]


_md = ImageDraw.Draw(Image.new("RGB", (8, 8)))


def wrap(text, f, maxw, forced=True):
    lines = []
    for part in (re.split(r"\s*·\s*", text) if forced else [text]):  # '·' 는 강제 줄바꿈
        cur = ""
        for word in part.split():
            t = (cur + " " + word).strip()
            if _md.textlength(t, font=f) <= maxw:
                cur = t
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


def background():
    """움직임용으로 화면보다 크게 만든 배경(남색 그라데이션 + 빛 번짐)."""
    bw, bh = W + 240, H + 240
    im = Image.new("RGB", (bw, bh), NAVY)
    d = ImageDraw.Draw(im)
    for y in range(bh):
        k = y / bh
        d.line((0, y, bw, y), fill=(int(3 + 6 * k), int(26 - 10 * k), int(101 - 38 * k)))
    glow = Image.new("RGB", (bw, bh), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((bw - 620, 80, bw + 180, 880), fill=(30, 70, 220))
    g.ellipse((-260, bh - 900, 420, bh - 220), fill=(20, 110, 120))
    glow = glow.filter(ImageFilter.GaussianBlur(170))
    return Image.blend(im, Image.composite(glow, im, glow.convert("L")), 0.55)


def headline_layer(caption, first, last):
    """장면 제목(화면 자막) 레이어. 화면 폭에 맞춰 가장 큰 글자를 고른다."""
    size = 168
    while True:
        f = font(size)
        lines = wrap(caption, f, W - 2 * MX)
        if (len(lines) <= 3 and all(_md.textlength(l, font=f) <= W - 2 * MX for l in lines)) or size <= 84:
            break
        size -= 8
    lh = int(size * 1.22)
    im = Image.new("RGBA", (W, lh * len(lines) + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k, line in enumerate(lines):
        color = MINT if (last or (k == len(lines) - 1 and len(lines) > 1)) else WHITE
        if first and k == 0:
            color = CORAL
        d.text((MX, k * lh), line, font=f, fill=color, stroke_width=2, stroke_fill="#02113F")
    return im


def chunk_layer(text):
    """말하는 구절 한 덩어리. 파란 상자 위 흰 글자."""
    f = font(66)
    lines = wrap(text, f, W - 2 * MX - 80, forced=False)[:2]
    lh = 88
    bw = int(max(_md.textlength(l, font=f) for l in lines)) + 80
    im = Image.new("RGBA", (W, lh * len(lines) + 56), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((MX, 0, MX + bw, im.height - 4), 28, fill=BLUE)
    for k, line in enumerate(lines):
        d.text((MX + 40, 22 + k * lh), line, font=f, fill=WHITE)
    return im


def chunks(nar, maxlen=15):
    """내레이션을 2초 안팎에 읽히는 짧은 구절로 나눈다."""
    out, cur = [], ""
    for w in nar.split():
        t = (cur + " " + w).strip()
        if cur and len(t) > maxlen:
            out.append(cur)
            cur = w
        else:
            cur = t
        if cur and cur[-1] in ".?,":
            out.append(cur)
            cur = ""
    if cur:
        out.append(cur)
    merged = []
    for c in out:  # 너무 짧은 조각은 앞 구절에 붙인다
        if merged and len(c) <= 3 and len(merged[-1]) + len(c) <= maxlen + 4:
            merged[-1] += " " + c
        else:
            merged.append(c)
    return merged


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def paste(base, layer, x, y, alpha=1.0):
    if alpha >= 0.999:
        base.paste(layer, (x, y), layer)
    elif alpha > 0.01:
        base.paste(layer, (x, y), layer.getchannel("A").point(lambda v: int(v * alpha)))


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
    audio = Path(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] else None
    out = ROOT / "public/shorts"
    out.mkdir(parents=True, exist_ok=True)
    final = Path(sys.argv[3]) if len(sys.argv) > 3 else out / (date + ".mp4")
    rows = parse(date)
    n = len(rows)
    chars = [len(r[3]) for r in rows]
    if audio:  # 장면 길이를 내레이션 글자 수 비율로 음성 길이에 맞춤
        speech = dur(audio)
        durs = [speech * c / sum(chars) for c in chars]
        durs[0] += AUDIO_DELAY
        durs[-1] += 0.9
    else:
        durs = [float(b - a) for a, b, _, _ in rows]
    starts = [sum(durs[:i]) for i in range(n)]
    total = sum(durs)

    bg = background()
    heads = [headline_layer(cap, i == 0, i == n - 1) for i, (_, _, cap, _) in enumerate(rows)]
    timeline = []  # (시작, 끝, 구절 레이어)
    for i, (_, _, _, nar) in enumerate(rows):
        cs = chunks(nar)
        t0 = starts[i] + (AUDIO_DELAY if (audio and i == 0) else 0)
        span = starts[i] + durs[i] - t0 - (0.9 if (audio and i == n - 1) else 0)
        tot = sum(len(c) for c in cs)
        for c in cs:
            t1 = t0 + span * len(c) / tot
            timeline.append((t0, t1, chunk_layer(c)))
            t0 = t1
        if audio and i == n - 1:  # 마지막 구절은 끝까지 남긴다
            timeline[-1] = (timeline[-1][0], total, timeline[-1][2])
    timeline[0] = (0.0, timeline[0][1], timeline[0][2])  # 첫 구절은 0초부터 보이게
    f_brand, f_src, f_url = font(40), font(26), font(54)
    HY, CY = 430, 1090  # 제목·구절의 세로 위치(플랫폼 버튼이 덮는 하단·우측을 피함)

    def frame(t):
        i = max(k for k in range(n) if starts[k] <= t + 1e-6)
        ph = t / total
        ox = int(120 + 110 * math.sin(ph * math.pi * 2))
        oy = int(120 + 110 * math.cos(ph * math.pi * 1.3))
        im = bg.crop((ox, oy, ox + W, oy + H))
        d = ImageDraw.Draw(im)
        seg = (W - 2 * MX - 12 * (n - 1)) / n  # 상단 진행 막대(장면별 칸)
        for k in range(n):
            x0 = MX + k * (seg + 12)
            d.rounded_rectangle((x0, 150, x0 + seg, 160), 5, fill=(40, 62, 140))
            fill = 1.0 if k < i else (0.0 if k > i else (t - starts[i]) / durs[i])
            if fill > 0:
                d.rounded_rectangle((x0, 150, x0 + max(10, seg * fill), 160), 5, fill=MINT)
        d.text((MX, 200), "%02d / %02d" % (i + 1, n), font=font(34), fill=MINT)
        a = 1.0 if i == 0 else ease((t - starts[i]) / 0.28)  # 첫 장면은 0초부터 다 보이게(커버·첫인상)
        paste(im, heads[i], 0, HY + int((1 - a) * 70), a)
        for t0, t1, layer in timeline:
            if t0 <= t < t1:
                b = ease((t - t0) / 0.14)
                paste(im, layer, 0, CY + int((1 - b) * 26), 0.35 + 0.65 * b)
                break
        if i == n - 1:
            d.rounded_rectangle((MX, 1330, MX + int(d.textlength("www.iflowsite.com", font=f_url)) + 80, 1440), 55, fill=MINT)
            d.text((MX + 40, 1348), "www.iflowsite.com", font=f_url, fill=NAVY)
        d.text((MX, 1500), "FlowSite 2.0", font=f_brand, fill=WHITE)
        d.text((MX + 290, 1512), "by CloudHospital", font=f_src, fill=B200)
        d.text((MX, 1566), SOURCE, font=f_src, fill=B200)
        return im

    frame(0.0).convert("RGB").save(final.with_suffix(".jpg"), quality=90)  # 썸네일 = 첫 프레임
    part = final.with_suffix(".part.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-"]
    if audio:
        cmd += ["-i", str(audio), "-af", "adelay=%d:all=1,apad" % int(AUDIO_DELAY * 1000)]
    else:  # 일부 플랫폼은 오디오 트랙이 없는 영상을 거부하므로 무음 트랙을 넣는다
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    cmd += ["-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(part)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for k in range(int(total * FPS)):
        p.stdin.write(frame(k / FPS).convert("RGB").tobytes())
    p.stdin.close()
    if p.wait():
        sys.exit("ffmpeg 실패")
    part.rename(final)
    rel = final.relative_to(ROOT) if final.is_relative_to(ROOT) else final
    print("%s  %.1fs  %.1fMB  (%d장면, %s)" % (rel, dur(final), final.stat().st_size / 1e6, n, "내레이션" if audio else "무음"))


if __name__ == "__main__":
    main()
