"""Convert between map points, latitude/longitude and directions on the Moon."""
import numpy as np

from .terrain import R_MOON


def to_map(lat_deg: float, lon_deg: float) -> tuple[float, float]:
    """Latitude and east longitude to south polar stereographic x, y in metres."""
    rho = 2 * R_MOON * np.tan(np.radians(90 + lat_deg) / 2)
    lon = np.radians(lon_deg)
    return float(rho * np.sin(lon)), float(rho * np.cos(lon))


def to_latlon(x: float, y: float) -> tuple[float, float]:
    colat = 2 * np.arctan(np.hypot(x, y) / (2 * R_MOON))
    return float(np.degrees(colat) - 90), float(np.degrees(np.arctan2(x, y)) % 360)


def local_axes(x: float, y: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Unit vectors up, north and east at a map point, in the Moon-fixed frame."""
    lat, lon = np.radians(to_latlon(x, y))
    up = np.array([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)])
    east = np.array([-np.sin(lon), np.cos(lon), 0.0])
    return up, np.cross(up, east), east
