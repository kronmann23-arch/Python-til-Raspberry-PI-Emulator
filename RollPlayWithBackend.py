import time
import json
import urllib.request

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
            input("\nTryk på ENTER for at kaste...")
            return {'x': 1.0, 'y': 1.0, 'z': 1.0}

sense = SenseHat()

# Ret portnummeret til det jeres C# backend kører på
BACKEND_URL = "http://localhost:5000/api/game"

ROED = (255, 0, 0)     # Spiller 1
BLAA = (0, 100, 255)   # Spiller 2

def vis_spiller_klar(spiller):
    farve = ROED if spiller == 1 else BLAA
    sense.clear(farve)
    print(f"\n>>> SPILLER {spiller}'s TUR <<<")

def hent_start_spiller():
    try:
        with urllib.request.urlopen(f"{BACKEND_URL}/state", timeout=3) as res:
            data = json.loads(res.read().decode("utf-8"))
            return data["currentPlayer"]
    except Exception:
        return 1

# --- START ---
spiller = hent_start_spiller()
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
        try:
            req = urllib.request.Request(f"{BACKEND_URL}/roll", data=b"", method="POST")
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode("utf-8"))

            slag = data["dice"]
            hvem_slog = data["rolledByPlayer"]
            naeste_spiller = data["nextPlayer"]
            point = data["scores"]

            farve = ROED if hvem_slog == 1 else BLAA

            # Viser kun det ene tal for spilleren
            print(f"🎲 Spiller {hvem_slog} slog: {slag}")
            print(f"📊 Stilling -> Spiller 1: {point['player1']} | Spiller 2: {point['player2']}")
            sense.show_letter(str(slag), text_colour=farve)
            time.sleep(2.0)

            # Skift tur til den anden spiller
            spiller = naeste_spiller
            vis_spiller_klar(spiller)

        except Exception as e:
            print(f"❌ Fejl ved kald til C# backend ({BACKEND_URL}/roll): {e}")
            time.sleep(2)

        if ER_PAA_PI:
            nulstil = sense.get_accelerometer_raw()
            px, py, pz = nulstil['x'], nulstil['y'], nulstil['z']

    time.sleep(0.1)