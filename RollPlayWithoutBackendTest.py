import time
import random
import urllib.request

# Automatisk simulator til VS Code, når Sense HAT ikke er tilsluttet
try:
    from sense_hat import SenseHat
    ER_PAA_PI = True
except ImportError:
    ER_PAA_PI = False
    class SenseHat:
        def clear(self, color=(0, 0, 0)):
            pass
        def show_letter(self, s, text_colour=(255, 255, 255)):
            print(f"[Pi LED-skærm] Viser: {s}")
        def get_accelerometer_raw(self):
            input("\nTryk på ENTER for at simulere et kast...")
            return {'x': 1.0, 'y': 1.0, 'z': 1.0}

sense = SenseHat()

ROED = (255, 0, 0)     # Spiller 1
BLAA = (0, 100, 255)   # Spiller 2

def hent_kast_fra_random_org():
    """Henter 1 ægte tilfældigt terningekast (1-6) direkte fra RANDOM.ORG"""
    url = "https://random.org"
    try:
        req = urllib.request.Request(
            url, 
            headers={'User-Agent': 'TerningeSpilVSCodeTest/1.0'}
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            tal = int(response.read().decode('utf-8').strip())
            return tal, "RANDOM.ORG"
    except Exception as e:
        # Backup hvis nettet driller
        return random.randint(1, 6), f"Lokal backup ({e})"

def vis_spiller_klar(spiller):
    farve = ROED if spiller == 1 else BLAA
    sense.clear(farve)
    print(f"\n>>> SPILLER {spiller}'s TUR <<<")

# --- START ---
spiller = 1
point = {1: 0, 2: 0}
vis_spiller_klar(spiller)

px, py, pz = 0.0, 0.0, 0.0
if ER_PAA_PI:
    forrige = sense.get_accelerometer_raw()
    px, py, pz = forrige['x'], forrige['y'], forrige['z']

while True:
    nu = sense.get_accelerometer_raw()
    nx, ny, nz = nu['x'], nu['y'], nu['z']

    bevaegelse = abs(nx - px) + abs(ny - py) + abs(nz - pz) if ER_PAA_PI else 1.0
    px, py, pz = nx, ny, nz

    if bevaegelse > 0.35:
        # Hent ét kast direkte fra RANDOM.ORG
        slag, kilde = hent_kast_fra_random_org()
        point[spiller] += slag

        print(f"🎲 Spiller {spiller} slog: {slag}  (Kilde: {kilde})")
        print(f"📊 Stilling -> Spiller 1: {point[1]} | Spiller 2: {point[2]}")

        sense.show_letter(str(slag), text_colour=(ROED if spiller == 1 else BLAA))
        time.sleep(1.5)

        # Skift tur til den anden spiller
        spiller = 2 if spiller == 1 else 1
        vis_spiller_klar(spiller)

        if ER_PAA_PI:
            nulstil = sense.get_accelerometer_raw()
            px, py, pz = nulstil['x'], nulstil['y'], nulstil['z']

    time.sleep(0.1)