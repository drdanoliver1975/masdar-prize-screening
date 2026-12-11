"""Azure Functions entry point (Python v2 programming model).

- api/{*route}   HTTP API (JSON). Auth is checked in code against Entra ID tokens, so the trigger is anonymous.
- {*path}        Serves the single-page UI from ./web (same origin as the API, so no CORS).
- analysis-jobs  Queue trigger that runs the rule checks and the Claude analysis for one application.
"""
import json
import logging
import mimetypes
import os

import azure.functions as func

from core import service
from core.config import settings

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

WEB_ROOT = os.path.join(os.path.dirname(__file__), "web")
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
}


@app.route(route="api/{*route}", methods=["GET", "POST", "PUT"])
def api(req: func.HttpRequest) -> func.HttpResponse:
    route = req.route_params.get("route", "")
    status, payload, ctype = service.dispatch(req.method, route, req.headers, req.get_body())
    body = payload if isinstance(payload, (bytes, bytearray)) else json.dumps(payload)
    return func.HttpResponse(body, status_code=status, mimetype=ctype, headers={**SECURITY_HEADERS, "Cache-Control": "no-store"})


@app.route(route="{*path}", methods=["GET"])
def web(req: func.HttpRequest) -> func.HttpResponse:
    path = (req.route_params.get("path") or "").strip("/") or "index.html"
    full = os.path.normpath(os.path.join(WEB_ROOT, path))
    if not full.startswith(WEB_ROOT) or not os.path.isfile(full):
        full = os.path.join(WEB_ROOT, "index.html")  # single-page app fallback
    ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
    with open(full, "rb") as f:
        data = f.read()
    cache = "no-cache" if full.endswith((".html", "config.js")) else "public, max-age=3600"
    return func.HttpResponse(data, mimetype=ctype, headers={**SECURITY_HEADERS, "Cache-Control": cache})


@app.queue_trigger(arg_name="msg", queue_name="%ANALYSIS_QUEUE%", connection="AzureWebJobsStorage")
def analysis_worker(msg: func.QueueMessage) -> None:
    payload = json.loads(msg.get_body().decode("utf-8"))
    logging.info("Analysing %s", payload.get("appId"))
    service.process_analysis(payload)
