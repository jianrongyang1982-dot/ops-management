"""
菜单 / 角色 / 权限 / 个人收藏服务

权限模型：员工(ucsdb.account.usercode) -> 角色 -> 菜单
- 员工未分配任何角色：默认可见全部菜单（兼容升级，避免升级后无菜单可用）
- 员工分配了角色：取所有角色的菜单并集；任一角色 is_admin=1 则可见全部菜单
- 收藏夹只允许收藏当前用户有权限的菜单
"""
import logging
from typing import Any, Dict, List, Optional

from app.core.database import execute, fetch_all, fetch_one

logger = logging.getLogger(__name__)

T_MENU = "bidb.ops_menu"
T_ROLE = "bidb.ops_role"
T_USER_ROLE = "bidb.ops_user_role"
T_ROLE_MENU = "bidb.ops_role_menu"
T_FAV = "bidb.ops_user_favorite"
T_ACCOUNT = "ucsdb.account"

HOME_CODE = "/home"


def _val(row: Optional[Dict], key: str, default: Any = "") -> Any:
    if not row:
        return default
    v = row.get(key)
    return default if v is None else v


def _s(val: Any) -> str:
    return "" if val is None else str(val).strip()


def _assert_ready() -> None:
    try:
        fetch_one(f"SELECT COUNT(*) n FROM {T_MENU} LIMIT 1")
    except Exception as exc:
        raise RuntimeError("菜单权限数据表尚未创建，请先执行 deploy/sql/bidb_menu_permission.sql") from exc


# ---------------------------------------------------------------------------
# 菜单定义
# ---------------------------------------------------------------------------

def _menu_item(r: Dict) -> Dict[str, Any]:
    return {
        "code": _val(r, "menu_code"),
        "name": _val(r, "menu_name"),
        "name_en": _val(r, "menu_name_en"),
        "path": _val(r, "path"),
        "icon": _val(r, "icon"),
        "group_code": _val(r, "group_code"),
        "group_name": _val(r, "group_name"),
        "group_name_en": _val(r, "group_name_en"),
        "group_sort": int(_val(r, "group_sort", 0)),
        "sort_no": int(_val(r, "sort_no", 0)),
        "status": int(_val(r, "status", 1)),
        "parent_code": _val(r, "parent_code"),
        "menu_level": int(_val(r, "menu_level", 2)),
    }


def all_menus(include_home: bool = False) -> List[Dict[str, Any]]:
    """全部启用菜单（管理配置用）。默认排除首页（首页固定标签不参与配置）。"""
    _assert_ready()
    cond = "status=1" if include_home else "status=1 AND group_code<>'home'"
    rows = fetch_all(
        f"SELECT * FROM {T_MENU} WHERE {cond} ORDER BY group_sort, sort_no, id"
    )
    return [_menu_item(r) for r in rows]


