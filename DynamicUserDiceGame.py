from sense_hat import SenseHat
import time
import requests
import urllib3

# Slå advarsler om selvsigneret HTTPS-certifikat fra under lokal udvikling
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

sense = SenseHat()

# Ret adressen til jeres kørende RollPlayREST API
BASE_URL = "https://rollplayrest20261130125904-azhvbth8edc9avbt.norwayeast-01.azurewebsites.net"
DICEROLL_URL = f"{BASE_URL}/api/DiceRoll"
DICEGAME_URL = f"{BASE_URL}/api/DiceGame"

# Terningekast hentes fra RANDOM.ORG's HTTP-interface (ingen API-noegle kraeves)
RANDOM_ORG_URL = "https://www.random.org/integers/"

# Samme terningetyper som frontend'en tilbyder (DICE_SIDE_OPTIONS i src/game/rolls.js)
TILLADTE_TERNINGESIDER = (4, 6, 8, 10, 12, 20)

# Farve paa LED-skaermen pr. spiller; et spil har hoejst 4 spillere (samme farver som frontend'en)
SPILLERFARVER = (
    (255, 0, 0),     # Spiller 1: roed
    (0, 100, 255),   # Spiller 2: blaa
    (0, 200, 0),     # Spiller 3: groen
    (255, 200, 0),   # Spiller 4: gul
)

def spillerfarve(spiller):
    return SPILLERFARVER[(spiller - 1) % len(SPILLERFARVER)]

def tegn_terning(tal, farve):
    """Viser terningens vaerdi som tal paa 8x8 LED-skaermen.

    Et ciffer (1-9) staar stille paa skaermen; tal med to cifre (10-20)
    er for brede til skaermen og ruller derfor forbi.
    """
    if tal < 10:
        sense.show_letter(str(tal), text_colour=farve)
    else:
        sense.show_message(str(tal), text_colour=farve, scroll_speed=0.1)

def vis_spiller_klar(spiller, navne):
    sense.clear(spillerfarve(spiller))
    print("\n" + navne[spiller] + "'s tur - Bevaeg den virtuelle Pi frem og tilbage!")

def hent_aktivt_spil():
    """Henter nyeste spil med terninger, deres antal sider og spillerne fra API'et.

    Spillerne kommer i spillets raekkefoelge (opretteren foerst): spiller 1 er den
    foerste i listen osv. Spil uden spillere (fra foer man kunne vaelge spillere)
    spilles af to unavngivne spillere.
    """
    try:
        response = requests.get(DICEGAME_URL, timeout=5, verify=False)

        # 204 No Content = der er endnu ikke oprettet nogen spil
        if response.status_code == 204:
            print("Der findes intet spil endnu - opret et spil i frontend'en først.")
            return None

        if response.status_code != 200:
            print(f"Kunne ikke hente spil (status {response.status_code})")
            return None

        spil = response.json()
        if not isinstance(spil, list):
            print("API'et returnerede et ugyldigt spilformat.")
            return None

        spil_med_id = [
            s for s in spil
            if isinstance(s, dict) and isinstance(s.get("id"), int)
        ]
        if not spil_med_id:
            print("Der findes intet spil endnu - opret et spil i frontend'en først.")
            return None

        # Det nyeste spil er det med hoejest id.
        aktivt_spil = max(spil_med_id, key=lambda s: s["id"])
        if aktivt_spil.get("stoppedAt"):
            print(f"Spil {aktivt_spil['id']} er afsluttet - opret et nyt spil i frontend'en.")
            return None
        if not isinstance(aktivt_spil.get("numberOfDice"), list):
            print("Spillet fra API'et har ugyldige terningedata.")
            return None
        if not aktivt_spil["numberOfDice"]:
            print("Der er ingen terninger konfigureret i det nyeste spil.")
            return None

        try:
            spil_id = int(aktivt_spil["id"])
            terningesider = [
                int(terning["sides"]) for terning in aktivt_spil["numberOfDice"]
            ]
        except (KeyError, TypeError, ValueError):
            print("Spillet fra API'et har ugyldige terningedata.")
            return None

        ugyldige_sider = sorted(
            {sider for sider in terningesider if sider not in TILLADTE_TERNINGESIDER}
        )
        if ugyldige_sider:
            print(
                f"Spillet bruger en ukendt terningetype: {ugyldige_sider}. "
                f"Tilladte typer: {', '.join(f'D{s}' for s in TILLADTE_TERNINGESIDER)}."
            )
            return None

        spillere = aktivt_spil.get("players") or []
        try:
            brugernavne = [str(spiller["username"]) for spiller in spillere]
        except (KeyError, TypeError):
            print("Spillet fra API'et har ugyldige spillerdata.")
            return None
        if len(brugernavne) == 1:
            print("Spillet har kun en spiller - tilfoej mindst en medspiller i frontend'en.")
            return None
        if not brugernavne:
            brugernavne = ["Spiller 1", "Spiller 2"]

        # navne[1] er spiller 1 osv., saa spillernummeret kan bruges direkte
        navne = {nummer: navn for nummer, navn in enumerate(brugernavne, start=1)}
        return spil_id, terningesider, navne

    except requests.exceptions.RequestException as ex:
        print("Kunne ikke forbinde til API'et:", ex)
        return None

