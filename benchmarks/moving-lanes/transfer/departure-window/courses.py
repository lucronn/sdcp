from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
BOOKS = json.loads((HERE/'participants.json').read_bytes())
COURSES = {'june': ('2029-06-15','bay-width-2029-06-15')}
for name, day in (('january','2030-01-18'),('february','2030-02-15'),('march','2030-03-15')):
    COURSES[name] = day, 'departure-window-' + day
