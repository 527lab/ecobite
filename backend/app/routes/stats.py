"""統計 API（docs/API.md「公開統計」與 GET /api/stats/me）。"""

from flask import Blueprint, g, jsonify, request

from ..auth import login_required
from ..errors import ApiError
from ..services import stats as stats_service

bp = Blueprint("stats", __name__)

DEFAULT_TREND_DAYS = 7
MAX_TREND_DAYS = 90
DEFAULT_RANKING_LIMIT = 10
MAX_RANKING_LIMIT = 100


def _int_arg(name, default, low, high):
    raw = request.args.get(name)
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except ValueError:
        value = None
    if value is None or not low <= value <= high:
        raise ApiError(400, "validation_error", f"{name} 必須是 {low}~{high} 的整數")
    return value


@bp.get("/stats/overview")
def overview():
    return jsonify(stats_service.overview())


@bp.get("/stats/trend")
def trend():
    days = _int_arg("days", DEFAULT_TREND_DAYS, 1, MAX_TREND_DAYS)
    return jsonify(stats_service.trend(days))


@bp.get("/stats/stores-ranking")
def stores_ranking():
    limit = _int_arg("limit", DEFAULT_RANKING_LIMIT, 1, MAX_RANKING_LIMIT)
    return jsonify(stats_service.stores_ranking(limit))


@bp.get("/stats/me")
@login_required
def my_stats():
    """個人成就。consumer 與 merchant 皆可呼叫。

    選擇：merchant 的「個人成就」定義為自己下的訂單（商家帳號通常沒有訂單，因此回全 0），
    不回「自己店被取餐」的統計——那屬於商家端的營運數據，不是個人成就。
    """
    return jsonify(stats_service.user_stats(g.current_user.id))