def hent_tal_fra_random_org(antal, maks):
    """Henter et antal tilfaeldige heltal i [1, maks] fra RANDOM.ORG."""
    parametre = {
        "num": antal,
        "min": 1,
        "max": maks,
        "col": 1,
        "base": 10,
        "format": "plain",
        "rnd": "new",
    }
    try:
        response = requests.get(
            RANDOM_ORG_URL,
            params=parametre,
            headers={"User-Agent": "RollPlay-Pi"},
            timeout=10,
        )
    except requests.exceptions.RequestException as ex:
        raise RuntimeError(f"Kunne ikke kontakte RANDOM.ORG: {ex}") from ex

    # RANDOM.ORG svarer med 503 og en forklaring, fx naar kvoten er brugt op
    if response.status_code != 200:
        raise RuntimeError(
            f"RANDOM.ORG svarede med status {response.status_code}: {response.text.strip()}"
        )

    try:
        tal = [int(linje) for linje in response.text.split()]
    except ValueError as ex:
        raise RuntimeError(
            f"RANDOM.ORG returnerede ikke heltal: {response.text.strip()!r}"
        ) from ex

    if len(tal) != antal or any(not 1 <= t <= maks for t in tal):
        raise RuntimeError(f"RANDOM.ORG returnerede ugyldige terningekast: {tal}")

    return tal

def kast_terninger(terningesider):
    """Kaster alle spillets terninger via RANDOM.ORG, i samme raekkefoelge som terningerne.

    Terninger med samme antal sider hentes i en enkelt forespoergsel.
    """
    kast_per_sideantal = {
        sider: iter(hent_tal_fra_random_org(terningesider.count(sider), sider))
        for sider in sorted(set(terningesider))
    }
    return [next(kast_per_sideantal[sider]) for sider in terningesider]

def send_slag_til_api(spil_id, spiller, slag):
    """Sender et terningeslag til DiceRollController, knyttet til et bestemt spil.

    Returnerer False, hvis API'et afviser kastet, fordi spillet er stoppet.
    """
    payload = {
        "diceGameId": spil_id,
        "playerNumber": spiller,
        "value": slag
    }
    try:
        response = requests.post(DICEROLL_URL, json=payload, timeout=5, verify=False)
        if response.status_code == 201:
            print("Gemt i API (201 Created):", response.json())
        elif response.status_code == 400 and "stoppet" in response.text:
            print("Spillet er afsluttet i frontend'en - kastet blev ikke gemt.")
            return False
        else:
            print(f"API svarede med status {response.status_code}: {response.text}")
    except requests.exceptions.RequestException as ex:
        print("Kunne ikke forbinde til API'et:", ex)
    return True

