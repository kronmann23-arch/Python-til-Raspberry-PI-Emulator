from sense_hat import SenseHat
import time
import requests
import urllib3

# Slå advarsler om selvsigneret HTTPS-certifikat fra under lokal udvikling
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

sense = SenseHat()

# Ret port og adresse til jeres kørende RollPlayREST API
API_URL = "https://rollplayrest20261130125904-azhvbth8edc9avbt.norwayeast-01.azurewebsites.net/api/DiceRoll"
RANDOM_ORG_URL = "https://www.random.org/integers/?num=1&min=1&max=6&col=1&base=10&format=plain&rnd=new"

ROED = (255, 0, 0)     # Spiller 1
BLAA = (0, 100, 255)   # Spiller 2
SORT = (0, 0, 0)

def tegn_terning(tal, farve):
    """Tegner rigtige terningeoejne paa 8x8 LED-skaermen"""
    S = SORT
    O = farve
    
    terninger = {
        1: [
            S,S,S,S,S,S,S,S,
            S,S,S,S,S,S,S,S,
            S,S,S,S,S,S,S,S,
            S,S,S,O,O,S,S,S,
            S,S,S,O,O,S,S,S,
            S,S,S,S,S,S,S,S,
            S,S,S,S,S,S,S,S,
            S,S,S,S,S,S,S,S
        ],
        2: [
            S,S,S,S,S,S,S,S,
            S,O,O,S,S,S,S,S,
            S,O,O,S,S,S,S,S,
            S,S,S,S,S,S,S,S,
            S,S,S,S,S,S,S,S,
            S,S,S,S,S,O,O,S,
            S,S,S,S,S,O,O,S,
            S,S,S,S,S,S,S,S
        ],
        3: [
            O,O,S,S,S,S,S,S,
            O,O,S,S,S,S,S,S,
            S,S,S,S,S,S,S,S,
            S,S,S,O,O,S,S,S,
            S,S,S,O,O,S,S,S,
            S,S,S,S,S,S,S,S,
            S,S,S,S,S,S,O,O,
            S,S,S,S,S,S,O,O
        ],
        4: [
            S,S,S,S,S,S,S,S,
            S,O,O,S,S,O,O,S,
            S,O,O,S,S,O,O,S,
            S,S,S,S,S,S,S,S,
            S,S,S,S,S,S,S,S,
            S,O,O,S,S,O,O,S,
            S,O,O,S,S,O,O,S,
            S,S,S,S,S,S,S,S
        ],
        5: [
            O,O,S,S,S,S,O,O,
            O,O,S,S,S,S,O,O,
            S,S,S,S,S,S,S,S,
            S,S,S,O,O,S,S,S,
            S,S,S,O,O,S,S,S,
            S,S,S,S,S,S,S,S,
            O,O,S,S,S,S,O,O,
            O,O,S,S,S,S,O,O
        ],
        6: [
            S,O,O,S,S,O,O,S,
            S,O,O,S,S,O,O,S,
            S,S,S,S,S,S,S,S,
            S,O,O,S,S,O,O,S,
            S,O,O,S,S,O,O,S,
            S,S,S,S,S,S,S,S,
            S,O,O,S,S,O,O,S,
            S,O,O,S,S,O,O,S
        ]
    }
    sense.set_pixels(terninger[tal])

def vis_spiller_klar(spiller):
    farve = ROED if spiller == 1 else BLAA
    sense.clear(farve)
    print("\nSpiller " + str(spiller) + "'s tur - Bevaeg den virtuelle Pi frem og tilbage!")

def send_slag_til_api(spiller, slag):
    """Sender et terningeslag til ASP.NET Core DiceRollController"""
    payload = {
        "diceGameId": DICE_GAME_ID,
        "playerNumber": spiller,
        "value": slag
    }
    try:
        response = requests.post(API_URL, json=payload, timeout=5, verify=False)
        if response.status_code == 201:
            print("Gemt i API (201 Created):", response.json())
        else:
            print(f"API svarede med status {response.status_code}: {response.text}")
    except requests.exceptions.RequestException as ex:
        print("Kunne ikke forbinde til API'et:", ex)

def hent_terning_fra_random_org():
    """Henter et terningekast fra RANDOM.ORG."""
    response = requests.get(RANDOM_ORG_URL, timeout=5)
    response.raise_for_status()

    try:
        slag = int(response.text.strip())
    except ValueError as ex:
        raise ValueError("RANDOM.ORG returnerede ikke et heltal.") from ex

    if not 1 <= slag <= 6:
        raise ValueError("RANDOM.ORG returnerede et ugyldigt terningetal: {}".format(slag))

    return slag

# --- START ---
spiller = 1
vis_spiller_klar(spiller)

forrige = sense.get_accelerometer_raw()
px, py, pz = forrige['x'], forrige['y'], forrige['z']

while True:
    nu = sense.get_accelerometer_raw()
    nx, ny, nz = nu['x'], nu['y'], nu['z']

    bevaegelse = abs(nx - px) + abs(ny - py) + abs(nz - pz)
    px, py, pz = nx, ny, nz

    if bevaegelse > 0.35:
        try:
            slag = hent_terning_fra_random_org()
        except (requests.exceptions.RequestException, ValueError) as ex:
            print("Kunne ikke hente terningekast fra RANDOM.ORG:", ex)
        else:
            farve = ROED if spiller == 1 else BLAA

            print("Spiller " + str(spiller) + " slog: " + str(slag))

            send_slag_til_api(spiller, slag)

            # Viser kun det ene terningekast i 2 sekunder
            tegn_terning(slag, farve)
            time.sleep(2.0)

            # Skift tur til den anden spiller
            spiller = 2 if spiller == 1 else 1
            vis_spiller_klar(spiller)

            nulstil = sense.get_accelerometer_raw()
            px, py, pz = nulstil['x'], nulstil['y'], nulstil['z']

    time.sleep(0.1)
