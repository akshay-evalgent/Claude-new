"""Tests for the parts that need no models: storyboard rules, timing, captions, effects, mixing."""
import copy
import sys
import json
import os
import wave
from pathlib import Path

import numpy as np
import pytest

from shortgen import audio, captions, storyboard, timeline

EXAMPLE = Path(__file__).parent.parent / "examples" / "ice-king" / "storyboard.json"


def fake_voice(sb, tmp_path, seconds_per_word=0.3):
    """Stand-in for the voice stage: silent clips with evenly spaced words."""
    out = []
    for i, beat in enumerate(sb["beats"]):
        words = beat["text"].split()
        duration = len(words) * seconds_per_word + 0.1
        wav = tmp_path / f"b{i}.wav"
        with wave.open(str(wav), "wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(24000)
            tone = (np.sin(np.arange(int(duration * 24000)) * 0.05) * 8000).astype("<i2")
            wf.writeframes(tone.tobytes())
        out.append({"wav": str(wav), "duration": duration,
                    "words": [{"w": w, "start": j * seconds_per_word, "end": j * seconds_per_word + 0.25} for j, w in enumerate(words)]})
    return out


def test_example_storyboard_is_valid():
    sb = storyboard.load(EXAMPLE)
    info = storyboard.stats(sb)
    assert info["shots"] >= 20 and 120 <= info["words"] <= 240
    assert set(info["speakers"]) == {"narrator", "sailor", "customer"}


def test_until_must_be_in_the_line_and_in_order():
    base = json.loads(EXAMPLE.read_text())
    bad = copy.deepcopy(base)
    bad["beats"][0]["shots"][0]["until"] = "words that are not there"
    with pytest.raises(storyboard.StoryboardError, match="is not in the line"):
        storyboard.prepare(bad)
    bad = copy.deepcopy(base)
    bad["beats"][0]["shots"][0]["until"] = "pond water."
    with pytest.raises(storyboard.StoryboardError, match="leaving no words"):
        storyboard.prepare(bad)
    bad = copy.deepcopy(base)
    del bad["beats"][0]["shots"][0]["until"]
    with pytest.raises(storyboard.StoryboardError, match="needs `until`"):
        storyboard.prepare(bad)


def test_unknown_speaker_camera_and_cast_are_reported_together():
    bad = json.loads(EXAMPLE.read_text())
    bad["beats"][1]["who"] = "ghost"
    bad["beats"][1]["shots"][0]["camera"] = "spin"
    bad["beats"][1]["shots"][0]["cast"] = ["nobody"]
    with pytest.raises(storyboard.StoryboardError) as err:
        storyboard.prepare(bad)
    text = str(err.value)
    assert "ghost" in text and "spin" in text and "nobody" in text


def test_phrase_matching_ignores_case_and_punctuation():
    words = "It is 1806, in Boston. Frederic Tudor".split()
    assert storyboard.find_phrase_end(words, "in boston") == 4
    assert storyboard.find_phrase_end(words, "in Boston.", start=5) == -1


def test_timeline_is_gapless_and_cuts_between_words(tmp_path):
    sb = storyboard.load(EXAMPLE)
    tl = timeline.build(sb, fake_voice(sb, tmp_path))
    shots = tl["shots"]
    assert shots[0]["first_frame"] == 0
    for a, b in zip(shots, shots[1:]):
        assert a["first_frame"] + a["frames"] == b["first_frame"]
    assert shots[-1]["first_frame"] + shots[-1]["frames"] == tl["frames"]
    assert shots[-1]["out"] == "cut"
    # the first shot ends after "ship" (fifth word, ends at 4*0.3+0.25) and no later than "with" starts at 1.5
    assert 1.45 <= shots[0]["end"] <= 1.5
    assert len(tl["graphics"]) == 3
    assert all(g["end"] > g["start"] for g in tl["graphics"])


def test_caption_groups_are_short_and_do_not_overlap(tmp_path):
    sb = storyboard.load(EXAMPLE)
    tl = timeline.build(sb, fake_voice(sb, tmp_path))
    groups = captions.group_words(tl["words"])
    assert " ".join(g["text"] for g in groups) == " ".join(b["text"] for b in sb["beats"])
    for g in groups:
        assert len(g["text"].split()) <= captions.MAX_WORDS
        assert g["show_end"] > g["show_start"]
    for a, b in zip(groups, groups[1:]):
        assert a["show_end"] <= b["show_start"] + 1e-6
    ass = captions.build_ass(tl, {"caption": "Poppins ExtraBold", "title": "DM Serif Display"})
    assert ass.count("Dialogue:") == len(groups) + 3
    assert "1806\\NBOSTON" in ass


def test_effects_are_finite_and_mix_matches_video_length(tmp_path):
    for name, make in audio.SFX.items():
        clip = make()
        assert np.isfinite(clip).all() and 0.2 < np.abs(clip).max() <= 1.6, name
    sb = storyboard.load(EXAMPLE)
    tl = timeline.build(sb, fake_voice(sb, tmp_path))
    events = audio.place_sfx(tl, captions.group_words(tl["words"]))
    assert {e["name"] for e in events} == {"whoosh", "tick", "pop", "ding"}
    assert audio.place_sfx(tl, captions.group_words(tl["words"]), density=0) == []
    info = audio.mix(tl, events, tmp_path / "mix.wav")
    with wave.open(str(tmp_path / "mix.wav")) as wf:
        assert wf.getframerate() == 48000 and wf.getnchannels() == 2
        assert abs(wf.getnframes() / 48000 - tl["duration"]) < 0.01
    assert info["bed"] == "pad" and info["peak"] <= 0.89


def test_upsample_doubles_length_and_keeps_pitch():
    t = np.arange(2400) / 24000
    up = audio.upsample2(np.sin(2 * np.pi * 1000 * t).astype(np.float32))
    assert len(up) == 4800
    spectrum = np.abs(np.fft.rfft(up))
    assert abs(np.argmax(spectrum) * 48000 / 4800 - 1000) < 15


def _raw():
    return json.loads(EXAMPLE.read_text())


def test_every_character_shot_acts():
    sb = storyboard.load(EXAMPLE)
    for shot in storyboard.all_shots(sb):
        if shot["cast"]:
            assert shot.get("expression"), f"{shot['id']} has characters but no expression"
    assert sum(1 for s in storyboard.all_shots(sb) if s.get("then")) >= 4


def test_places_base_expression_and_then_are_checked():
    bad = _raw()
    bad["characters"]["tudor_old"]["base"] = "nobody"
    shot = bad["beats"][0]["shots"][0]
    shot["place"] = "moon"
    shot["expression"] = {"sailor": "grin"}
    bad["beats"][3]["shots"][0]["then"] = {"at": 0.95, "expression": "scream"}
    bad["beats"][4]["shots"][0]["then"] = {}
    with pytest.raises(storyboard.StoryboardError) as err:
        storyboard.prepare(bad)
    text = str(err.value)
    for part in ("`base`", "place 'moon'", "expression for 'sailor'", "then.at", "`then` needs"):
        assert part in text


def test_guided_prompt_names_references_in_order():
    sb = storyboard.load(EXAMPLE)
    shot = next(s for s in storyboard.all_shots(sb) if len(s["cast"]) == 2 and s.get("place"))
    refs = storyboard.references(sb, shot)
    assert refs == [("character", "tudor"), ("character", "barkeeper"), ("place", "bar")]
    prompt = storyboard.guided_prompt(sb, shot)
    assert "reference image 1: Frederic Tudor" in prompt and "reference image 3" in prompt
    assert "barkeeper: suspicious squint" in prompt and "Keep each character's face" in prompt
    assert "same framing" in storyboard.then_prompt(sb, shot)


def test_then_image_swaps_in_on_the_camera_path(tmp_path):
    import cv2

    from shortgen import motion

    a, b = tmp_path / "a.png", tmp_path / "b.png"
    cv2.imwrite(str(a), np.zeros((240, 135, 3), np.uint8))
    cv2.imwrite(str(b), np.full((240, 135, 3), 255, np.uint8))
    entry = {"camera": "push_in", "frames": 20}
    source = motion.CameraSource(a, entry, (90, 160), 24, then_image=b, then_at=0.5)
    assert source.frame(0, 20).mean() == 0 and source.frame(19, 20).mean() == 255
    assert source.framing(1.0).mean() == 0 and source.framing(1.0, end_state=True).mean() == 255


def test_clip_choice_and_prompt():
    from shortgen import motion

    sb = storyboard.load(EXAMPLE)
    shots = storyboard.all_shots(sb)
    assert sum(motion.wants_clip(s, "then") for s in shots) == sum(1 for s in shots if s.get("then"))
    assert sum(motion.wants_clip(s, "all") for s in shots) == len(shots)
    sailor = next(s for s in shots if s.get("then") and s["cast"] == ["sailor"])
    prompt = motion.clip_prompt(sb, sailor)
    assert "cheeks puffed" in prompt and "Then, in one snappy cartoon beat: screaming" in prompt


def test_cli_backend_lists_match_modules():
    from shortgen import cli, images, motion

    assert cli.IMAGE_BACKENDS == list(images.BACKENDS)
    assert cli.MOTION_BACKENDS == list(motion.BACKENDS)


def test_kaggle_bootstrap_unpacks_and_runs(tmp_path, monkeypatch):
    """The script sent to Kaggle unpacks the package and the job files, then runs the command."""
    from shortgen import kaggle

    captured = {}

    def fake(*args, check=True, stderr=False):
        if args[:2] == ("kernels", "push"):
            folder = Path(args[3])
            captured["script"] = (folder / "run.py").read_text()
            captured["meta"] = json.loads((folder / "kernel-metadata.json").read_text())
            return "Kernel version 1 successfully pushed."
        return 'x has status "KernelWorkerStatus.ERROR"'

    monkeypatch.setattr(kaggle, "_kaggle", fake)
    monkeypatch.setattr(kaggle, "username", lambda: "someone")
    monkeypatch.setattr(kaggle, "POLL_SECONDS", 0)
    with pytest.raises(RuntimeError):
        command = ("python -m shortgen check storyboard.json && python -c \"from shortgen import models; "
                   "print('source', models.source(models.KLEIN, 'model_index.json'))\"")
        kaggle.run("t", {"storyboard.json": EXAMPLE}, command, tmp_path, log=lambda m: None, sources=["klein"])
    meta = captured["meta"]
    assert meta["id"] == "someone/shortgen-t" and meta["is_private"] and meta["enable_gpu"]
    # GPU notebooks run offline and read the download notebooks' output
    assert not meta["enable_internet"] and meta["kernel_sources"] == ["someone/shortgen-klein"]
    saved = tmp_path / "input" / "shortgen-klein" / "shortgen-models"
    (saved / "black-forest-labs--FLUX.2-klein-4B").mkdir(parents=True)
    (saved / "black-forest-labs--FLUX.2-klein-4B" / "model_index.json").write_text("{}")
    (tmp_path / "input" / "shortgen-klein" / "shortgen-wheels").mkdir()
    script = (captured["script"].replace("/kaggle/working", str(tmp_path / "kw")).replace("/kaggle/input", str(tmp_path / "input"))
              .replace("pip install", "true pip install"))
    (tmp_path / "run.py").write_text(script)
    import subprocess
    proc = subprocess.run([sys.executable, str(tmp_path / "run.py")], capture_output=True, text=True)
    assert "SHORTGEN EXIT 0" in proc.stdout and "OK:" in proc.stdout, proc.stdout + proc.stderr
    assert f"source {saved / 'black-forest-labs--FLUX.2-klein-4B'}" in proc.stdout, proc.stdout


def test_saved_models_are_found_per_file(tmp_path, monkeypatch):
    """A repository split over several download notebooks is found by the file each lookup needs."""
    from shortgen import models

    a, b = tmp_path / "a" / "shortgen-models", tmp_path / "b" / "shortgen-models"
    (a / "Wan-AI--Wan2.2-I2V-A14B-Diffusers" / "vae").mkdir(parents=True)
    (b / "Wan-AI--Wan2.2-I2V-A14B-Diffusers" / "text_encoder").mkdir(parents=True)
    monkeypatch.setenv("SHORTGEN_MODELS", f"{a}{os.pathsep}{b}")
    assert models.source(models.WAN, "vae") == str(a / "Wan-AI--Wan2.2-I2V-A14B-Diffusers")
    assert models.source(models.WAN, "text_encoder") == str(b / "Wan-AI--Wan2.2-I2V-A14B-Diffusers")
    assert models.source(models.KLEIN, "model_index.json") == models.KLEIN
    monkeypatch.delenv("SHORTGEN_MODELS")
    assert models.upscaler_weights() is None


def test_gpu_wan_frame_counts():
    from shortgen.gpu_wan import num_frames

    assert num_frames(0.5) == 17 and num_frames(2.0) == 33 and num_frames(2.3) == 37 and num_frames(9) == 81
    assert all((num_frames(s / 10) - 1) % 4 == 0 for s in range(1, 80))


def test_kaggle_clip_batches_stay_under_the_size_limit(tmp_path):
    """Clip frames travel inside the notebook script, so the clips are split to keep each script small."""
    from shortgen import kaggle

    files = {}
    for i in range(6):
        path = tmp_path / f"f{i}.bin"
        path.write_bytes(os.urandom(40_000))
        files[f"ends/f{i}.bin"] = path
    jobs = [{"id": f"s{i}", "a": f"ends/f{i}.bin", "b": f"ends/f{i + 1}.bin"} for i in range(5)]
    base = len(kaggle._payload({}))
    groups = kaggle.batches(jobs, files, {}, limit=base + 170_000)
    assert [job["id"] for group in groups for job in group] == [job["id"] for job in jobs]
    assert len(groups) > 1
    for group in groups:
        names = {n for job in group for n in (job["a"], job["b"])}
        assert len(kaggle._payload({n: files[n] for n in names})) <= base + 170_000


def test_fast_cameras_land_early_and_stay_on_the_picture():
    from shortgen import motion

    out, canvas = (1080, 1920), (1350, 2400)
    for cam in motion.FAST + ("shake", "dutch_in"):
        assert cam in storyboard.CAMERAS
        rects = [motion.camera_rect(cam, i / 47, out, canvas, 2.0, (0.5, 0.4)) for i in range(48)]
        assert all(len(r) == 4 for r in rects), cam
        for z, cx, cy, _ in rects:  # the frame stays (almost) inside the canvas: at most a sliver of reflected border
            assert cx - out[0] * z / 2 > -0.05 * out[0] and cx + out[0] * z / 2 < canvas[0] + 0.05 * out[0], cam
            assert cy - out[1] * z / 2 > -0.05 * out[1] and cy + out[1] * z / 2 < canvas[1] + 0.05 * out[1], cam
    # a snap zoom does most of its travel in the first fifth of the shot
    z = [motion.camera_rect("snap_in", p, out, canvas, 2.0)[0] for p in (0.0, 0.2, 1.0)]
    assert (z[0] - z[1]) > 0.85 * (z[0] - z[2])


def test_fast_moves_are_blurred_and_the_flash_peaks_on_the_cut(tmp_path):
    import cv2
    import numpy as np

    from shortgen import motion, render

    rng = np.random.default_rng(0)
    still = tmp_path / "s.png"
    cv2.imwrite(str(still), (rng.random((300, 170, 3)) * 255).astype(np.uint8))
    snap = motion.CameraSource(still, {"camera": "snap_in", "frames": 24}, (108, 192), 24)
    calm = motion.CameraSource(still, {"camera": "static", "frames": 24}, (108, 192), 24)
    # blur smooths the noise: a fast frame has less pixel-to-pixel contrast than a still one
    assert np.abs(np.diff(snap.frame(1, 24).astype(int), axis=1)).mean() < 0.8 * np.abs(np.diff(calm.frame(1, 24).astype(int), axis=1)).mean()
    frame = np.zeros((10, 10, 3), np.uint8)
    assert render.flash(frame, 0.5).mean() > 200 and render.flash(frame, 0.0).mean() < 5


def test_fast_cameras_bring_their_own_sounds():
    shots = [{"start": 0.0, "end": 1.0, "camera": "push_in", "out": "cut"},
             {"start": 1.0, "end": 2.0, "camera": "crash_zoom", "out": "flash"},
             {"start": 2.0, "end": 3.0, "camera": "snap_in", "out": "cut"}]
    names = [e["name"] for e in audio.place_sfx({"shots": shots, "graphics": []}, [])]
    assert names.count("hit") == 2 and "swish" not in names  # the flash's hit stands in for the snap's swish


def _depth_scene(tmp_path):
    """A still with a near square on a far background, and its cached depth map (so no model is loaded)."""
    import cv2

    rng = np.random.default_rng(1)
    img = (rng.random((320, 180, 3)) * 120).astype(np.uint8)
    img[120:200, 50:130] = (40, 200, 240)
    depth = np.full((320, 180), 0.1, np.float32)
    depth[120:200, 50:130] = 0.9
    still = tmp_path / "scene.png"
    cv2.imwrite(str(still), img)
    cv2.imwrite(str(still.with_suffix(".depth.png")), (depth * 65535).astype(np.uint16))
    return still


def test_depth_camera_moves_near_things_further_than_far_ones(tmp_path):
    from shortgen import depth

    still = _depth_scene(tmp_path)
    shot = {"camera": "rush_right", "frames": 24, "focus": (0.5, 0.15)}  # focus on the far background
    cam = depth.DepthCameraSource(still, shot, (90, 160), 24, dof=0, haze=0)
    flat = cam.rect(0.0)
    x, y, d = cam._maps(0.0)
    # with no depth the source would be a plain affine of the output grid; the near square is displaced more
    bx = flat[1] + flat[0] * cam.u
    near, far = d > 0.6, d < 0.2
    assert near.any() and far.any()
    assert np.abs(x - bx)[near].mean() > 2 * np.abs(x - bx)[far].mean()
    frame = cam.frame(0, 24)
    assert frame.shape == (160, 90, 3) and frame.dtype == np.uint8


def test_depth_finish_blurs_out_of_focus_and_hazes_far():
    from shortgen import depth

    rng = np.random.default_rng(2)
    frame = (rng.random((100, 100, 3)) * 255).astype(np.uint8)
    d = np.zeros((100, 100), np.float32)
    d[:, 50:] = 1.0
    out = depth.finish(frame, d, focus_depth=1.0, dof=1.0, haze=0.3, haze_colour=(200, 200, 200))
    contrast = lambda a: np.abs(np.diff(a.astype(int), axis=1)).mean()
    assert contrast(out[:, 5:45]) < 0.5 * contrast(out[:, 55:95])  # far half soft, focused half sharp
    assert abs(out[:, 55:95].astype(int) - frame[:, 55:95]).mean() < 2  # the focused near half is left alone
    assert out[:, 5:45].mean() > frame[:, 5:45].mean()  # haze lifts the far half toward its light colour


def test_film_look_keeps_size_and_moves_grain():
    from shortgen.look import Look

    look = Look(108, 192)
    frame = np.full((192, 108, 3), 128, np.uint8)
    frame[20:40, 40:60] = 255  # a light
    a, b = look(frame, 0), look(frame, 1)
    assert a.shape == frame.shape and a.dtype == np.uint8
    assert not np.array_equal(a, b)  # grain changes from frame to frame
    assert a[96, 54].mean() > a[188, 4].mean()  # vignette: middle brighter than a corner