def beregn_rundepoint(kast_i_runden):
    """Giver rundens samlede antal oejne til spilleren med den hoejeste sum.

    kast_i_runden er {spillernummer: [kast]}. Deler flere spillere den hoejeste
    sum, er runden uafgjort, og ingen faar point.
    Returnerer (vinder eller None, rundepoint, {spillernummer: sum}).
    """
    summer = {spiller: sum(kast) for spiller, kast in kast_i_runden.items()}
    hoejeste = max(summer.values())
    foerende = [spiller for spiller, s in summer.items() if s == hoejeste]

    if len(foerende) > 1:
        return None, 0, summer
    return foerende[0], sum(summer.values()), summer

def vis_samlet_score(point, navne):
    print("Samlet score: " + ", ".join(
        f"{navne[spiller]}: {point[spiller]}" for spiller in sorted(point)
    ))

# --- START ---
spiller = 1
point = {}
point_spil_id = None
kast_i_runden = {}
runde_spil = None
print("\nSpiller 1's tur - Bevaeg den virtuelle Pi frem og tilbage!")
sense.clear(spillerfarve(1))

forrige = sense.get_accelerometer_raw()
px, py, pz = forrige['x'], forrige['y'], forrige['z']

while True:
    nu = sense.get_accelerometer_raw()
    nx, ny, nz = nu['x'], nu['y'], nu['z']

    bevaegelse = abs(nx - px) + abs(ny - py) + abs(nz - pz)
    px, py, pz = nx, ny, nz

    if bevaegelse > 0.35:
        # Spillet og dets spillere hentes ved rundens start og holdes hele runden
        spil = hent_aktivt_spil() if spiller == 1 else runde_spil
        if spil is None:
            nulstil = sense.get_accelerometer_raw()
            px, py, pz = nulstil['x'], nulstil['y'], nulstil['z']
            time.sleep(0.1)
            continue

        spil_id, terningesider, navne = spil
        try:
            slag = kast_terninger(terningesider)
        except RuntimeError as ex:
            # Kastet taeller ikke; samme spiller kan ryste igen
            print("Kunne ikke kaste terningerne:", ex)
            nulstil = sense.get_accelerometer_raw()
            px, py, pz = nulstil['x'], nulstil['y'], nulstil['z']
            time.sleep(1.0)
            continue

        if spiller == 1:
            # Et nyt spil starter pointtavlen forfra
            if spil_id != point_spil_id:
                point = {nummer: 0 for nummer in navne}
                point_spil_id = spil_id
            runde_spil = spil

        farve = spillerfarve(spiller)
        kast_i_runden[spiller] = slag

        print(navne[spiller] + " slog: " + str(slag))

        spillet_koerer = True
        for terning_nr, vaerdi in enumerate(slag, start=1):
            print(navne[spiller] + ", terning " + str(terning_nr) + ": " + str(vaerdi))
            spillet_koerer = send_slag_til_api(spil_id, spiller, vaerdi)
            if not spillet_koerer:
                break
            tegn_terning(vaerdi, farve)
            time.sleep(2.0)

        if not spillet_koerer:
            kast_i_runden = {}
            runde_spil = None
            spiller = 1
            sense.clear()
            print("\nOpret et nyt spil i frontend'en, og bevaeg den virtuelle Pi for at starte.")
            nulstil = sense.get_accelerometer_raw()
            px, py, pz = nulstil['x'], nulstil['y'], nulstil['z']
            time.sleep(0.1)
            continue

        if spiller == len(navne):
            vinder, rundepoint, summer = beregn_rundepoint(kast_i_runden)
            summer_tekst = "-".join(str(summer[s]) for s in sorted(summer))
            if vinder is None:
                print(f"Uafgjort ({summer_tekst}); ingen faar point.")
            else:
                point[vinder] += rundepoint
                print(f"{navne[vinder]} vinder runden ({summer_tekst}) og faar {rundepoint} point.")
            vis_samlet_score(point, navne)
            print(f"Bordets samlede antal oejne: {sum(summer.values())}")

            kast_i_runden = {}
            runde_spil = None
            spiller = 1
        else:
            spiller += 1

        # Skift foerst spiller, naar alle spillerens terninger er vist.
        vis_spiller_klar(spiller, navne)

        nulstil = sense.get_accelerometer_raw()
        px, py, pz = nulstil['x'], nulstil['y'], nulstil['z']

    time.sleep(0.1)
