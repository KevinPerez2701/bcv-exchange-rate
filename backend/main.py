import functions_framework
import requests
from google.cloud import firestore
import datetime
from pyDolarVenezuela.pages import CriptoDolar
from pyDolarVenezuela import Monitor

# Inicializar Firestore
db = firestore.Client()

# ==========================================
# NIVEL 1: DolarAPI (ve.dolarapi.com)
# ==========================================
"""def fuente_1_dolarapi(moneda):
    Prioridad 1: API Comunitaria Rápida
    try:
        endpoint = "dolares" if moneda == 'USD' else "euros"
        url = f"https://ve.dolarapi.com/v1/{endpoint}/oficial"
        
        # Timeout corto (3s) para pasar rápido a la siguiente si falla
        response = requests.get(url, timeout=3)
        
        if response.status_code == 200:
            data = response.json()
            if 'promedio' in data and data['promedio'] is not None:
                val = float(data['promedio'])
                print(f"✅ [Nivel 1] {moneda} obtenido de DolarAPI: {val}")
                return val
        return None
    except Exception as e:
        print(f"⚠️ [Nivel 1] Falló DolarAPI ({moneda}): {e}")
        return None
"""
# ==========================================
# NIVEL 2: DolarVzla API (api.dolarvzla.com)
# ==========================================
def fuente_2_dolarvzla(moneda):
    """Prioridad 2: API DolarVzla (Tu nueva fuente)"""
    try:
        url = "http://api.dolarvzla.com/public/exchange-rate"
        
        response = requests.get(url, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            # Estructura: {"current": {"usd": 344.5, "eur": 400.4, ...}}
            current = data.get('current', {})
            
            key = 'usd' if moneda == 'USD' else 'eur'
            
            if key in current and current[key] is not None:
                val = float(current[key])
                # Redondeamos a 2 decimales
                val = round(val, 2)
                print(f"✅ [Nivel 2] {moneda} obtenido de DolarVzla: {val}")
                return val
        return None
    except Exception as e:
        print(f"⚠️ [Nivel 2] Falló DolarVzla ({moneda}): {e}")
        return None

# ==========================================
# NIVEL 3: Librería (pyDolarVenezuela)
# ==========================================
def fuente_3_libreria(moneda):
    """Prioridad 3: Scraping robusto con CriptoDolar"""
    try:
        monitor = Monitor(CriptoDolar, moneda)
        dato = monitor.get_value_monitors('bcv')
        
        if hasattr(dato, 'price'):
            val = float(dato.price)
            print(f"✅ [Nivel 3] {moneda} obtenido de Librería: {val}")
            return val
        return None
    except Exception as e:
        print(f"⚠️ [Nivel 3] Falló Librería ({moneda}): {e}")
        return None

# ==========================================
# ORQUESTADOR
# ==========================================
def obtener_tasa_inteligente(moneda):
    """Prueba las fuentes en orden 1 -> 2 -> 3"""
    
    # Intento 1
  #  precio = fuente_1_dolarapi(moneda)
   # if precio: return precio
    
    # Intento 2 (Aquí caerá el Euro casi seguro)
    #print(f"🔄 Saltando a Nivel 2 para {moneda}...")
    precio = fuente_2_dolarvzla(moneda)
    if precio: return precio
    
    # Intento 3
    print(f"🔄 Saltando a Nivel 3 (Respaldo final) para {moneda}...")
    precio = fuente_3_libreria(moneda)
    if precio: return precio
    
    return 0.0

# ==========================================
# BINANCE (USDT)
# ==========================================
def obtener_usdt_binance():
    try:
        url = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"
        headers = {"Content-Type": "application/json"}
        payload = {
            "asset": "USDT", "fiat": "VES", "tradeType": "BUY", 
            "page": 1, "rows": 5, "payTypes": [], "publisherType": None
        }
        resp = requests.post(url, json=payload, headers=headers, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            precios = [float(i['adv']['price']) for i in data['data'] if 'adv' in i]
            if precios:
                return round(sum(precios) / len(precios), 2)
        return 0.0
    except Exception:
        return 0.0

# ==========================================
# FUNCIÓN PRINCIPAL
# ==========================================
@functions_framework.http
def actualizar_precio(request):
    print("--- INICIANDO ACTUALIZACIÓN MULTI-FUENTE ---")
    
    # 1. Obtener Tasas
    precio_dolar = obtener_tasa_inteligente('USD')
    precio_euro = obtener_tasa_inteligente('EUR')
    precio_usdt = obtener_usdt_binance()

    # 2. Validar y Guardar
    if precio_dolar > 0:
        try:
            doc_ref = db.collection('tasas').document('bcv')
            
            datos = {
                'usd': precio_dolar,
                'eur': precio_euro,
                'usdt_promedio': precio_usdt,
                'ultima_actualizacion': datetime.datetime.now(),
                'fuente': 'Sistema Redundante (DolarAPI / DolarVzla / CriptoDolar)'
            }
            
            doc_ref.set(datos)
            
            mensaje = f"✅ Éxito. USD: {precio_dolar} | EUR: {precio_euro} | USDT: {precio_usdt}"
            print(mensaje)
            return mensaje, 200
            
        except Exception as e:
            return f"Error guardando DB: {e}", 500
    else:
        return "Error Crítico 500: Fallaron las 3 fuentes para el Dólar.", 500


'''
import functions_framework
import requests
from google.cloud import firestore
import datetime
from pyDolarVenezuela.pages import CriptoDolar
from pyDolarVenezuela import Monitor

# Inicializar Firestore
db = firestore.Client()

# --- NIVEL 1: API RÁPIDA (Solo Dólar funciona aquí actualmente) ---
def obtener_desde_api_json(moneda):
    try:
        # Mapeamos 'USD' a 'dolares' y 'EUR' a 'euros'
        endpoint = "dolares" if moneda == 'USD' else "euros"
        url = f"https://ve.dolarapi.com/v1/{endpoint}/oficial"
        
        response = requests.get(url, timeout=5) # Timeout corto para no perder tiempo
        
        if response.status_code == 200:
            data = response.json()
            if 'promedio' in data:
                return float(data['promedio'])
        return None
    except Exception as e:
        print(f"⚠️ API JSON falló para {moneda} (Normal para EUR): {e}")
        return None

# --- NIVEL 2: LIBRERÍA (Respaldo para USD, Primaria para EUR) ---
def obtener_desde_libreria(moneda):
    try:
        # Usamos CriptoDolar que funciona bien en Cloud
        monitor = Monitor(CriptoDolar, moneda)
        # Pedimos el valor del BCV
        dato = monitor.get_value_monitors('bcv')
        
        if hasattr(dato, 'price'):
            return float(dato.price)
        return None
    except Exception as e:
        print(f"⚠️ Librería falló para {moneda}: {e}")
        return None

# --- ORQUESTADOR INTELIGENTE ---
def obtener_tasa_inteligente(moneda):
    """
    Intenta fuentes en cascada: API -> Librería -> Retorna 0.0 (No falla)
    """
    # 1. Intento API
    precio = obtener_desde_api_json(moneda)
    
    # 2. Si falla (o es Euro que da 404), Intento Librería
    if not precio:
        print(f"🔄 Buscando {moneda} en fuente de respaldo (Librería)...")
        precio = obtener_desde_libreria(moneda)
    
    # 3. Si todo falla, retornamos 0.0 para no romper la App
    return precio if precio else 0.0

# --- BINANCE (USDT) ---
def obtener_usdt_binance():
    try:
        url = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"
        headers = {"Content-Type": "application/json"}
        payload = {
            "asset": "USDT", "fiat": "VES", "tradeType": "BUY", 
            "page": 1, "rows": 5, "payTypes": [], "publisherType": None
        }
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            precios = [float(i['adv']['price']) for i in data['data'] if 'adv' in i]
            if precios:
                return round(sum(precios) / len(precios), 2)
        return 0.0 # Retornamos 0 si falla
    except Exception as e:
        print(f"⚠️ Error Binance: {e}")
        return 0.0

@functions_framework.http
def actualizar_precio(request):
    print("--- INICIANDO ACTUALIZACIÓN HÍBRIDA ---")
    
    # 1. Obtenemos tasas (La lógica interna decide de dónde sacarlas)
    # USD vendrá de la API (rápido).
    # EUR vendrá de la Librería (porque API da 404).
    precio_dolar = obtener_tasa_inteligente('USD')
    precio_euro = obtener_tasa_inteligente('EUR')
    precio_usdt = obtener_usdt_binance()

    # 2. Verificamos lo crítico (El Dólar no puede ser 0)
    if precio_dolar > 0:
        try:
            doc_ref = db.collection('tasas').document('bcv')
            
            datos = {
                'usd': precio_dolar,
                'eur': precio_euro,
                'usdt_promedio': precio_usdt,
                'ultima_actualizacion': datetime.datetime.now(),
                'fuente': 'Híbrido (DolarAPI + pyDolarVenezuela + Binance)'
            }
            
            doc_ref.set(datos)
            
            mensaje = f"✅ Éxito. USD: {precio_dolar} | EUR: {precio_euro} | USDT: {precio_usdt}"
            print(mensaje)
            return mensaje, 200
            
        except Exception as e:
            return f"Error guardando DB: {e}", 500
    else:
        # Si el dólar es 0, es que falló la API Y TAMBIÉN la librería.
        return "Error Crítico 500: No se pudo obtener el Dólar de ninguna fuente.", 500


import functions_framework
import requests
from google.cloud import firestore
import datetime
from pyDolarVenezuela.pages import CriptoDolar
from pyDolarVenezuela import Monitor

# Inicializar Firestore
db = firestore.Client()

def obtener_tasa_bcv(currency_code):
    """
    Obtiene la tasa del BCV usando CriptoDolar como intermediario.
    Esto evita los bloqueos de IP de la página del BCV.
    """
    try:
        # Usamos CriptoDolar porque es el más estable para la nube
        monitor = Monitor(CriptoDolar, currency_code)
        dato = monitor.get_value_monitors('bcv')
        
        if hasattr(dato, 'price'):
            return float(dato.price)
        return None
    except Exception as e:
        print(f"Error obteniendo {currency_code} BCV: {e}")
        return None

def obtener_usdt_binance():
    """
    Obtiene el precio promedio de las primeras 5 órdenes de venta de USDT en Binance P2P.
    """
    try:
        url = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"
        
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        
        payload = {
            "asset": "USDT",
            "fiat": "VES",
            "tradeType": "BUY", 
            "page": 1,
            "rows": 5, 
            "payTypes": [],
            "publisherType": None
        }

        response = requests.post(url, json=payload, headers=headers, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if 'data' in data and len(data['data']) > 0:
                precios = []
                for item in data['data']:
                    if 'adv' in item and 'price' in item['adv']:
                        precios.append(float(item['adv']['price']))
                
                if precios:
                    promedio = sum(precios) / len(precios)
                    return round(promedio, 2)
        return None
    except Exception as e:
        print(f"Error Binance: {e}")
        return None

@functions_framework.http
def actualizar_precio(request):
    print("--- INICIANDO ACTUALIZACIÓN ---")
    
    # 1. Obtenemos Dólar y Euro BCV
    precio_dolar = obtener_tasa_bcv('USD')
    precio_euro = obtener_tasa_bcv('EUR')
    
    # 2. Obtenemos USDT Binance
    precio_usdt = obtener_usdt_binance()

    # 3. Guardamos en Firestore
    # Validamos que al menos tengamos el Dólar BCV, que es lo crítico para tu App
    if precio_dolar:
        try:
            doc_ref = db.collection('tasas').document('bcv')
            
            datos = {
                'usd': precio_dolar,
                'eur': precio_euro if precio_euro else 0.0,
                'usdt_promedio': precio_usdt if precio_usdt else 0.0,
                'ultima_actualizacion': datetime.datetime.now(),
                'fuente': 'BCV Oficial + Binance P2P'
            }
            
            doc_ref.set(datos)
            
            mensaje = f"✅ Éxito. USD: {precio_dolar} | EUR: {precio_euro} | USDT: {precio_usdt}"
            print(mensaje)
            return mensaje, 200
            
        except Exception as e:
            return f"Error guardando en Firestore: {e}", 500
    else:
        return "Error Crítico: No se pudo obtener la tasa del Dólar BCV.", 500

        '''