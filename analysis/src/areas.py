"""Approximate centres of well-known Dubai areas, used only to give hotspots a readable name."""
import numpy as np

AREAS = [
    ("Deira", 25.2697, 55.3095), ("Bur Dubai", 25.2532, 55.2970), ("Al Karama", 25.2440, 55.3040),
    ("Oud Metha", 25.2350, 55.3150), ("Port Saeed", 25.2540, 55.3300), ("Hor Al Anz", 25.2760, 55.3400),
    ("Al Mamzar", 25.2930, 55.3420), ("Al Garhoud", 25.2440, 55.3470), ("Airport (DXB)", 25.2530, 55.3650),
    ("Al Qusais", 25.2780, 55.3780), ("Al Nahda", 25.2930, 55.3700), ("Al Twar", 25.2620, 55.3900),
    ("Muhaisnah", 25.2650, 55.4100), ("Al Rashidiya", 25.2280, 55.3900), ("Mirdif", 25.2200, 55.4200),
    ("Al Mizhar", 25.2450, 55.4500), ("Al Khawaneej", 25.2300, 55.4800), ("Al Warqa", 25.1950, 55.4150),
    ("International City", 25.1650, 55.4100), ("Dubai Silicon Oasis", 25.1220, 55.3800),
    ("Academic City", 25.1300, 55.4200), ("Al Awir", 25.1700, 55.5200), ("Ras Al Khor", 25.1800, 55.3650),
    ("Festival City", 25.2220, 55.3520), ("Al Jaddaf", 25.2200, 55.3300), ("Meydan / Nad Al Sheba", 25.1600, 55.3100),
    ("Trade Centre / DIFC", 25.2130, 55.2820), ("Downtown Dubai", 25.1972, 55.2744), ("Business Bay", 25.1850, 55.2650),
    ("Al Satwa", 25.2240, 55.2760), ("Jumeirah", 25.2050, 55.2450), ("Al Wasl", 25.1900, 55.2500),
    ("Al Quoz", 25.1450, 55.2300), ("Umm Suqeim", 25.1450, 55.2000), ("Al Barsha", 25.1100, 55.1950),
    ("Al Sufouh", 25.1000, 55.1650), ("Palm Jumeirah", 25.1124, 55.1390), ("Dubai Marina", 25.0800, 55.1400),
    ("JLT", 25.0700, 55.1450), ("Discovery Gardens", 25.0420, 55.1400), ("Jebel Ali", 25.0100, 55.0800),
    ("Dubai Investments Park", 24.9850, 55.1650), ("JVC / Al Barsha South", 25.0600, 55.2100),
    ("Sports City / Motor City", 25.0450, 55.2350), ("Arabian Ranches", 25.0550, 55.2700),
    ("Dubai South / Expo City", 24.9600, 55.1500), ("Al Maktoum Airport (DWC)", 24.8960, 55.1610),
    ("Hatta", 24.8000, 56.1200),
]
_LAT = np.array([a[1] for a in AREAS])
_LON = np.array([a[2] for a in AREAS])


def nearest_area(lat, lon, max_km=4.0):
    lat, lon = np.atleast_1d(lat).astype(float), np.atleast_1d(lon).astype(float)
    dy = (lat[:, None] - _LAT[None]) * 110.574
    dx = (lon[:, None] - _LON[None]) * 111.320 * np.cos(np.radians(25.1))
    d = np.hypot(dx, dy)
    i = d.argmin(axis=1)
    names = np.array([a[0] for a in AREAS])[i]
    return np.where(d[np.arange(len(i)), i] <= max_km, names, "Outskirts / highway")
