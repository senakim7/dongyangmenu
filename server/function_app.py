"""Azure Functions Python v2; preserve the existing /api prefix and host settings."""
import logging
import azure.functions as func
from service import handle

app = func.FunctionApp()


@app.route(route="{*path}", auth_level=func.AuthLevel.ANONYMOUS, methods=["GET"])
def school_app(req: func.HttpRequest) -> func.HttpResponse:
    path = req.route_params.get("path", "")
    try:
        status, headers, body = handle("/api/" + path, dict(req.params))
        return func.HttpResponse(body, status_code=status, headers=headers)
    except Exception as exc:
        # Avoid recording raw request/search URLs from chained network exceptions.
        logging.error("Unhandled school API failure (%s)", type(exc).__name__)
        return func.HttpResponse('{"error":"서비스 처리 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."}', status_code=500, mimetype="application/json")
