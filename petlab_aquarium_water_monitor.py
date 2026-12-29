"""Aquarium Water Monitor - parameter health and stocking checks."""
from dataclasses import dataclass

RANGES = {  # parameter: (ideal_low, ideal_high, unit, critical_low, critical_high)
    "pH": (6.5, 7.5, "", 6.0, 8.5),
    "ammonia_ppm": (0.0, 0.25, "ppm", None, 0.5),
    "nitrite_ppm": (0.0, 0.25, "ppm", None, 0.5),
    "nitrate_ppm": (0.0, 40.0, "ppm", None, 80.0),
    "temp_c": (24.0, 27.0, "C", 20.0, 30.0),
    "hardness_dgh": (4.0, 12.0, "dGH", 2.0, 20.0),
}

@dataclass
class Tank:
    name: str
    gallons: float
    readings: dict
    fish: list  # (species, count, adult_inches)

    @property
    def litres(self): return self.gallons * 3.785

def check_parameter(name, value):
    lo, hi, unit, crit_lo, crit_hi = RANGES[name]
    if (crit_lo is not None and value < crit_lo) or (crit_hi is not None and value > crit_hi):
        return "CRITICAL", 0
    if lo <= value <= hi:
        return "ideal", 100
    # Score decays with distance outside ideal band
    span = max(hi - lo, 0.1)
    dist = (lo - value) if value < lo else (value - hi)
    return "warning", max(20, 100 - int(60 * dist / span))

def stocking(tank):
    total_inches = sum(count * inches for _, count, inches in tank.fish)
    ratio = total_inches / tank.gallons if tank.gallons else 0
    status = "overstocked" if ratio > 1 else "well stocked" if ratio > 0.6 else "lightly stocked"
    return total_inches, ratio, status

def water_change(tank, scores):
    nitrate = tank.readings.get("nitrate_ppm", 0)
    if any(s == "CRITICAL" for s, _ in scores.values()) or nitrate > 60:
        return 50, "immediately, then retest in 24h"
    if nitrate > 40:
        return 30, "within 24 hours"
    return 20, "weekly routine"

def report(tank):
    print(f"=== {tank.name}: {tank.gallons} gal ({tank.litres:.0f} L) ===")
    scores = {}
    for param, value in tank.readings.items():
        status, pts = check_parameter(param, value)
        scores[param] = (status, pts)
        print(f"  {param:14s} {value:>6} {RANGES[param][2]:4s} {status:8s} score {pts}")
    overall = sum(p for _, p in scores.values()) / len(scores)
    inches, ratio, status = stocking(tank)
    pct, when = water_change(tank, scores)
    print(f"  Overall water score: {overall:.0f}/100")
    print(f"  Fish: {tank.fish} -> {inches:.0f} inches, {ratio:.2f} in/gal ({status})")
    print(f"  Water change: {pct}% ({tank.litres*pct/100:.0f} L) {when}")
    print()

if __name__ == "__main__":
    report(Tank("Community Tank", 20,
                {"pH": 7.0, "ammonia_ppm": 0.0, "nitrite_ppm": 0.0, "nitrate_ppm": 20, "temp_c": 25.5, "hardness_dgh": 8},
                [("Neon Tetra", 10, 1.5), ("Corydoras", 4, 2.5), ("Guppy", 6, 2)]))
    report(Tank("Neglected Tank", 10,
                {"pH": 8.8, "ammonia_ppm": 1.2, "nitrite_ppm": 0.8, "nitrate_ppm": 90, "temp_c": 29, "hardness_dgh": 16},
                [("Goldfish", 3, 8), ("Pleco", 1, 12)]))

# --- Extra: cycling, feeding, and equipment ---
def cycle_stage(ammonia,nitrite,nitrate):
    if ammonia>0.25 and nitrite<=0.25: return "Stage 1: ammonia rising, bacteria establishing"
    if nitrite>0.25: return "Stage 2: nitrite spike - do not add fish"
    if nitrate>0 and ammonia<=0.25 and nitrite<=0.25: return "Cycled: safe for gradual stocking"
    return "Uncycled / no bioload yet"

def feeding_guide(num_fish):
    return (f"Feed {num_fish} fish a pinch eaten in 2 minutes, "
            "once or twice daily; fast one day per week.")

def heater_watts(gallons,room_c=22,target_c=25.5):
    watts_per_gal=5 if target_c-room_c>5 else 3
    return int(gallons*watts_per_gal)

def filter_flow_gph(gallons):
    return gallons*5  # turn over tank volume ~5x per hour

if __name__=="__main__":
    print(cycle_stage(0,0,20), "|", cycle_stage(1.0,0.8,0))
    print(feeding_guide(20))
    print("20 gal: heater", heater_watts(20), "W | filter", filter_flow_gph(20), "GPH")
