-- ============================================================
-- 报障模块：为指定用户配置 IT_ADMIN 角色（使其可指派/强制关闭工单）
-- 目标库：bidb（脚本内跨库引用 ucsdb / ipcmdb）
-- 背景：工单详情页"指派"按钮仅在 IT_ADMIN 角色下显示；
--       当前用户 yjr（杨建荣）未配置该角色导致无法派单。
-- 执行方式：手工执行（幂等，可重复执行）
-- ============================================================

-- ------------------------------------------------------------
-- 方式一（推荐）：自动取 yjr 的岗位编码，插入 IT_ADMIN 角色配置
-- 说明：user_roles() 取用户所有岗位的并集，因此把 yjr 当前所有岗位
--       都配成 IT_ADMIN，确保角色解析一定能命中。
-- ------------------------------------------------------------
INSERT INTO bidb.ops_issue_role_cfg (postcode, postname, role, status, created_time)
SELECT DISTINCT
    e.postcode,
    COALESCE(p.postname, '') AS postname,
    'IT_ADMIN' AS role,
    1 AS status,
    NOW() AS created_time
FROM ucsdb.ent_account_dept_post e
LEFT JOIN ucsdb.ent_post p
    ON e.postcode = p.postcode AND p.dbsplitcode = '1'
WHERE e.usercode = 'yjr'
  AND e.dbsplitcode = '1'
  AND e.postcode IS NOT NULL
  AND e.postcode <> ''
  AND NOT EXISTS (
      SELECT 1 FROM bidb.ops_issue_role_cfg c
      WHERE c.postcode = e.postcode AND c.role = 'IT_ADMIN'
  );

-- ------------------------------------------------------------
-- 方式二（可选）：如果你只想指定某一个岗位，把下面的 postcode 改成实际岗位编码后执行
-- 先查 yjr 的岗位：
--   SELECT e.postcode, p.postname, e.ismain
--   FROM ucsdb.ent_account_dept_post e
--   LEFT JOIN ucsdb.ent_post p ON e.postcode=p.postcode AND p.dbsplitcode='1'
--   WHERE e.usercode='yjr' AND e.dbsplitcode='1';
-- 再插入（示例，替换 '岗位编码' 和 '岗位名称'）：
--   INSERT INTO bidb.ops_issue_role_cfg (postcode, postname, role, status, created_time)
--   SELECT '岗位编码', '岗位名称', 'IT_ADMIN', 1, NOW()
--   WHERE NOT EXISTS (
--     SELECT 1 FROM bidb.ops_issue_role_cfg WHERE postcode='岗位编码' AND role='IT_ADMIN'
--   );
-- ------------------------------------------------------------

-- ------------------------------------------------------------
-- 验证：执行后应能看到 yjr 命中 IT_ADMIN 角色
--   SELECT c.postcode, c.postname, c.role, c.status
--   FROM bidb.ops_issue_role_cfg c
--   WHERE c.role='IT_ADMIN'
--     AND c.postcode IN (
--       SELECT postcode FROM ucsdb.ent_account_dept_post
--       WHERE usercode='yjr' AND dbsplitcode='1'
--     );
--
-- 配置完成后，重新登录（刷新 /issue/my-role 缓存）即可在工单详情页看到"指派"控件。
-- ------------------------------------------------------------
