"""仓库计效管理（物流绩效）服务包。

模块划分：
  common                  —— 通用工具（Decimal/日期序列化、字符串归一化、缺表检测）
  bu_warehouse_service    —— BU-仓库对照（bidb.wh_perf_bu_warehouse）
  position_grade_service  —— 岗位级别定义（bidb.wh_perf_position_grade）
  coefficient_service     —— 岗位系数（只读 ucsdb.ent_post.coefficient）
  month_pool_service      —— 月度绩效池（bidb.wh_perf_month_pool，配送额 × k₀）

说明：所有业务表在 bidb 库；岗位/人员主数据在 ucsdb 库（同一连接跨 schema 全限定名访问）。
本包只做读写，不建表；建表脚本见 仓库计效系统_数据库变更_v1.2.sql，由用户/DBA 执行。
"""
