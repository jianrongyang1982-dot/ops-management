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
