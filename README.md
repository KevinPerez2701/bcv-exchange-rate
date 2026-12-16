# BCV Exchange Rate

An ad-free Android app for Venezuela's official exchange rate (BCV). It has a Flutter client and a
serverless Python backend on Google Cloud.

I built it because the app I used every day for this was full of ads, and I used it as a way to
learn Flutter.

<img src="docs/screenshot.png" alt="App showing the dollar rate and a dollar-to-bolívar conversion" width="320">

## What it does

- Shows the current rate for the dollar, the euro and USDT.
- Converts both ways between bolívars and the selected currency.
- Works out TodoTicket payments after the card's fee (0.6% + 0.01).
- Copies any figure with one tap.

## How it works

```
Flutter app ──HTTP GET──▶ Cloud Run function (Python) ──▶ rate sources
                                   │
                                   └──▶ Firestore  tasas/bcv
```

The backend is one HTTP function, `actualizar_precio` in [backend/main.py](backend/main.py):

1. **Dollar and euro (official BCV rate):** it tries several sources in order and moves to the next
   one when a source fails or times out: [DolarAPI](https://ve.dolarapi.com) first, then the
   [pyDolarVenezuela](https://pypi.org/project/pyDolarVenezuela/) library. The primary source
   matches the figures published on bcv.org.ve.
2. **USDT:** the USDT buy rate (`buyAverage`) from [Al Cambio](https://alcambio.app/tasas) via its
   GraphQL API, falling back to the average of the first five Binance P2P sell offers for USDT in
   bolívars if Al Cambio is unavailable or stale.
3. It stores the result in Firestore (`tasas/bcv`) with a timestamp, and returns a one-line summary
   such as `USD: 938.4 | EUR: 1018.01 | USDT: 1105.76`.

The app ([app/lib/main.dart](app/lib/main.dart)) calls the function and reads the three rates
from that line.

## Repository layout

| Path | What it is |
|---|---|
| `app/` | Flutter client (Dart) |
| `backend/` | Python function deployed to Google Cloud Run (Python 3.12) |

## Run it

Backend, locally. It needs Google Cloud credentials with access to Firestore:

```bash
cd backend
pip install -r requirements.txt
functions-framework --target=actualizar_precio
```

App:

```bash
cd app
flutter pub get
flutter run
```
