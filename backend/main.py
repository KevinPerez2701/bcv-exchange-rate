import datetime
import math

import functions_framework
import requests
from google.cloud import firestore
from pyDolarVenezuela import Monitor
from pyDolarVenezuela.pages import CriptoDolar

db = firestore.Client()

ALCAMBIO_URL = "https://api.alcambio.app/graphql"
ALCAMBIO_QUERY = (
    "query getBinanceP2PAverages { "
    "getBinanceP2PAverages { buyAverage asset updatedAt } "
    "}"
)
ALCAMBIO_MAX_ANTIGUEDAD_HORAS = 24


def fuente_dolarapi(moneda):
    """Fuente principal: DolarAPI, tasa oficial del BCV (USD y EUR)."""
    try:
        endpoint = "dolares" if moneda == "USD" else "euros"
        response = requests.get(f"https://ve.dolarapi.com/v1/{endpoint}/oficial", timeout=5)
        if response.status_code == 200:
            promedio = response.json().get("promedio")
            if promedio is not None:
                val = round(float(promedio), 2)
                print(f"[DolarAPI] {moneda}: {val}")
                return val
        print(f"[DolarAPI] {moneda}: HTTP {response.status_code}")
    except Exception as e:
        print(f"[DolarAPI] falló {moneda}: {e}")
    return None


def fuente_libreria(moneda):
    """Respaldo: pyDolarVenezuela (monitor CriptoDolar, valor 'bcv')."""
    try:
        dato = Monitor(CriptoDolar, moneda).get_value_monitors("bcv")
        if hasattr(dato, "price"):
            val = float(dato.price)
            print(f"[Librería] {moneda}: {val}")
            return val
    except Exception as e:
        print(f"[Librería] falló {moneda}: {e}")
    return None


def obtener_tasa(moneda):
    """Prueba las fuentes en orden; 0.0 si todas fallan."""
    for fuente in (fuente_dolarapi, fuente_libreria):
        precio = fuente(moneda)
        if precio:
            return precio
    return 0.0


def fuente_usdt_alcambio():
    """Fuente principal USDT: tasa de compra (`buyAverage`) en Al Cambio (GraphQL)."""
    try:
        resp = requests.post(
            ALCAMBIO_URL,
            json={"operationName": "getBinanceP2PAverages", "variables": {}, "query": ALCAMBIO_QUERY},
            headers={
                "Content-Type": "application/json",
                "Origin": "https://alcambio.app",
                "Referer": "https://alcambio.app/",
            },
            timeout=5,
        )
        if resp.status_code != 200:
            print(f"[AlCambio] HTTP {resp.status_code}")
            return None
        dato = (resp.json().get("data") or {}).get("getBinanceP2PAverages")
        if not isinstance(dato, dict):
            print("[AlCambio] respuesta sin getBinanceP2PAverages")
            return None
        asset = dato.get("asset")
        if asset and asset != "USDT":
            print(f"[AlCambio] activo inesperado: {asset}")
            return None
        updated_at = dato.get("updatedAt")
        if isinstance(updated_at, (int, float)) and not isinstance(updated_at, bool) and math.isfinite(updated_at):
            edad_horas = (
                datetime.datetime.now(datetime.timezone.utc).timestamp() * 1000 - updated_at
            ) / 3_600_000
            if edad_horas > ALCAMBIO_MAX_ANTIGUEDAD_HORAS:
                print(f"[AlCambio] dato viejo ({edad_horas:.1f} h)")
                return None
        compra = dato.get("buyAverage")
        if compra is None or isinstance(compra, bool):
            print("[AlCambio] respuesta sin buyAverage")
            return None
        val = float(compra)
        if not math.isfinite(val) or val <= 0:
            print(f"[AlCambio] buyAverage inválido: {compra}")
            return None
        val = round(val, 2)
        print(f"[AlCambio] USDT: {val}")
        return val
    except Exception as e:
        print(f"[AlCambio] falló: {e}")
    return None


def fuente_usdt_binance():
    """Respaldo USDT: promedio de las primeras 5 órdenes de venta de USDT en Binance P2P."""
    try:
        payload = {
            "asset": "USDT", "fiat": "VES", "tradeType": "BUY",
            "page": 1, "rows": 5, "payTypes": [], "publisherType": None,
        }
        resp = requests.post(
            "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=5,
        )
        if resp.status_code == 200:
            precios = [
                float(i["adv"]["price"])
                for i in (resp.json().get("data") or [])
                if "adv" in i and "price" in i["adv"]
            ]
            precios = [p for p in precios if math.isfinite(p) and p > 0]
            if precios:
                val = round(sum(precios) / len(precios), 2)
                print(f"[Binance] USDT: {val}")
                return val
        print(f"[Binance] HTTP {resp.status_code}")
    except Exception as e:
        print(f"[Binance] falló: {e}")
    return None


def obtener_usdt():
    """Prueba Al Cambio primero y respalda con Binance P2P; (0.0, None) si ambas fallan."""
    for nombre, fuente in (("Al Cambio", fuente_usdt_alcambio), ("Binance P2P", fuente_usdt_binance)):
        precio = fuente()
        if precio:
            return precio, nombre
    return 0.0, None


@functions_framework.http
def actualizar_precio(request):
    precio_dolar = obtener_tasa("USD")
    precio_euro = obtener_tasa("EUR")
    precio_usdt, fuente_usdt = obtener_usdt()

    # El dólar es lo único imprescindible para la app.
    if precio_dolar <= 0:
        return "Error: no se pudo obtener el dólar de ninguna fuente.", 500

    try:
        db.collection("tasas").document("bcv").set({
            "usd": precio_dolar,
            "eur": precio_euro,
            "usdt_promedio": precio_usdt,
            "ultima_actualizacion": datetime.datetime.now(datetime.timezone.utc),
            "fuente": f"DolarAPI / pyDolarVenezuela + {fuente_usdt or 'sin USDT'}",
        })
    except Exception as e:
        return f"Error guardando en Firestore: {e}", 500

    # La app lee las tasas de esta línea con una expresión regular: no cambiar el formato.
    mensaje = f"✅ Éxito. USD: {precio_dolar} | EUR: {precio_euro} | USDT: {precio_usdt}"
    print(mensaje)
    return mensaje, 200
