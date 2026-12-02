import time
import urllib.error
import urllib.request

try:
    from sense_hat import SenseHat
    ER_PAA_PI = True
except ImportError:
    ER_PAA_PI = False

    class SenseHat:
        def clear(self, color=(0, 0, 0)):
            pass

        def set_pixels(self, pixels):
            pass

        def get_accelerometer_raw(self):
            input("\nTryk paa ENTER for at simulere et kast...")
            return {"x": 0.0, "y": 0.0, "z": 0.0}


sense = SenseHat()

RANDOM_ORG_URL = (
    "https://www.random.org/integers/"
    "?num=1&min=1&max=6&col=1&base=10&format=plain&rnd=new"
)

ROED = (255, 0, 0)
BLAA = (0, 100, 255)
SORT = (0, 0, 0)


def tegn_terning(tal, farve):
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
    print("\nSpiller {}'s tur - bevaeg emulatoren eller tryk ENTER.".format(spiller))


def hent_terning_fra_random_org():
    try:
        with urllib.request.urlopen(RANDOM_ORG_URL, timeout=10) as response:
            svar = response.read().decode("utf-8").strip()
    except (urllib.error.URLError, TimeoutError) as error:
        raise RuntimeError(
            "Kunne ikke kontakte RANDOM.ORG: {}".format(error)
        ) from error

    try:
        slag = int(svar)
    except ValueError as error:
        raise ValueError(
            "RANDOM.ORG returnerede ikke et heltal: {!r}".format(svar)
        ) from error

    if not 1 <= slag <= 6:
        raise ValueError(
            "RANDOM.ORG returnerede et ugyldigt terningetal: {}".format(slag)
        )

    return slag


def main():
    spiller = 1
    vis_spiller_klar(spiller)

    px, py, pz = 0.0, 0.0, 0.0
    if ER_PAA_PI:
        forrige = sense.get_accelerometer_raw()
        px, py, pz = forrige["x"], forrige["y"], forrige["z"]

    while True:
        nu = sense.get_accelerometer_raw()
        nx, ny, nz = nu["x"], nu["y"], nu["z"]

        if ER_PAA_PI:
            bevaegelse = abs(nx - px) + abs(ny - py) + abs(nz - pz)
        else:
            bevaegelse = 1.0
        px, py, pz = nx, ny, nz

        if bevaegelse > 0.35:
            try:
                slag = hent_terning_fra_random_org()
            except (RuntimeError, ValueError) as error:
                print("Kunne ikke hente terningekast fra RANDOM.ORG:", error)
            else:
                farve = ROED if spiller == 1 else BLAA
                print("Spiller {} slog: {}".format(spiller, slag))
                tegn_terning(slag, farve)
                time.sleep(2.0)

                spiller = 2 if spiller == 1 else 1
                vis_spiller_klar(spiller)

                if ER_PAA_PI:
                    nulstil = sense.get_accelerometer_raw()
                    px, py, pz = (
                        nulstil["x"],
                        nulstil["y"],
                        nulstil["z"]
                    )

        time.sleep(0.1)


if __name__ == "__main__":
    main()