def _tree_from(menus: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """把扁平菜单列表按 group_code + parent_code 组装成 2/3 级（可更深）菜单树。

    - 第 1 级 = group_code（虚拟分组，非行）
    - 第 2 级 = parent_code 为空的菜单
    - 第 3 级 = parent_code 指向某个第 2 级菜单的行（可继续嵌套）
    返回 groups[].menus[]，每项带 children[]（无子级时为 []）。
    """
    by_code: Dict[str, Dict[str, Any]] = {}
    for m in menus:
        node = dict(m)
        node["children"] = []
        by_code[m["code"]] = node

    roots: List[Dict[str, Any]] = []
    for m in menus:
        node = by_code[m["code"]]
        p = (m.get("parent_code") or "").strip()
        # 父级存在且非自身 → 挂到父级下；否则视为分组下的根菜单（第 2 级）
        if p and p in by_code and p != m["code"]:
            by_code[p]["children"].append(node)
        else:
            roots.append(node)

    def _sort(nodes: List[Dict[str, Any]]) -> None:
        nodes.sort(key=lambda n: (n.get("sort_no", 0), n.get("code", "")))
        for n in nodes:
            _sort(n["children"])

    _sort(roots)

    groups: Dict[str, Dict[str, Any]] = {}
    for n in roots:  # 仅「根菜单」参与分组；子菜单随父级下沉，不再单独成组
        g = groups.setdefault(n["group_code"], {
            "code": n["group_code"],
            "name": n["group_name"],
            "name_en": n["group_name_en"],
            "sort": n["group_sort"],
            "menus": [],
        })
        g["menus"].append(n)
    return sorted(groups.values(), key=lambda g: (g["sort"], g["code"]))


# ---------------------------------------------------------------------------
# 菜单配置（含停用项，带 id，供系统管理 → 菜单配置页编辑菜单号/序号）
# ---------------------------------------------------------------------------

def all_menu_items() -> List[Dict[str, Any]]:
    """全部菜单（含 id、含停用项），按 group_sort、sort_no 排序。"""
    _assert_ready()
    rows = fetch_all(
        f"SELECT * FROM {T_MENU} ORDER BY group_sort, sort_no, id"
    )
    out = []
    for r in rows:
        item = _menu_item(r)
        item["id"] = int(r["id"])
        out.append(item)
    return out


def update_menu_item(menu_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
    """修改单个菜单：菜单号(menu_code)、名称、英文名、菜单排序；组排序按整组同步。

    - 修改 menu_code 时：若 path 与原 menu_code 相同则一并同步，级联更新
      ops_role_menu / ops_user_favorite，避免授权与收藏丢失。
    - 修改 group_sort 时：对该 group_code 下所有菜单统一生效。
    """
    _assert_ready()
    row = fetch_one(f"SELECT * FROM {T_MENU} WHERE id=%s", (menu_id,))
    if not row:
        raise ValueError("菜单不存在")

    old_code = _val(row, "menu_code")
    group_code = _val(row, "group_code")
    new_code = _s(payload.get("menu_code")) or old_code

    if new_code != old_code and fetch_one(
        f"SELECT id FROM {T_MENU} WHERE menu_code=%s AND id<>%s", (new_code, menu_id)
    ):
        raise ValueError("菜单号已存在")

    sets: List[str] = ["menu_code=%s"]
    params: List[Any] = [new_code]
    if payload.get("menu_name") is not None:
        sets.append("menu_name=%s")
        params.append(_s(payload.get("menu_name")))
    if payload.get("menu_name_en") is not None:
        sets.append("menu_name_en=%s")
        params.append(_s(payload.get("menu_name_en")))
    if payload.get("sort_no") is not None:
        sets.append("sort_no=%s")
        params.append(int(payload.get("sort_no")))
    if payload.get("path") is not None:
        sets.append("path=%s")
        params.append(_s(payload.get("path")))
    if payload.get("icon") is not None:
        sets.append("icon=%s")
        params.append(_s(payload.get("icon")))
    # 父级菜单（支持 2/3 级）：空串=分组下二级；非空=挂到指定菜单下（三级）
    if payload.get("parent_code") is not None:
        parent = _s(payload.get("parent_code"))
        if parent:
            if parent == new_code:
                raise ValueError("上级菜单不能是自己")
            if not fetch_one(f"SELECT id FROM {T_MENU} WHERE menu_code=%s", (parent,)):
                raise ValueError("上级菜单不存在")
        sets.append("parent_code=%s")
        params.append(parent)
        sets.append("menu_level=%s")
        params.append(3 if parent else 2)
    # path 与原 menu_code 相同时同步，保持路由可达
    if new_code != old_code and _val(row, "path") == old_code:
        sets.append("path=%s")
        params.append(new_code)
    sets.append("updated_time=NOW()")
    params.append(menu_id)
    execute(f"UPDATE {T_MENU} SET {', '.join(sets)} WHERE id=%s", tuple(params))

    # 组排序：整组统一
    if payload.get("group_sort") is not None and group_code:
        execute(
            f"UPDATE {T_MENU} SET group_sort=%s, updated_time=NOW() WHERE group_code=%s",
            (int(payload.get("group_sort")), group_code),
        )

    # 菜单号变更级联（授权、收藏）
    if new_code != old_code:
        execute(f"UPDATE {T_ROLE_MENU} SET menu_code=%s WHERE menu_code=%s", (new_code, old_code))
        execute(f"UPDATE {T_FAV} SET menu_code=%s WHERE menu_code=%s", (new_code, old_code))

    return {"id": menu_id, "menu_code": new_code, "updated": True}


def create_menu_item(payload: Dict[str, Any]) -> Dict[str, Any]:
    """新增菜单（可作文件夹：path 留空 + 子菜单挂其下，构成三级）。

    必填：menu_code、menu_name、group_code、group_name。
    """
    _assert_ready()
    menu_code = _s(payload.get("menu_code"))
    menu_name = _s(payload.get("menu_name"))
    group_code = _s(payload.get("group_code"))
    group_name = _s(payload.get("group_name"))
    if not menu_code or not menu_name or not group_code or not group_name:
        raise ValueError("菜单号/名称/分组编码/分组名称不能为空")
    if fetch_one(f"SELECT id FROM {T_MENU} WHERE menu_code=%s", (menu_code,)):
        raise ValueError("菜单号已存在")

    parent = _s(payload.get("parent_code"))
    if parent:
        prows = fetch_one(f"SELECT group_code FROM {T_MENU} WHERE menu_code=%s", (parent,))
        if not prows:
            raise ValueError("上级菜单不存在")
        if _s(prows.get("group_code")) and _s(prows.get("group_code")) != group_code:
            raise ValueError("上级菜单必须与子菜单同分组")
    menu_level = 3 if parent else 2

    execute(
        f"""INSERT INTO {T_MENU}
            (menu_code, menu_name, menu_name_en, path, icon, group_code, group_name,
             group_name_en, group_sort, sort_no, status, parent_code, menu_level,
             created_time, updated_time)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW(),NOW())""",
        (menu_code, menu_name, _s(payload.get("menu_name_en")),
         _s(payload.get("path")), _s(payload.get("icon")), group_code, group_name,
         _s(payload.get("group_name_en") or group_name),
         int(payload.get("group_sort") or 0), int(payload.get("sort_no") or 0),
         int(payload.get("status", 1) if payload.get("status") is not None else 1),
         parent, menu_level),
    )
    # 新增菜单默认授予 ADMIN，避免上线后管理员自己也看不到
    execute(
        f"""INSERT INTO {T_ROLE_MENU} (role_code, menu_code, created_time)
            SELECT 'ADMIN', %s, NOW() FROM DUAL
            WHERE NOT EXISTS (SELECT 1 FROM {T_ROLE_MENU} WHERE role_code='ADMIN' AND menu_code=%s)""",
        (menu_code, menu_code),
    )
    return {"menu_code": menu_code, "created": True}


def delete_menu_item(menu_id: int) -> Dict[str, Any]:
    """删除菜单。存在子菜单时拒绝删除，避免树断裂。"""
    _assert_ready()
    row = fetch_one(f"SELECT * FROM {T_MENU} WHERE id=%s", (menu_id,))
    if not row:
        raise ValueError("菜单不存在")
    code = _val(row, "menu_code")
    if fetch_one(f"SELECT id FROM {T_MENU} WHERE parent_code=%s LIMIT 1", (code,)):
        raise ValueError("存在子菜单，请先删除或移动子菜单")
    execute(f"DELETE FROM {T_ROLE_MENU} WHERE menu_code=%s", (code,))
    execute(f"DELETE FROM {T_FAV} WHERE menu_code=%s", (code,))
    execute(f"DELETE FROM {T_MENU} WHERE id=%s", (menu_id,))
    return {"id": menu_id, "menu_code": code, "deleted": True}


# ---------------------------------------------------------------------------
# 权限判定
# ---------------------------------------------------------------------------

def user_role_codes(usercode: str) -> List[str]:
    rows = fetch_all(
        f"""SELECT ur.role_code FROM {T_USER_ROLE} ur
            JOIN {T_ROLE} r ON r.role_code=ur.role_code AND r.status=1
            WHERE ur.usercode=%s""",
        (usercode,),
    )
    return [r["role_code"] for r in rows]


def accessible_menus(usercode: str) -> List[Dict[str, Any]]:
    """当前用户有权限的菜单（已排除首页）。"""
    _assert_ready()
    roles = user_role_codes(usercode)
    if not roles:
        # 未分配角色：兼容升级，全部菜单
        return all_menus()
    marks = ",".join(["%s"] * len(roles))
    admin = fetch_one(
        f"SELECT id FROM {T_ROLE} WHERE is_admin=1 AND status=1 AND role_code IN ({marks}) LIMIT 1",
        tuple(roles),
    )
    if admin:
        return all_menus()
    rows = fetch_all(
        f"""SELECT DISTINCT m.* FROM {T_MENU} m
            JOIN {T_ROLE_MENU} rm ON rm.menu_code=m.menu_code
            WHERE rm.role_code IN ({marks}) AND m.status=1 AND m.group_code<>'home'
            ORDER BY m.group_sort, m.sort_no, m.id""",
        tuple(roles),
    )
    menus = [_menu_item(r) for r in rows]
    # 自动补齐祖先文件夹：只要能看到任一子菜单，其父级文件夹就必须出现在树上，
    # 否则前端无法把子菜单挂到父级下（文件夹本身不要求单独授权）。
    have = {m["code"] for m in menus}
    try:
        raw = fetch_all(f"SELECT * FROM {T_MENU}")
        rawmap = {r["menu_code"]: r for r in raw}
        extra = set()
        for m in list(menus):
            p = _s(rawmap.get(m["code"], {}).get("parent_code"))
            while p and p in rawmap and p not in have and p not in extra:
                extra.add(p)
                p = _s(rawmap[p].get("parent_code"))
        if extra:
            menus.extend(_menu_item(rawmap[c]) for c in extra)
    except Exception:  # 列未迁移时忽略，按老逻辑返回
        pass
    return menus


def accessible_codes(usercode: str) -> List[str]:
    return [m["code"] for m in accessible_menus(usercode)]


def my_menus(usercode: str) -> Dict[str, Any]:
    """左侧动态菜单 + 收藏夹配置可选菜单。"""
    menus = accessible_menus(usercode)
    return {
        "groups": _tree_from(menus),
        "menus": menus,
        "codes": [m["code"] for m in menus],
        "has_role_limit": bool(user_role_codes(usercode)),
    }


def require_menu_access(usercode: str, menu_code: str) -> None:
    if menu_code not in accessible_codes(usercode):
        raise ValueError("无权访问该菜单")


# ---------------------------------------------------------------------------
# 按钮 / 功能（动作）权限
# ---------------------------------------------------------------------------
# 在「菜单可见」之上，按角色再控制页面内的功能按钮（查看/查询/导出/新增/编辑/删除/导入）。
# 策略：
#   - ADMIN(is_admin=1) 与「未分配角色」用户：拥有全部动作（兼容现网）；
#   - 其它角色：取所配动作；某角色在某个菜单下未配置动作 = 该动作被禁止（默认禁止）。
#   - 若动作表尚未创建：视为全部动作（安全兜底，避免误锁）。
T_ROLE_ACTION = "bidb.ops_role_menu_action"

# 动作（按钮）总字典：所有页面可能出现的按钮动作都在这里登记一次，
# 每个菜单通过 MENU_ACTIONS 声明「本页实际有哪些按钮」。
ACTION_DEFS: List[Dict[str, str]] = [
    {"code": "view", "name": "查看", "name_en": "View"},
    {"code": "query", "name": "查询", "name_en": "Query"},
    {"code": "export", "name": "导出", "name_en": "Export"},
    {"code": "print", "name": "打印", "name_en": "Print"},
    {"code": "create", "name": "新增", "name_en": "Create"},
    {"code": "edit", "name": "修改", "name_en": "Edit"},
    {"code": "save", "name": "保存", "name_en": "Save"},
    {"code": "delete", "name": "删除", "name_en": "Delete"},
    {"code": "import", "name": "导入", "name_en": "Import"},
    {"code": "download_template", "name": "下载模板", "name_en": "Download Template"},
    {"code": "start_import", "name": "开始导入", "name_en": "Start Import"},
    {"code": "sync", "name": "同步", "name_en": "Sync"},
    {"code": "column_setting", "name": "列设置", "name_en": "Column Setting"},
    {"code": "logistics_op", "name": "物流操作", "name_en": "Logistics Op"},
    {"code": "reset_flag", "name": "重置标志", "name_en": "Reset Flag"},
    {"code": "confirm", "name": "确认", "name_en": "Confirm"},
    {"code": "cancel_confirm", "name": "取消确认", "name_en": "Cancel Confirm"},
    {"code": "allocate", "name": "分摊", "name_en": "Allocate"},
    {"code": "init", "name": "初始化", "name_en": "Initialize"},
    {"code": "generate", "name": "生成", "name_en": "Generate"},
    {"code": "gen_purchase", "name": "生成采购目标", "name_en": "Generate Purchase Target"},
    {"code": "import_untaxed", "name": "导入未税目标", "name_en": "Import Untaxed Target"},
    {"code": "gen_country", "name": "生成国家销售目标", "name_en": "Generate Country Sales Target"},
    {"code": "gen_total", "name": "生成合计", "name_en": "Generate Total"},
    {"code": "country_tax", "name": "国家税率", "name_en": "Country Tax"},
    {"code": "validate", "name": "校验", "name_en": "Validate"},
    {"code": "upload", "name": "上传", "name_en": "Upload"},
    {"code": "recheck", "name": "复核", "name_en": "Recheck"},
    {"code": "assign", "name": "指派", "name_en": "Assign"},
    {"code": "start", "name": "开始", "name_en": "Start"},
    {"code": "submit_result", "name": "提交结果", "name_en": "Submit Result"},
    {"code": "pass", "name": "通过", "name_en": "Pass"},
    {"code": "reject", "name": "驳回", "name_en": "Reject"},
    {"code": "force_close", "name": "强制关闭", "name_en": "Force Close"},
    {"code": "kick", "name": "强制下线", "name_en": "Force Offline"},
    {"code": "clear", "name": "清空", "name_en": "Clear"},
    {"code": "reset_pwd", "name": "重置密码", "name_en": "Reset Password"},
    {"code": "mark", "name": "标记", "name_en": "Mark"},
    {"code": "dict_query", "name": "字典查询", "name_en": "Dict Query"},
    {"code": "calc", "name": "测算", "name_en": "Calculate"},
    {"code": "edit_curve", "name": "编辑曲线", "name_en": "Edit Curve"},
    {"code": "preview", "name": "预览", "name_en": "Preview"},
]
_ACTION_DEF_BY_CODE: Dict[str, Dict[str, str]] = {a["code"]: a for a in ACTION_DEFS}

# 兼容旧引用（原全局目录）
ACTION_CATALOG = ACTION_DEFS

# 未单独声明的普通查询页默认拥有的按钮
DEFAULT_ACTIONS: List[str] = ["query", "export"]

# 「菜单(menu_code) → 本页按钮动作」声明表。
# 未列出的菜单使用 DEFAULT_ACTIONS；path 为空的文件夹菜单没有按钮（自动返回 []）。
# 说明：只登记前端页面上真实存在的按钮，避免配置页出现「不存在的按钮」。
MENU_ACTIONS: Dict[str, List[str]] = {
    # 说明：本表由各页面实际接入的 v-action 按钮自动推导而来（改页面按钮后需同步）。
    # 未列出的菜单默认使用 DEFAULT_ACTIONS；path 为空的文件夹菜单返回 []（无按钮）。
    # ---- bu ----
    "/bu/brand": ["save"],
    "/bu/definition": ["create", "export", "import", "query", "save", "start_import"],
    # ---- container ----
    "/container/air-list": ["create", "query", "save"],
    "/container/air-query": ["query"],
    "/container/list": ["create", "download_template", "import", "query", "save", "start_import", "sync"],
    "/container/query": ["query"],
    # ---- inventory ----
    "/inventory/category-inventory": ["export", "query"],
    "/inventory/in-transit": ["export", "query"],
    "/inventory/inventory": ["export", "query"],
    "/inventory/inventory-ledger": ["export", "query"],
    "/inventory/slow-moving": ["export", "query"],
    # ---- issue ----
    "/issue/assigned": ["query"],
    "/issue/monitor": ["assign", "query"],
    "/issue/my": ["query"],
    "/issue/roles": ["query"],
    # ---- master ----
    "/master/brand": ["export", "query"],
    "/master/category": ["export", "query"],
    "/master/goods": ["export", "query", "view"],
    "/master/goods-shop": ["export", "query"],
    "/master/place": ["export", "query"],
    "/master/shop": ["export", "query", "view"],
    "/master/vender": ["export", "query"],
    # ---- notice ----
    "/notice/list": ["query"],
    "/notice/manage": ["query", "save"],
    "/notice/publish": ["create", "preview"],
    # ---- order ----
    "/order/delivery-check": ["recheck", "upload"],
    "/order/purchase-query": ["export", "query"],
    "/order/ration-diff": ["query"],
    # ---- otb ----
    "/otb/brand": ["confirm", "edit_curve", "generate", "preview", "query", "save"],
    "/otb/brand-category": ["query", "save"],
    "/otb/category": ["create", "query", "save"],
    "/otb/dashboard": ["calc", "edit", "import", "query", "save", "start_import", "validate"],
    "/otb/otb_brand_season": ["create", "save"],
    "/otb/otb_business_fiscal_year": ["create", "save"],
    "/otb/otb_category_plan": ["export", "import", "save"],
    "/otb/otb_category_price_band": ["create", "delete", "download_template", "import", "save", "start_import"],
    "/otb/otb_country_tax": ["create", "export", "query", "save"],
    "/otb/otb_currencyExchangeRate": ["create", "export", "save", "sync"],
    "/otb/otb_merchandise_plan": ["create", "download_template", "import", "init", "save", "start_import"],
    "/otb/otb_param_setting": ["create", "export", "query", "save"],
    "/otb/otb_purchase_target_split": ["allocate", "cancel_confirm", "confirm", "export", "init", "query"],
    "/otb/otb_sales_target": ["confirm", "country_tax", "export", "gen_total", "import", "start_import"],
    "/otb/otb_sales_target_query": ["export"],
    "/otb/otb_sales_target_split": ["cancel_confirm", "confirm", "export"],
    "/otb/otb_shop": ["create", "delete", "download_template", "edit", "export", "import", "query", "save", "start_import", "sync", "view"],
    "/otb/otb_shop_sales_query": ["export", "query"],
    "/otb/otb_shop_target": ["confirm", "export", "gen_country", "import_untaxed", "query", "start_import"],
    "/otb/product-shipment": ["download_template", "export", "import", "query", "start_import"],
    "/otb/replenishment": ["query", "save"],
    "/otb/sales-curve": ["save"],
    # ---- report ----
    "/report/container-acceptance": ["export", "query"],
    "/report/delivery-note": ["export", "query"],
    "/report/product-tracking": ["export", "query"],
    "/report/purchase-order": ["export", "query"],
    "/report/return-notice": ["export", "query"],
    "/report/return-tracking": ["export", "query"],
    "/report/shipping-notice": ["export", "query"],
    # ---- system ----
    "/system/data-permission": ["create", "query", "save"],
    "/system/login-log": ["export", "query"],
    "/system/menu-config": ["create", "query", "save"],
    "/system/online-users": ["export", "kick", "query", "save"],
    "/system/permission": ["assign", "create", "query", "save"],
    "/system/personnel": ["query", "reset_pwd"],
    # ---- whperf ----
    "/whperf/bu-warehouse": ["create", "query", "save"],
    "/whperf/month-pool": ["query", "save", "sync"],
    "/whperf/payroll-calc": ["calc"],
    "/whperf/position-coefficient": ["query"],
    "/whperf/position-grade": ["create", "save"],
}


def menu_action_codes(menu_code: str, has_path: bool = True) -> List[str]:
    """某菜单可用的动作编码列表。文件夹（path 为空）返回 []。"""
    if not has_path:
        return []
    return MENU_ACTIONS.get(menu_code, DEFAULT_ACTIONS)


def menu_actions_map() -> Dict[str, List[str]]:
    """全部菜单的动作编码映射：{menu_code: [action_code, ...]}（用于权限配置页逐菜单渲染）。"""
    out: Dict[str, List[str]] = {}
    for m in all_menus():
        out[m["code"]] = menu_action_codes(m["code"], bool(m.get("path")))
    return out


def action_defs_for(menu_code: str, has_path: bool = True) -> List[Dict[str, str]]:
    """某菜单的动作定义列表（含中英文名），按 ACTION_DEFS 顺序返回。"""
    codes = set(menu_action_codes(menu_code, has_path))
    return [a for a in ACTION_DEFS if a["code"] in codes]


def _action_ready() -> bool:
    try:
        fetch_one(f"SELECT COUNT(*) n FROM {T_ROLE_ACTION} LIMIT 1")
        return True
    except Exception:
        return False


def role_menu_actions(role_code: str) -> List[Dict[str, Any]]:
    """某角色已配置的动作权限（[{menu_code, action_code}]）。"""
    if not _action_ready():
        return []
    rows = fetch_all(
        f"SELECT menu_code, action_code FROM {T_ROLE_ACTION} WHERE role_code=%s",
        (role_code,),
    )
    return [{"menu_code": r["menu_code"], "action_code": r["action_code"]} for r in rows]


def save_role_menu_actions(role_code: str, items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """全量替换某角色的动作权限。items=[{menu_code, action_code}]。"""
    _assert_ready()
    role = fetch_one(f"SELECT * FROM {T_ROLE} WHERE role_code=%s", (role_code,))
    if not role:
        raise ValueError("角色不存在")
    if int(_val(role, "is_admin", 0)) == 1:
        raise ValueError("超级管理员默认拥有全部权限，无需配置")
    if not _action_ready():
        raise RuntimeError("按钮权限数据表尚未创建，请先执行 deploy/sql/bidb_role_menu_action.sql")
    menus = all_menus()
    path_map = {m["code"]: bool(m.get("path")) for m in menus}
    valid_menus = set(path_map.keys())
    clean: List[tuple] = []
    seen = set()
    for it in items or []:
        mc = _s(it.get("menu_code"))
        ac = _s(it.get("action_code"))
        if mc not in valid_menus:
            continue
        # 校验动作必须是「该菜单」实际拥有的按钮，防止跨页越权写入
        allowed = set(menu_action_codes(mc, path_map.get(mc, True)))
        if ac in allowed and (mc, ac) not in seen:
            seen.add((mc, ac))
            clean.append((mc, ac))
    execute(f"DELETE FROM {T_ROLE_ACTION} WHERE role_code=%s", (role_code,))
    for mc, ac in clean:
        execute(
            f"""INSERT INTO {T_ROLE_ACTION} (role_code, menu_code, action_code, created_time)
                VALUES (%s, %s, %s, NOW())""",
            (role_code, mc, ac),
        )
    return {"role_code": role_code, "count": len(clean)}


def user_action_permissions(usercode: str) -> Dict[str, Any]:
    """当前用户动作权限：{is_super, actions:{menu_code:[action...]}}。

    is_super=True 表示不受限（管理员/未分配角色/动作表未建）。
    """
    roles = user_role_codes(usercode)
    if not roles:
        return {"is_super": True, "actions": {}}
    marks = ",".join(["%s"] * len(roles))
    admin = fetch_one(
        f"SELECT id FROM {T_ROLE} WHERE is_admin=1 AND status=1 AND role_code IN ({marks}) LIMIT 1",
        tuple(roles),
    )
    if admin:
        return {"is_super": True, "actions": {}}
    if not _action_ready():
        return {"is_super": True, "actions": {}}
    rows = fetch_all(
        f"SELECT menu_code, action_code FROM {T_ROLE_ACTION} WHERE role_code IN ({marks})",
        tuple(roles),
    )
    agg: Dict[str, set] = {}
    for r in rows:
        agg.setdefault(r["menu_code"], set()).add(r["action_code"])
    allowed = set(accessible_codes(usercode))
    actions = {mc: sorted(s) for mc, s in agg.items() if mc in allowed}
    return {"is_super": False, "actions": actions}


def has_action(usercode: str, menu_code: str, action: str) -> bool:
    perm = user_action_permissions(usercode)
    if perm["is_super"]:
        return True
    return action in perm["actions"].get(menu_code, [])


# ---------------------------------------------------------------------------
# 个人收藏
# ---------------------------------------------------------------------------

def my_favorites(usercode: str) -> List[Dict[str, Any]]:
    """返回当前用户收藏菜单（仅保留其仍有权限的项）。"""
    _assert_ready()
    allowed = set(accessible_codes(usercode))
    rows = fetch_all(
        f"""SELECT f.menu_code, f.sort_no, f.created_time,
                   m.menu_name, m.menu_name_en, m.path, m.icon
            FROM {T_FAV} f
            LEFT JOIN {T_MENU} m ON m.menu_code=f.menu_code
            WHERE f.usercode=%s
            ORDER BY f.sort_no, f.id""",
        (usercode,),
    )
    out = []
    for r in rows:
        code = _val(r, "menu_code")
        if code not in allowed:
            continue
        out.append({
            "code": code,
            "name": _val(r, "menu_name"),
            "name_en": _val(r, "menu_name_en"),
            "path": _val(r, "path"),
            "icon": _val(r, "icon"),
            "sort_no": int(_val(r, "sort_no", 0)),
        })
    return out


def save_favorites(usercode: str, menu_codes: List[str]) -> List[Dict[str, Any]]:
    """批量保存收藏（全量替换）。只允许收藏有权限的菜单。"""
    _assert_ready()
    allowed = set(accessible_codes(usercode))
    codes = []
    for c in menu_codes or []:
        c = str(c).strip()
        if c and c in allowed and c not in codes:
            codes.append(c)
    execute(f"DELETE FROM {T_FAV} WHERE usercode=%s", (usercode,))
    for i, code in enumerate(codes):
        execute(
            f"""INSERT INTO {T_FAV} (usercode, menu_code, sort_no, created_time)
                VALUES (%s, %s, %s, NOW())""",
            (usercode, code, i),
        )
    return my_favorites(usercode)


# ---------------------------------------------------------------------------
# 角色管理
# ---------------------------------------------------------------------------

def _role_item(r: Dict) -> Dict[str, Any]:
    return {
        "id": int(r["id"]),
        "role_code": _val(r, "role_code"),
        "role_name": _val(r, "role_name"),
        "role_name_en": _val(r, "role_name_en"),
        "remark": _val(r, "remark"),
        "is_admin": bool(int(_val(r, "is_admin", 0))),
        "status": int(_val(r, "status", 1)),
        "menu_count": int(_val(r, "menu_count", 0)),
        "user_count": int(_val(r, "user_count", 0)),
    }


def roles() -> List[Dict[str, Any]]:
    _assert_ready()
    rows = fetch_all(
        f"""SELECT r.*,
              (SELECT COUNT(*) FROM {T_ROLE_MENU} rm WHERE rm.role_code=r.role_code) menu_count,
              (SELECT COUNT(*) FROM {T_USER_ROLE} ur WHERE ur.role_code=r.role_code) user_count
            FROM {T_ROLE} r ORDER BY r.id"""
    )
    return [_role_item(r) for r in rows]


def add_role(role_code: str, role_name: str, role_name_en: str = "",
             remark: str = "", is_admin: bool = False) -> Dict[str, Any]:
    _assert_ready()
    role_code = (role_code or "").strip()
    role_name = (role_name or "").strip()
    if not role_code or not role_name:
        raise ValueError("角色编码和名称不能为空")
    if fetch_one(f"SELECT id FROM {T_ROLE} WHERE role_code=%s", (role_code,)):
        raise ValueError("角色编码已存在")
    execute(
        f"""INSERT INTO {T_ROLE} (role_code, role_name, role_name_en, remark, is_admin, status, created_time, updated_time)
            VALUES (%s, %s, %s, %s, %s, 1, NOW(), NOW())""",
        (role_code, role_name, role_name_en or "", remark or "", 1 if is_admin else 0),
    )
    return {"role_code": role_code, "created": True}


def update_role(role_id: int, role_name: str, role_name_en: str = "",
                remark: str = "", status: int = 1, is_admin: bool = False) -> Dict[str, Any]:
    _assert_ready()
    row = fetch_one(f"SELECT * FROM {T_ROLE} WHERE id=%s", (role_id,))
    if not row:
        raise ValueError("角色不存在")
    execute(
        f"""UPDATE {T_ROLE} SET role_name=%s, role_name_en=%s, remark=%s,
            status=%s, is_admin=%s, updated_time=NOW() WHERE id=%s""",
        (role_name or "", role_name_en or "", remark or "", int(status),
         1 if is_admin else 0, role_id),
    )
    return {"id": role_id, "updated": True}


def delete_role(role_id: int) -> Dict[str, Any]:
    _assert_ready()
    row = fetch_one(f"SELECT * FROM {T_ROLE} WHERE id=%s", (role_id,))
    if not row:
        raise ValueError("角色不存在")
    code = row["role_code"]
    execute(f"DELETE FROM {T_ROLE_MENU} WHERE role_code=%s", (code,))
    execute(f"DELETE FROM {T_USER_ROLE} WHERE role_code=%s", (code,))
    execute(f"DELETE FROM {T_ROLE} WHERE id=%s", (role_id,))
    return {"id": role_id, "deleted": True}


def role_menus(role_code: str) -> List[str]:
    _assert_ready()
    role = fetch_one(f"SELECT * FROM {T_ROLE} WHERE role_code=%s", (role_code,))
    if not role:
        raise ValueError("角色不存在")
    if int(_val(role, "is_admin", 0)) == 1:
        return [m["code"] for m in all_menus()]
    rows = fetch_all(
        f"SELECT menu_code FROM {T_ROLE_MENU} WHERE role_code=%s", (role_code,)
    )
    return [r["menu_code"] for r in rows]


def save_role_menus(role_code: str, menu_codes: List[str]) -> Dict[str, Any]:
    _assert_ready()
    role = fetch_one(f"SELECT * FROM {T_ROLE} WHERE role_code=%s", (role_code,))
    if not role:
        raise ValueError("角色不存在")
    if int(_val(role, "is_admin", 0)) == 1:
        raise ValueError("超级管理员默认拥有全部菜单，无需配置")
    valid = set(m["code"] for m in all_menus())
    codes = [c for c in dict.fromkeys(menu_codes or []) if c in valid]
    execute(f"DELETE FROM {T_ROLE_MENU} WHERE role_code=%s", (role_code,))
    for code in codes:
        execute(
            f"INSERT INTO {T_ROLE_MENU} (role_code, menu_code, created_time) VALUES (%s, %s, NOW())",
            (role_code, code),
        )
    return {"role_code": role_code, "count": len(codes)}


# ---------------------------------------------------------------------------
# 员工-角色分配
# ---------------------------------------------------------------------------

def user_roles(usercode: str) -> List[str]:
    _assert_ready()
    return user_role_codes(usercode)


def assign_user_roles(usercode: str, role_codes: List[str]) -> Dict[str, Any]:
    _assert_ready()
    usercode = (usercode or "").strip()
    if not usercode:
        raise ValueError("员工账号不能为空")
    if not fetch_one(f"SELECT id FROM {T_ACCOUNT} WHERE usercode=%s AND dbsplitcode='1' LIMIT 1", (usercode,)):
        raise ValueError("员工账号不存在")
    codes = [c for c in dict.fromkeys(role_codes or []) if c]
    if codes:
        marks = ",".join(["%s"] * len(codes))
        valid = set(r["role_code"] for r in fetch_all(
            f"SELECT role_code FROM {T_ROLE} WHERE status=1 AND role_code IN ({marks})", tuple(codes)
        ))
        codes = [c for c in codes if c in valid]
    execute(f"DELETE FROM {T_USER_ROLE} WHERE usercode=%s", (usercode,))
    for code in codes:
        execute(
            f"INSERT INTO {T_USER_ROLE} (usercode, role_code, created_time) VALUES (%s, %s, NOW())",
            (usercode, code),
        )
    return {"usercode": usercode, "roles": codes}


def search_users(keyword: str = "", page: int = 1, page_size: int = 20) -> Dict[str, Any]:
    _assert_ready()
    where = "dbsplitcode='1'"
    params: List[Any] = []
    if keyword:
        kw = f"%{keyword.strip()}%"
        where += " AND (usercode LIKE %s OR accountname LIKE %s)"
        params.extend([kw, kw])
    total = fetch_one(f"SELECT COUNT(*) n FROM {T_ACCOUNT} WHERE {where}", tuple(params))["n"]
    rows = fetch_all(
        f"""SELECT usercode, accountname FROM {T_ACCOUNT}
            WHERE {where} ORDER BY usercode LIMIT %s OFFSET %s""",
        tuple(params) + (page_size, (page - 1) * page_size),
    )
    items = []
    for r in rows:
        uc = r["usercode"]
        items.append({
            "usercode": uc,
            "accountname": _val(r, "accountname"),
            "roles": user_role_codes(uc),
        })
    return {"items": items, "total": int(total), "page": page, "page_size": page_size}
