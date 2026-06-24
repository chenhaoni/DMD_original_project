
import os
import glob
import json
import time
import argparse
import ctypes as ct
from pathlib import Path
import numpy as np
from PIL import Image
from ALP4 import *

PROJECT_ROOT = Path(__file__).resolve().parents[2]
LIB_DIR = str(PROJECT_ROOT / "vendor" / "alp4")
ALP_VERSION = "4.3"

DEFAULT_EXTENSIONS = ('*.png', '*.bmp', '*.jpg', '*.jpeg', '*.tif', '*.tiff')

def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)

def list_image_files(folder, extensions, sort_files=True, file_prefix=None):
    files = []
    if file_prefix:
        pattern = f"{file_prefix}_*.png"
        files.extend(glob.glob(os.path.join(folder, pattern)))
    else:
        for ext in extensions:
            files.extend(glob.glob(os.path.join(folder, ext)))
    if sort_files:
        files.sort()
    return files

def resize_with_crop(img, target_w, target_h):
    src_w, src_h = img.size
    scale = max(target_w / src_w, target_h / src_h)
    new_w = int(round(src_w * scale))
    new_h = int(round(src_h * scale))
    img = img.resize((new_w, new_h), Image.NEAREST)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return img.crop((left, top, left + target_w, top + target_h))

def resize_with_fit(img, target_w, target_h):
    src_w, src_h = img.size
    scale = min(target_w / src_w, target_h / src_h)
    new_w = int(round(src_w * scale))
    new_h = int(round(src_h * scale))
    img_resized = img.resize((new_w, new_h), Image.NEAREST)
    canvas = Image.new("L", (target_w, target_h), 0)
    left = (target_w - new_w) // 2
    top = (target_h - new_h) // 2
    canvas.paste(img_resized, (left, top))
    return canvas

def resize_stretch(img, target_w, target_h):
    return img.resize((target_w, target_h), Image.NEAREST)

def maybe_resize(img, width, height, mode="crop"):
    if img.size == (width, height):
        return img
    if mode == "crop":
        return resize_with_crop(img, width, height)
    elif mode == "fit":
        return resize_with_fit(img, width, height)
    elif mode == "stretch":
        return resize_stretch(img, width, height)
    raise ValueError(f"Unknown RESIZE_MODE: {mode}")

def image_to_binary_uint8(path, width, height, threshold=128, invert=False, mode="crop"):
    with Image.open(path) as img_in:
        if img_in.size == (width, height) and img_in.mode == "1":
            arr_bool = np.asarray(img_in, dtype=bool)
            binary = arr_bool.astype(np.uint8) * 255
        else:
            img = img_in.convert("L")
            img = maybe_resize(img, width, height, mode=mode)
            arr = np.asarray(img, dtype=np.uint8)
            binary = np.zeros(arr.shape, dtype=np.uint8)
            binary[arr >= threshold] = 255
    if invert:
        np.bitwise_xor(binary, 255, out=binary)
    return binary

def scalar_id(x):
    return int(x.value) if hasattr(x, "value") else int(x)

def setup_low_level_alp_access(DMD):
    alp = DMD._ALPLib
    dev_id = scalar_id(DMD.ALP_ID)
    seq_id = scalar_id(DMD._lastDDRseq)

    alp.AlpSeqControl.argtypes = [ct.c_long, ct.c_long, ct.c_long, ct.c_long]
    alp.AlpSeqControl.restype = ct.c_long
    alp.AlpSeqInquire.argtypes = [ct.c_long, ct.c_long, ct.c_long, ct.POINTER(ct.c_long)]
    alp.AlpSeqInquire.restype = ct.c_long

    def check(ret, name):
        if ret != ALP_OK:
            raise RuntimeError(f"{name} failed, ret={ret}")

    def seq_control(control_type, value, name):
        ret = alp.AlpSeqControl(int(dev_id), int(seq_id), int(control_type), int(value))
        check(ret, name)

    def seq_inquire(inquire_type, name):
        out = ct.c_long()
        ret = alp.AlpSeqInquire(int(dev_id), int(seq_id), int(inquire_type), ct.byref(out))
        check(ret, name)
        return out.value

    return seq_control, seq_inquire

