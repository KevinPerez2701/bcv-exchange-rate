import datetime

import functions_framework
import requests
from google.cloud import firestore
from pyDolarVenezuela import Monitor
from pyDolarVenezuela.pages import CriptoDolar

db = firestore.Client()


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


def obtener_usdt_binance():
    """Promedio de las primeras 5 órdenes de venta de USDT en Binance P2P (precio para comprar USDT)."""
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
            precios = [float(i["adv"]["price"]) for i in resp.json()["data"] if "adv" in i]
            if precios:
                return round(sum(precios) / len(precios), 2)
        print(f"[Binance] HTTP {resp.status_code}")
    except Exception as e:
        print(f"[Binance] falló: {e}")
    return 0.0


@functions_framework.http
def actualizar_precio(request):
    precio_dolar = obtener_tasa("USD")
    precio_euro = obtener_tasa("EUR")
    precio_usdt = obtener_usdt_binance()

    # El dólar es lo único imprescindible para la app.
    if precio_dolar <= 0:
        return "Error: no se pudo obtener el dólar de ninguna fuente.", 500

    try:
        db.collection("tasas").document("bcv").set({
            "usd": precio_dolar,
            "eur": precio_euro,
            "usdt_promedio": precio_usdt,
            "ultima_actualizacion": datetime.datetime.now(datetime.timezone.utc),
            "fuente": "DolarAPI / pyDolarVenezuela + Binance P2P",
        })
    except Exception as e:
        return f"Error guardando en Firestore: {e}", 500

    # La app lee las tasas de esta línea con una expresión regular: no cambiar el formato.
    mensaje = f"✅ Éxito. USD: {precio_dolar} | EUR: {precio_euro} | USDT: {precio_usdt}"
    print(mensaje)
    return mensaje, 200
