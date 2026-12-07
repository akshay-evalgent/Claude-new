"""Command line: shortgen check | write | make."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from . import storyboard as sbmod

# kept in step with images.BACKENDS and motion.BACKENDS (tests check), so --help needs no heavy imports
IMAGE_BACKENDS = ["placeholder", "sd-cpu", "cpu-klein", "hf-klein", "kaggle-klein", "flux2-klein"]
MOTION_BACKENDS = ["camera", "depth", "hf-wan", "kaggle-wan", "wan"]


def _log(msg: str) -> None:
    print(msg, flush=True)


def cmd_check(args) -> int:
    sb = sbmod.load(args.storyboard)
    info = sbmod.stats(sb)
    _log(f"OK: {info['beats']} beats, {info['shots']} shots, {info['words']} words "
         f"(about {info['words'] / 2.6:.0f}s of speech), speakers: {', '.join(info['speakers'])}")
    return 0


def cmd_write(args) -> int:
    from .write import draft

    sb = draft(args.topic, args.model, args.host, args.seconds, log=_log)
    Path(args.out).write_text(json.dumps(sb, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    _log(f"wrote {args.out}. Read it and check every fact before you render it.")
    return 0


def cmd_images(args) -> int:
    """Only the pictures: used on the GPU machine by the Kaggle backend, and handy for trying looks."""
    from . import images

    sb = sbmod.load(args.storyboard)
    build = Path(args.build)
    stills = images.ensure_images(sb, build, args.images, log=_log, seed=args.seed, model=args.image_model)
    _log(f"images: {len(stills)} pictures, overview in {images.contact_sheet(sb, stills, build / 'contact_sheet.jpg')}")
    return 0


def cmd_make(args) -> int:
    from . import audio, captions, fonts, images, motion, render, timeline as tl, voice

    started = time.time()
    path = Path(args.storyboard)
    sb = sbmod.load(path)
    name = path.parent.name if path.stem == "storyboard" else path.stem
    build = Path(args.build) if args.build else Path("build") / name
    build.mkdir(parents=True, exist_ok=True)
    out = Path(args.out) if args.out else build / f"{build.name}.mp4"

    _log("voice: speaking the lines")
    voiced = voice.synth_beats(sb, build / "voice", speed=args.speed, log=_log)
    timeline = tl.build(sb, voiced)
    (build / "timeline.json").write_text(json.dumps(timeline, indent=1))
    _log(f"timeline: {timeline['duration']:.1f}s, {len(timeline['shots'])} shots, "
         f"mean shot {timeline['duration'] / len(timeline['shots']):.2f}s")
    for warning in timeline["warnings"]:
        _log(f"  note: {warning}")
    if args.stop_after == "voice":
        return 0

    stills = images.ensure_images(sb, build, args.images, log=_log, seed=args.seed, model=args.image_model)
    sheet = images.contact_sheet(sb, stills, build / "contact_sheet.jpg")
    _log(f"images: {len(stills)} key frames, overview in {sheet}")
    if args.stop_after == "images":
        return 0

    out_size = (timeline["width"], timeline["height"])
    shot_info = {s["id"]: s for s in sbmod.all_shots(sb)}

    def camera(entry):
        then = shot_info[entry["id"]].get("then")
        kind = motion.CameraSource
        if args.motion == "depth":
            from .depth import DepthCameraSource as kind
        return kind(stills[entry["id"]], {**entry, "cast": shot_info[entry["id"]].get("cast", [])}, out_size, timeline["fps"],
                    then_image=stills.get(f"{entry['id']}_then") if then else None,
                    then_at=then["at"] if then else 0.45)

    if args.motion == "wan":
        options = {"seed": args.seed}
        if args.video_model:
            options["model"] = args.video_model
        clips = motion.wan_clips(sb, timeline, stills, build, log=_log, **options)
        sources = [motion.ClipSource(clips[s["id"]], out_size, chained=s["out"] == "chain") for s in timeline["shots"]]
    elif args.motion in ("hf-wan", "kaggle-wan"):
        make_clips = motion.hosted_clips if args.motion == "hf-wan" else motion.kaggle_clips
        clips = make_clips(sb, timeline, stills, build, log=_log, seed=args.seed, animate=args.animate)
        sources = [motion.ClipSource(clips[s["id"]], out_size, chained=s["out"] == "chain") if clips.get(s["id"]) else camera(s)
                   for s in timeline["shots"]]
        fallback = sum(1 for s in timeline["shots"] if not clips.get(s["id"]))
        if fallback:
            _log(f"motion: {fallback} shots use camera moves instead of animation")
    else:
        if args.motion == "depth":
            _log("motion: depth maps for the stills (Depth Anything V2 Small)")
        sources = [camera(s) for s in timeline["shots"]]

    fonts_dir, font_names = fonts.ensure(log=_log)
    (build / "captions.ass").write_text(captions.build_ass(timeline, font_names), encoding="utf-8")
    groups = captions.group_words(timeline["words"])
    events = audio.place_sfx(timeline, groups, density=args.sfx)
    mixed = audio.mix(timeline, events, build / "mix.wav", music=args.music or sb.get("music"), bed=args.bed)
    _log(f"sound: {mixed['sfx']} effects, bed: {mixed['bed']}")

    post = None
    if (args.look or ("film" if args.motion == "depth" else "none")) == "film":
        from .look import Look

        post = Look(*out_size)
    _log("render: drawing frames and encoding")
    render.encode(timeline, sources, build, "captions.ass", build / "mix.wav", out, fonts_dir, log=_log, post=post)
    _log(f"done in {time.time() - started:.0f}s: {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="shortgen", description="Storyboard JSON to a narrated, captioned vertical cartoon short.")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="validate a storyboard file")
    check.add_argument("storyboard")
    check.set_defaults(func=cmd_check)

    write = sub.add_parser("write", help="draft a storyboard for a topic with a local model (Ollama)")
    write.add_argument("topic")
    write.add_argument("-o", "--out", default="storyboard.json")
    write.add_argument("--model", default="gemma3:12b", help="any model you have pulled in Ollama")
    write.add_argument("--host", default="http://localhost:11434")
    write.add_argument("--seconds", type=int, default=75)
    write.set_defaults(func=cmd_write)

    pics = sub.add_parser("images", help="make only the pictures")
    pics.add_argument("storyboard")
    pics.add_argument("--build", required=True)
    pics.add_argument("--images", choices=IMAGE_BACKENDS, default="placeholder")
    pics.add_argument("--image-model")
    pics.add_argument("--seed", type=int, default=0)
    pics.set_defaults(func=cmd_images)

    make = sub.add_parser("make", help="render the video")
    make.add_argument("storyboard")
    make.add_argument("--build", help="working folder (default: build/<name>)")
    make.add_argument("--out", help="output MP4 (default: <build>/<name>.mp4)")
    make.add_argument("--images", choices=IMAGE_BACKENDS, default="placeholder")
    make.add_argument("--motion", choices=MOTION_BACKENDS, default="camera")
    make.add_argument("--look", choices=["none", "film"],
                      help="film: bloom, light rays, a filmic grade, vignette and grain (the default with --motion depth)")
    make.add_argument("--animate", choices=["all", "characters", "then"], default="all",
                      help="with --motion hf-wan or kaggle-wan, which shots the video model animates (the rest use camera moves): "
                           "all, shots with characters, or only shots whose acting changes")
    make.add_argument("--image-model", help="override the image model id")
    make.add_argument("--video-model", help="override the video model id")
    make.add_argument("--speed", type=float, default=1.0, help="speaking speed")
    make.add_argument("--seed", type=int, default=0)
    make.add_argument("--sfx", type=float, default=1.0, help="how many effects: 0 none, 1 normal, 2 busy")
    make.add_argument("--bed", choices=["pad", "none"], default="pad", help="built-in quiet backing bed when no music file is given")
    make.add_argument("--music", help="a music file to loop quietly under the voice")
    make.add_argument("--stop-after", choices=["voice", "images"], help="stop early to review")
    make.set_defaults(func=cmd_make)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (sbmod.StoryboardError, RuntimeError, ValueError) as exc:
        print(f"shortgen: {exc}", file=sys.stderr)
        return 1
