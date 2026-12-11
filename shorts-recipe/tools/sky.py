"""sky.py <lat> <lon> <local datetime> <utc offset h> : sun and moon positions (alt/az), moon phase and illuminated fraction,
plus rise/set times, for placing a physically correct sun and moon in a scene. Uses PyEphem (pip install ephem)."""
import sys, math, json, ephem
lat, lon, when, off = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
o = ephem.Observer(); o.lat, o.lon = lat, lon; o.elevation = 20; o.pressure = 1010
o.date = ephem.Date(ephem.Date(when.replace('T', ' ')) - off * ephem.hour)
sun, moon = ephem.Sun(o), ephem.Moon(o)
deg = lambda a: round(math.degrees(a), 2)
loc = lambda d: str(ephem.Date(d + off * ephem.hour))
def safe(f):
    try: return f()
    except (ephem.AlwaysUpError, ephem.NeverUpError) as e: return type(e).__name__
prev_new = ephem.previous_new_moon(o.date); age = o.date - prev_new
out = {'where': [lat, lon], 'local': when, 'sun': {'alt': deg(sun.alt), 'az': deg(sun.az)},
       'moon': {'alt': deg(moon.alt), 'az': deg(moon.az), 'illum_pct': round(moon.phase, 1), 'age_days': round(age, 2),
                'rise_local': safe(lambda: loc(o.next_rising(ephem.Moon()) if moon.alt < 0 else o.previous_rising(ephem.Moon()))), 'set_local': safe(lambda: loc(o.next_setting(ephem.Moon()))),
                'sun_moon_sep_deg': deg(ephem.separation(sun, moon))},
       'sunrise_local': loc(o.next_rising(ephem.Sun())), 'sunset_local': loc(o.previous_setting(ephem.Sun()))}
print(json.dumps(out, indent=1))
