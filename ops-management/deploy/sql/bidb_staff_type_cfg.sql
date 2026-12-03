-- ============================================================
-- 员工岗位-类型映射配置表（现场服务工单 & 运输管理共用）
-- 目标库：bidb
-- 背景：每个员工在 ERP 有固定岗位，按岗位配置员工类型。
--       不修改 ucsdb.account / ent_post 等任何原表结构，只新增本表。
-- 岗位来源：ucsdb.ent_account_dept_post (ismain=1) + ucsdb.ent_post
-- 执行方式：用 bidb 库执行权限手工执行（可重复执行，幂等）
-- 对应文档：deploy/现场服务工单与运输管理_数据库文档.md
-- ============================================================

-- 员工类型字典（编码固定，配置页面按此下拉）：
--   LOGI_DRIVER      物流-司机      → 司机端：我的趟次 / 发车 / 到店 / 签收 / 关单 / 运输绩效
--   LOGI_REPAIR      物流-维修      → 改造师傅：我的工单 / 打卡 / 拍照 / 工单报表
--   LOGI_DISPATCHER  物流调度       → 派工 / 派车 / 调度监控
--   LOGI_MANAGER     物流管理       → 全量工单与运单 + 全部报表
--   STORE_STAFF      门店人员       → 发起工单申请 + 本店相关报表
--   PC_STAFF         PC人员         → APP 主要看报表（工单 / 运输 / 综合），按 report_scope_* 业务范围过滤
--   OP_STAFF         OP人员         → APP 主要看报表（工单 / 运输 / 综合），按 report_scope_* 业务范围过滤

CREATE TABLE IF NOT EXISTS bidb.ops_staff_type_cfg (
  id             BIGINT        NOT NULL AUTO_INCREMENT COMMENT '主键',
  postcode       VARCHAR(50)   NOT NULL                COMMENT 'ERP岗位编码（ucsdb.ent_post.postcode）',
  postname       VARCHAR(200)  NOT NULL DEFAULT ''     COMMENT 'ERP岗位名称快照',
  staff_type     VARCHAR(30)   NOT NULL                COMMENT '员工类型编码，见文件头字典',
  staff_type_name VARCHAR(100) NOT NULL DEFAULT ''     COMMENT '员工类型名称快照',
  report_scope_type  VARCHAR(20)   NOT NULL DEFAULT ''     COMMENT '报表业务范围维度：ALL/BRAND/STORE/LINE；空=未配置(不返回全量)',
  report_scope_value VARCHAR(1000) NOT NULL DEFAULT ''     COMMENT '报表业务范围值：品牌编码/门店店号/线路ID，多个以英文逗号分隔',
  status         TINYINT       NOT NULL DEFAULT 1      COMMENT '状态：1=启用 0=停用',
  created_time   DATETIME      NOT NULL                COMMENT '创建时间',
  updated_time   DATETIME      NOT NULL                COMMENT '更新时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_post_type (postcode, staff_type),
  KEY idx_type (staff_type, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='员工岗位-类型映射配置';

-- 说明：
-- 1. 一个岗位可配多个员工类型（如某岗位既是调度又是管理），取并集；
-- 2. 解析链路：登录 usercode → ucsdb.ent_account_dept_post(ismain=1) → postcode
--              → bidb.ops_staff_type_cfg → staff_type；
-- 3. staff_type 只决定业务入口与报表范围，菜单权限仍由 ops_role / ops_role_menu 控制；
-- 4. 未配置岗位的员工：仅有「提交人」基础入口，不进入司机 / 改造师傅 / 报表专属页面。
-- 5. v1.7：PC / OP 报表按各自业务范围细分，report_scope_type / report_scope_value 按岗位配置，
--    报表接口在角色过滤之上强制再按该范围过滤；已建旧库执行 bidb_staff_type_report_scope.sql（幂等）。
