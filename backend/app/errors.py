from flask import jsonify
from werkzeug.exceptions import HTTPException

_CODES = {
    400: ("validation_error", "請求內容有誤"),
    401: ("unauthorized", "請先登入"),
    403: ("forbidden", "沒有權限執行此操作"),
    404: ("not_found", "找不到資源"),
    405: ("method_not_allowed", "不支援此請求方法"),
    409: ("conflict", "資料衝突"),
    500: ("internal_error", "伺服器發生錯誤，請稍後再試"),
}


class ApiError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def error_response(status, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(err):
        return error_response(err.status, err.code, err.message)

    @app.errorhandler(HTTPException)
    def handle_http_exception(err):
        status = err.code or 500
        code, message = _CODES.get(status, ("http_error", "請求失敗"))
        return error_response(status, code, message)

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        app.logger.exception("Unhandled exception: %s", err)
        code, message = _CODES[500]
        return error_response(500, code, message)
