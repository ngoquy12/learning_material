#!/usr/bin/env python3
"""Lấy nguồn của một video bài học (link YouTube hoặc tệp video) thành source.json và transcript.txt để phân tích.

  python .../fetch_video_source.py "https://youtu.be/XXXX" --out "<thư mục bài>/Nguồn"
  python .../fetch_video_source.py "D:/video/lesson.mp4"   --out "<thư mục bài>/Nguồn" [--frames-every 30] [--lang zh]
  python .../fetch_video_source.py <video> --out ... --transcript phude.srt        (dùng phụ đề có sẵn: .srt .vtt .txt)

Thứ tự thử: phụ đề do người dùng đưa (--transcript) -> youtube_transcript_api -> yt-dlp (phụ đề, thông tin) -> với tệp video,
faster-whisper (nếu đã cài) -> dừng và nói rõ cách bổ sung. Công cụ nào thiếu thì bỏ qua, không dựng dữ liệu giả.
Với tệp video có ffmpeg: --frames-every N cắt ảnh mỗi N giây vào Nguồn/frames/ để đọc bảng từ, sách trên màn hình.

source.json: {kind, url, id, title, duration_sec, transcript_source, language, segments:[{start, end, text}], frames:[...]}
Mã thoát: 0 có transcript; 3 chưa có transcript (đã ghi source.json phần siêu dữ liệu, tác tử PHẢI xin transcript, không viết từ tiêu đề).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

YT_ID = re.compile(r"(?:youtu\.be/|youtube\.com/(?:watch\?v=|embed/|shorts/|live/))([A-Za-z0-9_-]{11})")
LANGS = ["zh-Hans", "zh-CN", "zh", "zh-Hant", "zh-TW", "vi", "en"]


def ts(s: str) -> float:
    s = s.replace(",", ".")
    parts = [float(p) for p in s.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0.0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def parse_subtitle(path: Path) -> list[dict]:
    raw = path.read_text(encoding="utf-8-sig", errors="replace")
    segs = []
    for m in re.finditer(r"(\d{1,2}:\d{2}:\d{2}[.,]\d{1,3}|\d{1,2}:\d{2}[.,]\d{1,3})\s*-->\s*(\d{1,2}:\d{2}:\d{2}[.,]\d{1,3}|\d{1,2}:\d{2}[.,]\d{1,3})[^\n]*\n(.*?)(?:\n\s*\n|\Z)", raw, re.S):
        text = re.sub(r"<[^>]+>", "", m.group(3)).replace("\n", " ").strip()
        if text:
            segs.append({"start": round(ts(m.group(1)), 2), "end": round(ts(m.group(2)), 2), "text": text})
    if not segs:  # .txt thuần: mỗi dòng một đoạn, không có mốc giờ
        segs = [{"start": None, "end": None, "text": ln.strip()} for ln in raw.splitlines() if ln.strip()]
    return segs


def yt_oembed(url: str) -> dict:
    try:
        u = "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(url, safe="")
        with urllib.request.urlopen(u, timeout=15) as r:
            return json.load(r)
    except Exception:
        return {}


def try_transcript_api(vid: str) -> tuple[list[dict], str] | None:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi  # type: ignore
    except Exception:
        return None
    try:
        if hasattr(YouTubeTranscriptApi, "get_transcript"):
            data = YouTubeTranscriptApi.get_transcript(vid, languages=LANGS)
            items = [(d["start"], d.get("duration", 0), d["text"]) for d in data]
        else:  # bản mới: đối tượng
            data = YouTubeTranscriptApi().fetch(vid, languages=LANGS)
            items = [(d.start, d.duration, d.text) for d in data]
        return [{"start": round(a, 2), "end": round(a + b, 2), "text": t.replace("\n", " ")} for a, b, t in items], "youtube_transcript_api"
    except Exception as e:
        print("  youtube_transcript_api không lấy được:", str(e).splitlines()[0][:120])
        return None


def try_ytdlp(url: str, tmp: Path) -> tuple[list[dict], str, dict] | None:
    exe = shutil.which("yt-dlp")
    cmd = [exe] if exe else ([sys.executable, "-m", "yt_dlp"] if _has_module("yt_dlp") else None)
    if cmd is None:
        return None
    tmp.mkdir(parents=True, exist_ok=True)
    meta = {}
    try:
        r = subprocess.run(cmd + ["--skip-download", "--dump-single-json", url], capture_output=True, text=True, timeout=120)
        if r.returncode == 0:
            meta = json.loads(r.stdout)
        subprocess.run(cmd + ["--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs", "zh-Hans,zh-CN,zh.*,vi,en",
                              "--sub-format", "vtt/srt", "-o", str(tmp / "sub.%(ext)s"), url], capture_output=True, text=True, timeout=180)
    except Exception as e:
        print("  yt-dlp lỗi:", str(e)[:120])
    subs = sorted(tmp.glob("sub*.vtt")) + sorted(tmp.glob("sub*.srt"))
    segs = parse_subtitle(subs[0]) if subs else []
    return (segs, "yt-dlp", meta) if (segs or meta) else None


def _has_module(name: str) -> bool:
    try:
        __import__(name)
        return True
    except Exception:
        return False


def probe_duration(path: Path) -> float | None:
    if not shutil.which("ffprobe"):
        return None
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nk=1:nw=1", str(path)], capture_output=True, text=True)
    try:
        return round(float(r.stdout.strip()), 1)
    except ValueError:
        return None


def try_whisper(path: Path, lang: str) -> tuple[list[dict], str] | None:
    if not _has_module("faster_whisper"):
        return None
    from faster_whisper import WhisperModel  # type: ignore
    print("  chạy faster-whisper (lần đầu tải mô hình, có thể lâu)...")
    model = WhisperModel("small", compute_type="int8")
    segs, _info = model.transcribe(str(path), language=lang, vad_filter=True)
    return [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segs], "faster_whisper"


def cut_frames(path: Path, every: int, out: Path) -> list[str]:
    if not shutil.which("ffmpeg"):
        print("  thiếu ffmpeg: bỏ qua cắt ảnh.")
        return []
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-vf", f"fps=1/{every},scale=1280:-2", str(out / "f_%04d.jpg")], check=False)
    return sorted(p.name for p in out.glob("f_*.jpg"))


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", help="link YouTube hoặc đường dẫn tệp video")
    ap.add_argument("--out", required=True, help="thư mục Nguồn của lesson")
    ap.add_argument("--transcript", help="tệp phụ đề .srt .vtt .txt có sẵn")
    ap.add_argument("--lang", default="zh", help="ngôn ngữ nói để nhận dạng giọng (mặc định zh)")
    ap.add_argument("--frames-every", type=int, default=0, help="tệp video: cắt một ảnh mỗi N giây")
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    info: dict = {"kind": None, "url": None, "id": None, "title": None, "duration_sec": None,
                  "transcript_source": None, "language": a.lang, "segments": [], "frames": []}
    segs: list[dict] = []

    m = YT_ID.search(a.video)
    local = Path(a.video)
    if m:
        info.update(kind="youtube", url=a.video, id=m.group(1))
        meta = yt_oembed(a.video)
        info["title"] = meta.get("title")
    elif local.is_file():
        info.update(kind="file", url=str(local.resolve()), title=local.stem, duration_sec=probe_duration(local))
    else:
        print(f"Không nhận ra {a.video!r}: cần link YouTube hoặc đường dẫn tệp có thật.")
        return 1

    if a.transcript:
        segs = parse_subtitle(Path(a.transcript))
        info["transcript_source"] = f"user:{Path(a.transcript).name}"
    if not segs and info["kind"] == "youtube":
        if (r := try_transcript_api(info["id"])):
            segs, info["transcript_source"] = r
        if not segs and (y := try_ytdlp(a.video, out / "_tmp")):
            segs, src, meta = y
            info["transcript_source"] = src if segs else None
            info["title"] = meta.get("title") or info["title"]
            info["duration_sec"] = meta.get("duration") or info["duration_sec"]
    if not segs and info["kind"] == "file":
        if (r := try_whisper(local, a.lang.split("-")[0])):
            segs, info["transcript_source"] = r
    if info["kind"] == "file" and a.frames_every > 0:
        info["frames"] = cut_frames(local, a.frames_every, out / "frames")
    if segs and not info["duration_sec"]:
        ends = [s["end"] for s in segs if s.get("end")]
        info["duration_sec"] = round(max(ends)) if ends else None

    info["segments"] = segs
    (out / "source.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.rmtree(out / "_tmp", ignore_errors=True)
    if not segs:
        print("CHƯA CÓ TRANSCRIPT. Đã ghi siêu dữ liệu vào source.json.")
        print("Cách bổ sung (chọn một): (1) mở video trên YouTube, bấm 'Hiện bản chép lời', chép vào tệp .txt rồi chạy lại với --transcript;")
        print("(2) tải phụ đề .srt hoặc .vtt rồi chạy lại với --transcript; (3) cài faster-whisper (pip install faster-whisper) và đưa tệp video;")
        print("(4) gửi lại sách giáo trình hoặc bảng từ của bài. KHÔNG viết học liệu từ tiêu đề video.")
        return 3
    (out / "transcript.txt").write_text("\n".join((f"[{s['start']:.0f}s] " if s.get("start") is not None else "") + s["text"] for s in segs), encoding="utf-8")
    print(f"Đã ghi {out}: {len(segs)} đoạn, nguồn {info['transcript_source']}, độ dài {info['duration_sec']}s, tiêu đề {info['title']!r}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
