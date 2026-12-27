"""Measure fixed image regions using video presentation timestamps."""
import argparse
import csv
from pathlib import Path

import numpy as np


def sample(image, x, y, radius):
    h, w, _ = image.shape
    if radius < 0 or not (radius <= x < w-radius and radius <= y < h-radius):
        raise ValueError("Región fuera de imagen")
    pixels = image[y-radius:y+radius+1, x-radius:x+radius+1].reshape(-1,3)
    rgb = pixels.mean(axis=0)
    return (*rgb, * (rgb / max(rgb.sum(), 1e-9)), (pixels.max(axis=1)>=250).mean())


def measure(path, points, radius):
    import av
    from PIL import Image
    out = Path(str(path) + (".csv" if points else ".png"))
    peak = start = None
    with av.open(str(path)) as video, out.open("xb" if not points else "x") as stream:
        if points:
            writer = csv.writer(stream)
            writer.writerow("seconds,x,y,R,G,B,r,g,b,clipped_fraction".split(","))
        for frame in video.decode(video=0):
            if frame.time is None:
                raise ValueError("Falta la marca temporal")
            if start is None:
                start = frame.time
            image = frame.to_ndarray(format="rgb24")
            if not points:
                if peak is None:
                    peak = image.copy()
                np.maximum(peak, image, out=peak)
            for x,y in points or []:
                writer.writerow([frame.time-start, x,y,*sample(image,x,y,radius)])
        if start is None:
            raise ValueError("Vídeo vacío")
        if not points:
            Image.fromarray(peak).save(stream, format="PNG")
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--point", type=int, nargs=2, action="append")
    parser.add_argument("--radius", type=int, default=3)
    args = parser.parse_args()
    print(measure(args.video, args.point, args.radius))
