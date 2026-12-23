"""Experimental sector geometry, SI units, true north; not wired into live alerts."""
from dataclasses import dataclass
from math import atan2, degrees, hypot, isfinite


def bearing_deg(east_m: float, north_m: float) -> float | None:
    if not all(isfinite(x) for x in (east_m, north_m)):
        raise ValueError('nonfinite position')
    return degrees(atan2(east_m, north_m)) % 360 if east_m or north_m else None


@dataclass(frozen=True)
class View:
    azimuth_deg: float | None
    elevation_deg: float
    horizontal_m: float
    slant_m: float


def view(east_m: float, north_m: float, up_m: float) -> View:
    if not all(isfinite(x) for x in (east_m, north_m, up_m)):
        raise ValueError('nonfinite position')
    h = hypot(east_m, north_m)
    if h == 0 and up_m == 0:
        raise ValueError('coincident observer and target')
    return View(bearing_deg(east_m, north_m), degrees(atan2(up_m, h)), h, hypot(h, up_m))


@dataclass(frozen=True)
class Arc:
    center_deg: float
    width_deg: float

    def __post_init__(self):
        if not (isfinite(self.center_deg) and 0 <= self.center_deg < 360 and
                isfinite(self.width_deg) and 0 < self.width_deg <= 360):
            raise ValueError('invalid arc')

    def includes(self, azimuth: float | None) -> bool:
        if azimuth is None:
            return self.width_deg == 360  # conservative at zenith: directional view unknown
        return abs((azimuth - self.center_deg + 180) % 360 - 180) <= self.width_deg / 2 + 1e-10


@dataclass(frozen=True)
class Mask:
    arc: Arc
    obstruction_elevation_deg: float

    def __post_init__(self):
        if not 0 <= self.obstruction_elevation_deg <= 90:
            raise ValueError('invalid mask elevation')


@dataclass(frozen=True)
class Sector:
    arc: Arc
    max_horizontal_m: float
    max_height_m: float
    min_elevation_deg: float = 0
    masks: tuple[Mask, ...] = ()

    def __post_init__(self):
        if not (isfinite(self.max_horizontal_m) and self.max_horizontal_m > 0 and
                isfinite(self.max_height_m) and self.max_height_m > 0 and
                0 <= self.min_elevation_deg <= 90):
            raise ValueError('invalid sector')

    def contains(self, east_m: float, north_m: float, up_m: float) -> bool:
        if up_m < 0 or up_m > self.max_height_m:
            return False
        if east_m == north_m == up_m == 0:
            return False
        v = view(east_m, north_m, up_m)
        return (self.arc.includes(v.azimuth_deg) and v.horizontal_m <= self.max_horizontal_m
                and v.elevation_deg >= self.min_elevation_deg
                and not any(m.arc.includes(v.azimuth_deg) and
                            v.elevation_deg <= m.obstruction_elevation_deg for m in self.masks))