def configure_binary_high_speed_mode(seq_control, seq_inquire):
    seq_control(ALP_BITNUM, 1, "ALP_BITNUM")
    seq_control(ALP_BIN_MODE, ALP_BIN_UNINTERRUPTED, "ALP_BIN_MODE")
    _ = seq_inquire(ALP_BITNUM, "ALP_BITNUM")
    _ = seq_inquire(ALP_BIN_MODE, "ALP_BIN_MODE")

def configure_timing(DMD, seq_inquire, use_min_picture_time, requested_picture_time_us):
    min_picture_time = seq_inquire(ALP_MIN_PICTURE_TIME, "ALP_MIN_PICTURE_TIME")
    picture_time = min_picture_time if use_min_picture_time else max(int(requested_picture_time_us), int(min_picture_time))
    DMD.SetTiming(illuminationTime=ALP_DEFAULT, pictureTime=picture_time)
    return seq_inquire(ALP_PICTURE_TIME, "ALP_PICTURE_TIME")

def prepare_sequence_from_folder(dmd_w, dmd_h, image_dir, file_prefix, threshold, invert, resize_mode):
    files = list_image_files(image_dir, DEFAULT_EXTENSIONS, True, file_prefix=file_prefix)
    if len(files) == 0:
        raise RuntimeError(f"No sequence images found for prefix {file_prefix} in: {image_dir}")
    n_frames = len(files)
    frame_pixels = dmd_w * dmd_h
    total_bytes = n_frames * frame_pixels
    imgSeq = np.empty(total_bytes, dtype=np.uint8)

    for i, f in enumerate(files):
        frame = image_to_binary_uint8(f, dmd_w, dmd_h, threshold=threshold, invert=invert, mode=resize_mode)
        start = i * frame_pixels
        end = start + frame_pixels
        imgSeq[start:end] = frame.ravel(order="C")
    return imgSeq, n_frames, files

def run_once(command):
    image_dir = command["image_dir"]
    file_prefix = command.get("file_prefix")
    threshold = int(command.get("threshold", 128))
    invert = bool(command.get("invert_pattern", False))
    resize_mode = command.get("resize_mode", "fit")
    hold_seconds = float(command.get("hold_seconds", 2.0))
    use_min_picture_time = bool(command.get("use_min_picture_time", False))
    requested_picture_time_us = int(command.get("requested_picture_time_us", 40000))
    bit_depth = int(command.get("bit_depth", 1))

    DMD = ALP4(version=ALP_VERSION, libDir=LIB_DIR)
    DMD.Initialize()
    try:
        imgSeq, n_frames, files = prepare_sequence_from_folder(
            DMD.nSizeX, DMD.nSizeY, image_dir, file_prefix, threshold, invert, resize_mode
        )
        DMD.SeqAlloc(nbImg=n_frames, bitDepth=bit_depth)
        DMD.SeqPut(imgData=imgSeq)
        seq_control, seq_inquire = setup_low_level_alp_access(DMD)
        configure_binary_high_speed_mode(seq_control, seq_inquire)
        actual_picture_time = configure_timing(DMD, seq_inquire, use_min_picture_time, requested_picture_time_us)
        DMD.Run()
        time.sleep(hold_seconds)
        DMD.Halt()
        DMD.FreeSeq()

        meta = {
            "image_dir": image_dir,
            "file_prefix": file_prefix,
            "n_frames": n_frames,
            "hold_seconds": hold_seconds,
            "actual_picture_time_us": actual_picture_time,
            "loaded_examples": [os.path.basename(x) for x in files[:5]],
        }
        meta_path = os.path.join(image_dir, "dmd_upload_run_metadata.json")
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)

    finally:
        DMD.Free()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--command_json", required=True)
    args = parser.parse_args()
    with open(args.command_json, "r", encoding="utf-8") as f:
        command = json.load(f)
    run_once(command)

if __name__ == "__main__":
    main()
