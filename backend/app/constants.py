"""全站共用常數。減碳係數只在這裡定義，不要散落各處（見 docs/SPEC.md）。"""

# 每拯救 1 kg 食物約減少的 kg CO2e（來源見 docs/SPEC.md「永續量化」）
CO2E_PER_KG = 2.7

# 單筆訂單可預訂的最大份數
MAX_ORDER_QUANTITY = 5

ROLE_CONSUMER = "consumer"
ROLE_MERCHANT = "merchant"
ROLES = (ROLE_CONSUMER, ROLE_MERCHANT)

ORDER_RESERVED = "reserved"
ORDER_COMPLETED = "completed"
ORDER_CANCELLED = "cancelled"
ORDER_STATUSES = (ORDER_RESERVED, ORDER_COMPLETED, ORDER_CANCELLED)

# 類別 key → 中文名稱（順序即 /api/categories 的順序）
CATEGORIES = {
    "bakery": "麵包烘焙",
    "bento": "便當正餐",
    "drink": "飲品",
    "snack": "點心小食",
    "blindbox": "惜食盲盒",
}

# 核銷碼字元集：大寫英數，去除易混淆字元 0/O/1/I
VERIFY_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
VERIFY_CODE_LENGTH = 8

PASSWORD_MIN_LENGTH = 8
