import httpx
import time
from datetime import datetime, timezone
from dotenv import load_dotenv
import db
import models


def _build_error_result(url:str, host:str, error_msg:str) -> models.CheckResult:
    result = models.CheckResult(url=url,
                                host=host,
                                checked_at=datetime.now(timezone.utc),
                                is_up=False,
                                error=error_msg)
    return result

def check_url(url: str) -> models.CheckResult:
    try:
        result = httpx.get(url, follow_redirects=True, timeout=5.0)
        result_dataclass = models.CheckResult(url=str(result.url),
                                              host=result.url.host,
                                              checked_at=datetime.now(timezone.utc),
                                              is_up=200 <= result.status_code < 300,
                                              status_code=result.status_code,
                                              latency_ms=int(result.elapsed.total_seconds()*1000),
                                              error=None
                                            )
        return result_dataclass

    except httpx.TimeoutException as exc:
        return _build_error_result(url,
                                exc.request.url.host,
                                f"Timeout al conectar con {exc.request.url.host}")

    except httpx.ConnectError as exc:
        # Fallo de DNS, conexión rechazada o sin internet
        return _build_error_result(url,
                                exc.request.url.host, 
                                f"Error de conexión con {exc.request.url.host}: {exc}")

    except httpx.RequestError as exc:
        # Cualquier otro error de red en httpx
        return _build_error_result(url,
                                exc.request.url.host,
                                f"Error inesperado de red en {exc.request.url.host}: {exc}")

def print_results(result: models.CheckResult) -> None:
    print(result.host)
    print(result.status_code)
    if not (result.is_up):
        print('The host is not up.')
    if(result.error):
        print(result.error)
    print(f"Checked at: {result.checked_at}")
    if result.latency_ms is not None:
        print(f"Elapsed: {result.latency_ms}ms")
    print('------------------------------------------------------------------------')


if __name__ == "__main__":
    try:
        while True:
            with db.get_connection() as conn:
                urls = db.get_active_endpoints(conn)
                for endpoint_id, url in urls:
                    result = check_url(url)
                    print_results(result)
                    db.save_check_result(conn, endpoint_id, result)
            time.sleep(10)
    except KeyboardInterrupt:
        print("\nStopped by user.")