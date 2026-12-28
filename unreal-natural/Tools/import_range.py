"""Resample USGS 3DEP elevations for the mountain mesh. This is an offline authoring step."""

import argparse
import hashlib
import struct
import zlib
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import Resampling, reproject, transform

DETAIL_SHA256 = "4b892a7221bc60f9b1ea55e700786bf526a769b4f9f71a1f6138ab1159bdf9a1"
REGION_SHA256 = "f0c67d4ee5e2ee67e652bd512c590f609ce3c5766a6d38a23fd460abb6804d73"
CRS = 26910
RADIUS = 7900
COLUMNS = 3072
RINGS = 416
EDGE = 320
CENTRE = (635600, 5397173)
AZIMUTH = 87
DATUM = 267.0


def read_source(path, digest):
    with path.open("rb") as fp:
        h = hashlib.sha256()
        for block in iter(lambda: fp.read(1024 * 1024), b""):
            h.update(block)
        if h.hexdigest() != digest:
            raise ValueError("Unexpected 3DEP edition: " + str(path))
    return rasterio.open(path)


def elevations(detail, region):
    # The two datasets have different projections and sampling intervals.
    # Align the seamless survey to the UTM grid before filling lidar voids.
    e, n = CENTRE
    half = RADIUS + 100
    npx = 2 * half // 8
    shape = (npx, npx)
    coarse = np.full(shape, np.nan, dtype="float32")
    coarse_transform = rasterio.transform.from_origin(e - half, n + half, 8, 8)
    with read_source(region, REGION_SHA256) as src:
        reproject(
            source=rasterio.band(src, 1),
            destination=coarse,
            dst_transform=coarse_transform,
            dst_crs=f"EPSG:{CRS}",
            dst_nodata=np.nan,
            resampling=Resampling.bilinear,
        )
    if not np.isfinite(coarse).all():
        raise ValueError("Incomplete regional elevation coverage")
    with read_source(detail, DETAIL_SHA256) as src:
        if src.crs.to_epsg() != CRS or src.res != (1.0, 1.0):
            raise ValueError("Expected the one metre UTM survey")
        fine = src.read(
            1, out_shape=(src.height // 2, src.width // 2), resampling=Resampling.average
        )
        fine[fine == src.nodata] = np.nan
        fine_transform = src.transform * rasterio.Affine.scale(2.0, 2.0)
    return (fine, fine_transform), (coarse, coarse_transform)


def sample(grid, east, north):
    a, t = grid
    u = (east - t.c) / t.a - 0.5
    v = (north - t.f) / t.e - 0.5
    x = np.clip(np.floor(u).astype(int), 0, a.shape[1] - 2)
    y = np.clip(np.floor(v).astype(int), 0, a.shape[0] - 2)
    dx, dy = u - x, v - y
    inside = (dx >= 0) & (dx <= 1) & (dy >= 0) & (dy <= 1)
    value = (1 - dy) * ((1 - dx) * a[y, x] + dx * a[y, x + 1]) + dy * (
        (1 - dx) * a[y + 1, x] + dx * a[y + 1, x + 1]
    )
    return np.where(inside, value, np.nan)


def surface(grids, east, north):
    fine, coarse = grids
    h = sample(fine, east, north)
    other = sample(coarse, east, north)
    # Blend over the last survey footprint at gaps and the edge of the tile.
    weight = np.zeros(h.shape)
    for de, dn in (
        (32, 0),
        (-32, 0),
        (0, 32),
        (0, -32),
        (16, 16),
        (-16, -16),
        (-16, 16),
        (16, -16),
    ):
        weight += np.isfinite(sample(fine, east + de, north + dn)) * 0.125
    weight = np.clip(2.0 * weight - 1.0, 0.0, 1.0)
    return np.where(np.isfinite(h), other + weight * (h - other), other)


def field(grids):
    # The inner square follows the model's existing perimeter vertex order.
    # Logarithmic range spacing preserves detail close to the valley.
    side = COLUMNS // 4
    t = 1.0 - 2.0 * np.arange(side) / side
    one = np.ones(side)
    x = np.concatenate([t, -one, -t, one])
    y = np.concatenate([one, t, -one, -t])
    edge = EDGE * np.hypot(x, y)
    angle = np.deg2rad(AZIMUTH) + np.arctan2(y, x)
    z = np.zeros((RINGS, COLUMNS), dtype="<i2")
    for start in range(0, RINGS, 32):
        stops = np.arange(start + 1, min(start + 32, RINGS) + 1)[:, None] / RINGS
        radius = edge * (RADIUS / edge) ** stops
        east = CENTRE[0] + radius * np.sin(angle)
        north = CENTRE[1] + radius * np.cos(angle)
        metres = surface(grids, east, north) - DATUM
        if not np.isfinite(metres).all() or np.max(abs(metres)) >= 3276.7:
            raise ValueError("Invalid relative elevation")
        z[start : start + 32] = np.rint(metres * 10)
    # Grid north and true north differ. Resolve the heading of the local +X
    # axis before computing the sun in the packaged game.
    e, n = CENTRE
    bearing = np.deg2rad(AZIMUTH)
    lon, lat = transform(CRS, 4269, [e, e + 100 * np.sin(bearing)], [n, n + 100 * np.cos(bearing)])
    true_azimuth = np.rad2deg(
        np.arctan2((lon[1] - lon[0]) * np.cos(np.deg2rad(lat[0])), lat[1] - lat[0])
    )
    data = (
        struct.pack("<4sII5f", b"DEM1", COLUMNS, RINGS, EDGE, RADIUS, lat[0], true_azimuth, DATUM)
        + z.tobytes()
    )
    return data + struct.pack("<I", zlib.crc32(data))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("detail", type=Path)
    parser.add_argument("region", type=Path)
    parser.add_argument(
        "-o",
        "--out",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "Survey" / "Range.bin",
    )
    args = parser.parse_args()
    result = field(elevations(args.detail, args.region))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(result)
    print(args.out, len(result), hashlib.sha256(result).hexdigest())


if __name__ == "__main__":
    main()
