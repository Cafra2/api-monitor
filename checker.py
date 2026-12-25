import httpx
import time
from datetime import datetime, timezone
import os
import psycopg
from dotenv import load_dotenv

load_dotenv()
db_url = os.environ["DATABASE_URL"]

with psycopg.connect(db_url) as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT id, url FROM endpoints WHERE is_active = TRUE")
        urls = cur.fetchall()

        def _build_error_dict(url:str, host:str, error_msg:str):
            return {"url": url, 
                "host": host, 
                "status_code": None, 
                "latency": None,
                "checked_at": datetime.now(timezone.utc),
                "is_up": False,
                "error": error_msg
            }


        def check_url(url: str):
            try:
                response = httpx.get(url, follow_redirects=True, timeout=5.0)
                response_dict = {"url": str(response.url), 
                                "host": response.url.host, 
                                "status_code": response.status_code, 
                                "latency": response.elapsed.total_seconds(),
                                "checked_at": datetime.now(timezone.utc),
                                "is_up": 200 <= response.status_code < 300,
                                "error": None
                }
                return response_dict

            except httpx.TimeoutException as exc:
                return _build_error_dict(url,
                                        exc.request.url.host,
                                        f"Timeout al conectar con {exc.request.url.host}")

            except httpx.ConnectError as exc:
                # Fallo de DNS, conexión rechazada o sin internet
                return _build_error_dict(url,
                                        exc.request.url.host, 
                                        f"Error de conexión con {exc.request.url.host}: {exc}")

            except httpx.RequestError as exc:
                # Cualquier otro error de red en httpx
                return _build_error_dict(url,
                                        exc.request.url.host,
                                        f"Error inesperado de red en {exc.request.url.host}: {exc}")

        try:
            while True:
                for endpoint_id, url in urls:
                    response = check_url(url)
                    print(response.get("host"))
                    print(response.get("status_code"))
                    if not (response.get("is_up")):
                        print('The host is not up.')
                    if(response.get("error")):
                        print(response.get("error"))
                    print(f"Checked at: {response.get("checked_at")}")
                    if response.get("latency"):
                        latency = int(response.get("latency")*1000)
                        print(f"Elapsed: {latency}ms")
                    print('------------------------------------------------------------------------')
                time.sleep(10)
        except KeyboardInterrupt:
            print("\nStopped by user.")