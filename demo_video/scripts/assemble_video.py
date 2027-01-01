"""Assemble the final 1920x1080 30 FPS H.264/AAC demonstration video with FFmpeg."""

import json
import subprocess
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
REC = ROOT / "recordings"
AUDIO = ROOT / "audio"
TMP = ROOT / "scripts" / "_build"
TMP.mkdir(parents=True, exist_ok=True)
OUT_MP4 = ROOT / "DocuFlow_AI_Demonstration.mp4"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

SLIDE_SCENES = {
    "scene_01_intro": ASSETS / "scene_01_intro.png",
    "scene_02_problem": ASSETS / "scene_02_problem.png",
    "scene_03_architecture": ASSETS / "scene_03_architecture.png",
    "scene_07_nlp_genai": ASSETS / "scene_07_nlp_genai.png",
    "scene_11_conclusion": ASSETS / "scene_11_conclusion.png",
}


def run(cmd: list[str]):
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="ignore")
    if res.returncode != 0:
        print("FFMPEG ERROR:", " ".join(cmd))
        print(res.stderr[-2500:])
        raise RuntimeError(f"FFmpeg failed with exit code {res.returncode}")
    return res


def media_duration(path: Path) -> float:
    res = subprocess.run([FFMPEG, "-i", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="ignore")
    for line in res.stderr.splitlines():
        if "Duration:" in line:
            part = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = part.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def build_slide_segment(sid: str, img_path: Path, audio_path: Path, target_dur: float, out_path: Path):
    fade_out_start = max(0.2, target_dur - 0.5)
    vf = (
        "scale=1920:1080:force_original_aspect_ratio=decrease,"
        "pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#0a0f1c,"
        "fps=30,"
        f"fade=t=in:st=0:d=0.45,fade=t=out:st={fade_out_start:.2f}:d=0.45,"
        "format=yuv420p"
    )
    af = f"apad=pad_dur=0.6,atrim=0:{target_dur:.3f},aresample=44100"
    run([
        FFMPEG, "-y",
        "-loop", "1", "-framerate", "30", "-t", f"{target_dur:.3f}", "-i", str(img_path),
        "-i", str(audio_path),
        "-vf", vf,
        "-af", af,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30",
        "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-ar", "44100",
        "-shortest",
        str(out_path),
    ])


def build_video_segment(sid: str, webm_path: Path, audio_path: Path, target_dur: float, out_path: Path):
    vid_dur = media_duration(webm_path)
    if vid_dur <= 0:
        raise RuntimeError(f"Could not read duration for {webm_path}")
    # Fit video smoothly to target narration duration:
    # - if video is longer than audio: gentle speed-up (up to 1.85x) or trim
    # - if video is shorter than audio: hold last frame cleanly via tpad
    pts_factor = 1.0
    extra_pad = 0.0
    if vid_dur > target_dur:
        pts_factor = target_dur / vid_dur
    else:
        extra_pad = target_dur - vid_dur + 0.5

    fade_out_start = max(0.2, target_dur - 0.45)
    vf_parts = [
        f"setpts={pts_factor:.5f}*PTS",
        "scale=1920:1080:force_original_aspect_ratio=decrease",
        "pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#0a0f1c",
        "fps=30",
    ]
    if extra_pad > 0:
        vf_parts.append(f"tpad=stop_mode=clone:stop_duration={extra_pad:.3f}")
    vf_parts.extend([
        f"trim=0:{target_dur:.3f}",
        "setpts=PTS-STARTPTS",
        f"fade=t=in:st=0:d=0.35,fade=t=out:st={fade_out_start:.2f}:d=0.4",
        "format=yuv420p",
    ])
    af = f"apad=pad_dur=0.6,atrim=0:{target_dur:.3f},aresample=44100"
    run([
        FFMPEG, "-y",
        "-i", str(webm_path),
        "-i", str(audio_path),
        "-map", "0:v:0", "-map", "1:a:0",
        "-vf", ",".join(vf_parts),
        "-af", af,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-r", "30",
        "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-ar", "44100",
        "-shortest",
        str(out_path),
    ])


def main():
    manifest = json.loads((AUDIO / "manifest.json").read_text(encoding="utf-8"))
    segments = []
    for entry in manifest:
        sid = entry["id"]
        audio_path = Path(entry["audio"])
        target_dur = float(entry["duration"]) + 0.6
        seg_path = TMP / f"{sid}.mp4"
        if sid in SLIDE_SCENES:
            print(f"Building slide scene: {sid} ({target_dur:.2f}s)")
            build_slide_segment(sid, SLIDE_SCENES[sid], audio_path, target_dur, seg_path)
        else:
            rec_file = REC / f"{sid}.mp4"
            if not rec_file.exists():
                rec_file = REC / f"{sid}.webm"
            if not rec_file.exists():
                raise FileNotFoundError(f"Missing recording: {rec_file}")
            print(f"Building recorded scene: {sid} (audio={target_dur:.2f}s, raw={media_duration(rec_file):.2f}s)")
            build_video_segment(sid, rec_file, audio_path, target_dur, seg_path)
        segments.append(seg_path)

    concat_list = TMP / "concat.txt"
    concat_list.write_text("\n".join(f"file '{p.as_posix()}'" for p in segments), encoding="utf-8")

    raw_mp4 = TMP / "joined.mp4"
    print("Concatenating all 11 scenes...")
    run([
        FFMPEG, "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-c", "copy",
        str(raw_mp4),
    ])

    # Mux clean soft English subtitles track (mov_text) into final MP4
    # (also check if we can keep universal playback across VLC, QuickTime, Windows Media Player)
    srt_path = ROOT / "Subtitles.srt"
    print("Muxing synchronized English subtitle track into final MP4...")
    run([
        FFMPEG, "-y",
        "-i", str(raw_mp4),
        "-i", str(srt_path),
        "-map", "0:v:0", "-map", "0:a:0", "-map", "1:s:0",
        "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text",
        "-metadata:s:s:0", "language=eng",
        "-metadata:s:s:0", "title=English",
        "-movflags", "+faststart",
        str(OUT_MP4),
    ])

    final_dur = media_duration(OUT_MP4)
    size_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"SUCCESS: {OUT_MP4}")
    print(f"Duration: {final_dur:.2f}s ({final_dur/60:.2f} min) | Size: {size_mb:.2f} MB")


if __name__ == "__main__":
    main()
