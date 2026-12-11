# MMS 2027 OTB 编制系统 · 十菜单开发文档

> 版本：v1.1（实现对齐版：3 组 16 项菜单、65 个接口、表结构以落地 schema 为准）  
> 目标工程：`D:\WestlakeGroup\code\BlackFortune\sc-control-tower`  
> 公式权威来源：`MMS2027_OTB采买目标_流程与呈现规格_终版.html`  
> 原则：append-only、源表只读、镜像表隔离、逐级确认、不改动既有 OTB/XB 模块。

> **变更（2026-12-11）**：基本设定中的「品类人员」已迁出本模块，改为
> **系统管理 → 数据权限管理**（`/system/data-permission`），按人员配置可访问的**品类**与**品牌**，
> 授权全局生效（不分财年、BU）。表 `bidb.ops_user_category` / `bidb.ops_user_brand`，
> 脚本 `deploy/sql/bidb_data_permission.sql`，页面 `frontend/src/views/system/DataPermission.vue`。
> 下文第 4 节、接口清单、前端清单中涉及 `/otb/otb_category_owner` 的描述为历史记录，
> 旧菜单已置 `status=0`，`OtbCategoryOwner.vue` 仅保留作回滚用。

---

## 1. 范围与总体流程

本次开发把 MMS 2027 OTB 编制拆为 **3 个菜单组、17 项菜单**（13 个新增 + 4 个既有菜单并入基本设定），独立于既有 `otb-group`（OTB与商品补货），不再混排。标题「十菜单」为需求初期名称，沿用不改：

| 分组 | group_code | group_sort | 菜单数 |
| --- | --- | --- | --- |
| 基本设定 | `otb-basic-group` | 1 | 11（7 个 OTB 设定 + 原「OTB设定」组 4 项） |
| 目标制定 | `otb-target-group` | 2 | 3 |
| 目标分解 | `otb-split-group` | 3 | 3 |

```
基本设定〔BU定义 → 业务财年 → BU-品牌关系 → 品牌-品类关系 → 品类人员 → OTB门店 → 币种转换 → 国家税率 → 商品企划 → 月度销售曲线 → OTB参数维护〕
目标制定〔门店销售目标 → 销售目标制定（国家销售目标，手工导入 / 由门店目标自动生成，确认后生成总销售目标）→ 销售目标查询〕
目标分解〔销售分解 → 采购分解 → 品类分解〕
```

> 菜单路径保持不变，只调整分组与排序：**门店目标在前（目标制定 1），国家目标在后（目标制定 3）**，符合「门店 → 国家 → 总目标」的数据依赖方向。

| 分组   | 序 | 菜单     | 路径                               |
| ---- | - | ------ | -------------------------------- |
| 基本设定 | 1 | BU定义   | `/bu/definition`                 |
|      | 2 | 业务财年   | `/otb/otb_business_fiscal_year`  |
|      | 3 | BU-品牌关系 | `/bu/brand`                      |
|      | 4 | 品牌-品类关系 | `/otb/brand-category`            |
|      | 5 | 品类人员   | `/otb/otb_category_owner`        |
|      | 6 | OTB门店  | `/otb/otb_shop`                  |
|      | 7 | 币种转换   | `/otb/otb_currencyExchangeRate`  |
|      | 8 | 国家税率   | `/otb/otb_country_tax`           |
|      | 9 | 商品企划   | `/otb/otb_merchandise_plan`      |
|      | 10 | 月度销售曲线 | `/otb/sales-curve`              |
|      | 11 | OTB参数维护 | `/otb/otb_param_setting`         |
| 目标制定 | 1 | 门店销售目标 | `/otb/otb_shop_target`           |
|      | 2 | 门店销售查询 | `/otb/otb_shop_sales_query`      |
|      | 3 | 销售目标制定 | `/otb/otb_sales_target`          |
|      | 4 | 销售目标查询 | `/otb/otb_sales_target_query`    |
| 目标分解 | 1 | 销售分解 | `/otb/otb_sales_target_split`    |
|      | 2 | 采购分解 | `/otb/otb_purchase_target_split` |
|      | 3 | 品类分解   | `/otb/otb_category_plan`         |

**关键约束**

- 门店、汇率：**只维护 `OTB_` 前缀的本地镜像表**，`mdmbasedb.shop` / `mdmbasedb.currencyExchangeRate` 只读同步，不回写源表。
- 人员岗位：从 `ucsdb.account` → `ucsdb.ent_account_dept_post`（`ismain=1` 主岗位）→ `ucsdb.ent_post.postname` 解析，快照写入配置表。
- 品牌-品类关系：**直接读取既有 `bidb.brand_category_rel`**，不新建配置页面、不改动原菜单。
- 既有 `bidb.otb_header` 表结构保持不变；新模块另建 `OTB_business_fiscal_year`，两者互不读写。
- 状态流转：**草稿 → 确认 → 发布**；发布后只读。下游菜单只能引用上游「已确认/已发布」的数据。
- 目标编制数据流：**门店销售目标（目标制定 1）→ 国家销售目标（目标制定 3，可手工导入或由门店目标自动生成，手工导入覆盖自动生成值）→ 总销售目标（国家目标确认后按财年+国家生成）**。
- 品类分解（目标分解 3）对应终版 HTML 的 **③ 品类规划**，本期**新建独立页面**，不复用 `MmsOtbTarget.vue`，该旧页保持现状不动。

---

## 2. 系统接入点

采用工程现有技术栈：FastAPI + Vue 3 + Element Plus + Pinia + MySQL/OceanBase。

```
backend/app/routers/otb_planning.py             新增：10 个菜单的 API
backend/app/services/otb_planning/              新增：service / engine / schema
backend/sql/otb_planning_schema.sql             新增：业务表 DDL
deploy/sql/bidb_otb_planning_menu.sql           新增：10 条菜单与 ADMIN 授权
backend/app/main.py                             单行注册 router
frontend/src/api/otbPlanning.ts                 新增：前端 API
frontend/src/views/otb/planning/*.vue           新增：12 个页面组件 + shared.ts 公共工具
frontend/src/utils/views.ts                     12 行页面注册
```

- 数据库访问复用 `app.core.database.pool`（`MySQLPool`）。
- 认证复用 `app.core.auth.get_current_user`，操作人取 `usercode`。
- 导出沿用工程已有的 `openpyxl` 流式导出模式（`/api/otb/*` 既有写法）。
- 所有 API 统一 `/api/otb-planning/*` 前缀。

---

## 3. 数据模型

### 3.1 基础设定

**`OTB_shop`（门店镜像表）**

| 字段                                                                                      | 说明                         |
| --------------------------------------------------------------------------------------- | -------------------------- |
| `id`                                                                                    | 主键                         |
| `shopid`, `shopname`, `shoplname`                                                       | 门店编号、简称、全称                 |
| `brand`, `openingtime`, `shoplevel`, `shopclass`, `shoptype`, `shopstatus`, `closetime` | 品牌、开业时间、门店级别/分类/类型/状态、闭店时间 |
| `country`, `city`                                                                       | 国家、城市（源表 `fax as city`）    |
| `dbsplitcode`, `creator`, `createtime`, `modifier`, `modifytime`                        | 源表审计字段                     |
| `sync_time`                                                                             | 最近同步时间                     |

源 SQL：`select id,shopid,shopname,shoplname,brand,openingtime,shoplevel,shopclass,shoptype,shopstatus,closetime,country,fax as city,dbsplitcode,creator,createtime,modifier,modifytime from mdmbasedb.shop where dbsplitcode='1'`

**`OTB_currencyExchangeRate`（汇率镜像表）**

`id, srccurrency, tarcurrency, exrate, dbsplitcode, creator, createtime, modifier, modifytime, sync_time`

源 SQL：`select id,srccurrency,tarcurrency,exrate,dbsplitcode,creator,createtime,modifier,modifytime from mdmbasedb.currencyExchangeRate`

**`OTB_country_tax`（国家-税率配置）**

`id, country, currency, tax_rate, status, creator, createtime, modifier, modifytime`

初始化：UAE/AED 5%、Bahrain/BHD 10%、Oman/OMR 10%。

**`OTB_category_owner`（品类人员）**

`id, fiscal_year, bu_code, usercode, accountname, postcode, postname, categoryid, category_name, is_primary, status, creator, createtime, modifier, modifytime`

唯一键：`(fiscal_year, bu_code, usercode, categoryid)`。岗位为快照，人员保存时实时从 ucsdb 解析。

**`OTB_business_fiscal_year`（业务财年）**

`id, fiscal_year VARCHAR(20), bu_code VARCHAR(50), status, creator, createtime, modifier, modifytime`；唯一键 `(fiscal_year, bu_code)`。

> **命名冲突说明**：`bidb.otb_header` 是既有 OTB 主参数表（含期初库存、计划销售、OTB Cost 等字段），本次**不改名、不加字段、不使用、不修改**。新模块使用独立表 `OTB_business_fiscal_year`，仅承载「财年 + BU」的业务财年设定，与既有表结构完全隔离。

**`OTB_merchandise_plan`（商品企划）**

`id, fiscal_year, bu_code, category_id, category_name, category_name_en, group_name, group_name_en, subgroup_name, subgroup_name_en, subsub_name, subsub_name_en, band, avg_price, sku_qty, source(auto/manual), sort_no, status, audit字段`

| 字段                                   | 来源                                                                     |
| ------------------------------------ | ---------------------------------------------------------------------- |
| `category_id`                        | `bidb.brand_category_rel.categoryid` / `mdmbasedb.category.categoryid` |
| `category_name` / `category_name_en` | `mdmbasedb.category.note`（中文）/ `categoryname`（英文）                      |
| `group_name` / `group_name_en`       | 大类中文 / 英文（来自品类层级主数据，缺失时手工录入）                                           |
| `subgroup_name` / `subgroup_name_en` | 中类中文 / 英文                                                              |
| `subsub_name` / `subsub_name_en`     | 小类中文 / 英文                                                              |
| `band`, `avg_price`, `sku_qty`       | 价格带、均价、SKU 数量（自动生成或手工录入）                                               |

唯一键：`(fiscal_year, bu_code, category_id, group_name_en, subgroup_name_en, subsub_name_en, band)`。

> 英文名称字段与中文名称字段**同时建列并同时初始化**；自动生成时按 mdmbasedb 的 `categoryname`（英文）与 `note`（中文）成对带出，避免后续英文报表再反查源表。

### 3.2 目标编制

**`OTB_country_sales_target`（国家销售目标）**

`id, fiscal_year, country, brand(品牌编码 brandid), src_currency, exrate, tax_rate, m1..m12(未税原币), m1_aed..m12_aed, q1_aed..q4_aed, annual_aed, source(manual/auto), shop_target_snapshot_id, status, audit字段`；唯一键 `(fiscal_year, country, brand)`

`source=auto` 时由门店销售目标（目标制定 1）已确认的数据按 `(国家, 品牌)` 汇总生成（门店品牌取自 `OTB_shop.brand`）；`source=manual` 时为手工导入值，导入未带品牌时按该国家门店所属品牌回退。手工导入覆盖自动生成值并记录审计。

**`OTB_shop_sales_target`（店销售目标）**

`id, fiscal_year, shopid, country, src_currency, exrate, tax_rate, m1..m12(未税原币), m1_aed..m12_aed, annual_aed, status, confirm_user, confirm_time, audit字段`；唯一键 `(fiscal_year, shopid)`

**`OTB_total_sales_target`（总销售目标）**

`id, fiscal_year, country, m1..m12, q1..q4, annual, source_country_confirm_id, status, audit字段`

由**国家销售目标（目标制定 3）确认后**按 **财年+国家** 生成（同一国家多品牌时先按国家汇总各品牌 AED 金额再生成一行），作为下游销售分解的唯一输入；不再由门店目标直接生成。

### 3.3 分解产出

**`OTB_sales_split` / `OTB_sales_split_line`（销售分解 / Step 2）**

头表：`id, fiscal_year, bu_code, total_target_id, status, audit字段`；唯一键 `(fiscal_year, bu_code)`

行表：`id, split_id, category_id, category_name, category_name_en, q1_share..q4_share, annual_target, q1..q4, q1m1..q4m3, sort_no`；唯一键 `(split_id, category_id)`

其中 `q*_share` 黄底可编辑，每季 9 品类合计 100%；金额与月值为派生只读。

> **品类顺序与英文名**：销售分解、采购分解的品类行**按「品牌-品类关系」(`bidb.brand_category_rel`) 的 `sort_no` 排序一致展示**（读取时按当前关系动态重排，关系调整后无需重新生成即可生效）；品类名在中文界面显示中文名 `category_name`，切换到英文界面（`enUS`）显示英文名 `category_name_en`（采购明细表无该列，由关系表 `categoryname` 在读取时补全）。

**`OTB_purchase_split` / `OTB_purchase_split_line`（采购分解 / 表 A/B/C）**

行表以 `table_code`（`A`/`B`/`C`）区分三张表，唯一键 `(split_id, table_code, category_id)`。
行表字段：`id, split_id, table_code, category_id, category_name, ratio_q1..q4, annual_target, q1_total..q4_total, q1m1..q4m3, q1_diff..q4_diff, total_diff, sort_no`

- 表 A：`ratio_q*` 可编辑（各品类**自身**新品占比，取值 0–100%，跨品类**不**要求合计 100%）；`q*_total` **派生只读** `= 季度销售 × 新品比例 ÷ 售罄率 ÷ 折扣率`（售罄率/折扣率取「OTB参数维护」，默认 75%/95%）；`q1m1..q4m3` 月度值可编辑（默认按当月销售占当季销售比拆分，末月吸收尾差），月度汇总与差异派生。
- **新品比例初值来源（2026-12-11 起）**：「生成采购目标」时若未手工指定新品比例，按「品类」页维护的**新品默认比例**（`bidb.category_summary.new_ratio`，%/0–100，缺省 30）逐品类引用为表 A 的 `ratio_q*` 初值；该品类未维护或列未升级时回退 30%。生成后仍可在表 A 逐季手工调整（老品比例 = 100 − 新品比例）。
- 表 B：`ratio_q* = 100 − 表A对应比例`（派生只读）；`q*_total` **派生只读** `= 季度销售 × 老品比例`（= 季度销售 − 新品销售，**不除售罄率/折扣率**）；`q1m1..q4m3` 月度值可编辑（默认拆分同表 A），月度汇总与差异派生。
- 表 C：全部派生只读，`q*_total = 表A + 表B`，`m* = 表A同月 + 表B同月`。
- 主表 `OTB_purchase_split` 增加 `q1_status..q4_status`（`draft`/`confirmed`），用于采购分解**逐季确认**：某季确认后该季采购锁定不可编辑，且该季度才可「分配」进入品类分解；四季全确认后主表 `status` 自动置 `confirmed`。
- 差异：`Qn差异 = 当季采购总值（只读）− 当季月度汇总（JAN+FEB+MAR）`；`年度差异值 = 年度采购目标 − 全年 12 个月手工值汇总`。表 A/B 单季视图隐藏「年度采购目标」与「年度差异值」两列；选择「全年 Q1–Q4 一起显示」时**所有单元格只读**。

### 3.4 品类分解

复用终版 HTML 的数据结构：品类策略规则、119 行第2种模型（27 列）、表 C 带出、TTL 汇总、金额比例/月份系数/新品数量按季独立保存。落地为单表 `OTB_category_plan`（策略规则 + 第2种模型输入存 `doc_json` 快照，唯一键 `(fiscal_year, bu_code, category_id)`），不从旧页面读取运行时状态。

### 3.5 通用

`OTB_audit_log`：记录每张表的确认/发布/关键字段变更（sheet、cell_key、old、new、operator、time、result）。

---

## 4. 各菜单功能规格

### 基本设定 6 · OTB门店 `otb_shop`

- 查询：按门店编号/名称/品牌/国家/状态过滤，分页。
- 同步：从 `mdmbasedb.shop` 只读拉取到 `OTB_shop`（手动按钮 + 可选定时）。
- 新增/修改：只写 `OTB_shop`；`shopid` 唯一；必填 shopname、country。
- 导出：Excel `.xlsx`，字段与镜像表一致，导出当前过滤结果。
- 字典：`GET /shop/lookups` 复用 `master_data.shop.shop_lookups()`，与主数据「机构资料」同源；
  品牌/国家/城市/级别/分类/类型/状态在页面一律显示名称，弹窗用下拉选择。
- 导入：`GET /shop/import-template` 下载模板、`POST /shop/import` 按 `shopid` upsert，
  表头中英文均可；字典列允许填名称，落库前由 `normalize_shop_codes()` 转成编码。
- 左侧树按「显示名称」聚合而非原始编码：源表存在把名称写进编码字段的历史数据，
  按编码聚合会裂成两个同名国家节点。
- API：`GET /list`、`POST /sync`、`POST /`、`PUT /{id}`、`GET /export`、
  `GET /lookups`、`GET /import-template`、`POST /import`。

### 基本设定 7 · 币种转换 `otb_currencyExchangeRate`

- 查询/新增/修改/导出同 OTB门店。
- `srccurrency`、`tarcurrency` 必填；`exrate > 0`；目标币种固定 AED。
- 换算方向：原币金额 × `exrate` × (1 + 税率/100) = AED 含税金额。
- 同步按钮：**仅当明细为空时可用**，已有数据时按钮置灰（后端 `POST /sync` 同步拦截，返回 400）。
- API：`GET /list`、`POST /sync`、`POST /`、`PUT /{id}`、`GET /export`。

### 基本设定 8 · 国家税率 `otb_country_tax`

各国增值税率不同，税率在此按国家独立维护，销售目标换算 AED 含税金额时自动取用。

- 表 `bidb.OTB_country_tax`：`country`（国家编码）、`currency`（本位币）、`tax_rate`（税率 %）、`status`。
- **`country` 统一存国家编码**（`01` UAE / `02` KSA / `03` OMAN / `04` BAHRAIN），
  与 `OTB_shop`、销售目标同口径。录入时可填名称，服务端 `normalize_tax_country()` 自动转编码。
- 同一国家只允许一条，重复新增返回 400 提示「已维护，请直接修改」。
- 消费链路：`_fill_target_meta()` 按 `country` 查本表取 `tax_rate`，再算 `含税AED = 原币 × 汇率 × (1 + 税率/100) ÷ 10000`。
- 按钮：新增 / 导出；行操作 编辑 / 删除；可按国家、状态筛选。
- API：`GET /list`、`POST /`、`PUT /{id}`、`DELETE /{id}`、`GET /export`。

### 列表页通用规范（所有 OTB 编制列表页）

- **表格首列序号**：`type="index"`，固定 60px 居中。
- **分库标识 `dbsplitcode` 对用户不可见**：列表、详情抽屉、新增/编辑表单均不出现该字段。
- **新增记录统一归属主库分片 `dbsplitcode='1'`**：由 `store.insert_row()` 兜底，只有 `OTB_shop`、`OTB_currencyExchangeRate` 两张表有此列，其余表不写。
- **引入人员 / 引入时间**：`creator` / `createtime` 由后端 `insert_row()` 与各 create 接口写入，前端只读展示（列名统一为「引入人员」「引入时间」，时间格式 `YYYY-MM-DD HH:mm:ss`）。
  注：`OTB_shop`、`OTB_currencyExchangeRate` 两表的 `createtime` 无库级默认值，必须程序写入，否则显示为空。
- **最后修改人 / 修改时间**：`modifier` / `modifytime` 由 PUT 接口写入。

### 基本设定 1 · 业务财年 `otb_business_fiscal_year`

- 选择已有 BU（来自现有 BU 定义），录入 `fiscal_year`，生成 `OTB_business_fiscal_year`（不触碰既有 `bidb.otb_header`）。
- 唯一约束 `(fiscal_year, bu_code)`；已存在时提示重复。
- 状态：草稿 → 启用 → 关闭。
- API：`GET /bu-options`、`GET /list`、`POST /`、`PUT /{id}`。

### 基本设定 5 · 品类人员 `otb_category_owner`

- 人员列表：从 `ucsdb.account` 取 `usercode/accountname`，岗位按主岗位解析。
- 配置：选人员 → 带出岗位 → 勾选该 BU 下负责品类（来源 `bidb.brand_category_rel`）→ 保存快照。
- 同一人员可负责多个品类；同一品类可配置多人。
- 权限用途：采购分解 / 品类分解的「分配」按钮按当前人员负责品类控制。
- API：`GET /users`、`GET /positions`、`GET /list`、`POST /save`、`DELETE /{id}`。

### 基本设定 9 · 商品企划 `otb_merchandise_plan`

- 选定 OTB（财年+BU）后：
  1. **自动初始化**：读取 `bidb.brand_category_rel` 该 BU 已勾选品类，生成品类行；
  2. **自动生成**：展开「品类→大类→中类→小类」5 级，按均价生成默认价格带与默认 SKU 数；
  3. **手工录入**：所有字段可人工增改；自动生成**只补空值，不覆盖已录入值**。
- 字段：品类、大类、中类、小类、价格带、均价、SKU数量、来源（自动/手工）、排序。
- API：`GET /auto-preview`、`POST /auto-generate`、`GET /list`、`POST /`、`PUT /{id}`、`DELETE /{id}`。

### 基本设定 11 · OTB参数维护 `otb_param_setting`

**用途**：由财务按**财年**维护 OTB 全局参数——**售罄率（%）** 与 **折扣率（%）**，供各编制页只读引用。**已接入采购分解计算**：新品采购 = `季度销售 × 新品比例 ÷ 售罄率 ÷ 折扣率`（取此处按财年×BU 的生效值，BU 专属优先→财年全局→默认 75/95）。

- 粒度：一行 = 一个「财年 × BU」；`bu_code` 允许留空表示**全局**（该财年所有 BU 共用的默认值）。同一「财年+BU」唯一。
- 字段：业务财年（必填）、BU（可空=全局）、售罄率(%)（0–100，默认 75）、折扣率(%)（0–100，默认 95）、备注、状态（启用/停用）。
- 口径说明：售罄率与折扣率均以**百分比**存储（如 75.00 / 95.00）；参与计算时取值 = 百分比 ÷ 100（对应 `sell=0.75 / disc=0.95`，折算系数 = 售罄率% ÷ 100 × 折扣率% ÷ 100）。`_effective_purchase_param(fiscalYear, buCode)` 负责取生效值并在表/值缺失时回退默认 75/95。
- 表：`OTB_param_setting`，唯一键 `(fiscal_year, bu_code)`。
- API：`GET /param/list`、`GET /param/effective`（按财年+BU 取生效值，BU 专属优先于全局）、`GET /param/export`、`POST /param`、`PUT /param/{id}`、`DELETE /param/{id}`。

### 目标制定 3 · 销售目标制定 `otb_sales_target`

**口径：全部未税，不显示任何含税金额；金额保留 3 位小数（`precision=3` / `fmt3`，汇总与底部合计同精度）。**

- 选 OTB 财年；按 **国家 × 品牌** 展示 12 个月未税目标（原币），支持手工导入未税目标。
  国家列显示**国家名称 + 编码角标**（`/sales/step1` 补 `country_name`，来自 `shop_lookups()` 国家字典）；
  查询区「国家」为下拉（选项「名称（编码）」，可筛选、可清空，按编码精确过滤）；
  **「品牌」为下拉（按 `brand`/`brand_name` 聚合，可筛选清空）**，同时表格新增**品牌列**（显示 `brand_name`）。
- 列：序号 | 国家 | 品牌 | 币种 | JAN–DEC（未税原币）| 年度未税（原币）| 状态（含来源小字）。
  序号、国家、品牌同为 `fixed`；汇总行给出每月未税合计与年度未税合计；底部合计按**币种分组**求和。
- 导出只保留未税口径（`_untaxed_only()` 剔除 `*_aed` / `exrate` / `tax_rate`，补 `annual_untaxed` 与 `brand_name`），支持按品牌导出。
- API：`GET /sales/step1`、`POST /sales/import`、`POST /sales/confirm`、`POST /sales/generate-total`、`GET /sales/export`（`step1`/`export` 均支持 `brand` 参数）。

### 目标制定 1 · 门店销售目标 `otb_shop_target`

**口径：全部未税，不显示含税；导入与编辑均不做币种换算；金额保留 3 位小数（录入、年度、汇总行、底部合计一致）。**

- 选 OTB 财年；按门店导入 12 个月未税销售目标（Excel 模板）。
- **左侧国家 / 区域树**（参考机构资料 `MasterShop.vue`）：`国家 → 区域（城市，源表 fax）` 两级 `el-tree`，
  带节点数量、筛选框、「全部」节点与选中路径标签；点击节点筛选右侧表格，节点可展开/折叠。
  树面板本身可折叠：标题栏 `<` 收起，收起后左边缘 `>` 箭头点击弹出（`treeVisible`，`v-show` 不销毁树）。
  **树面板与右侧查询框同高**（布局为 `target-split` 左右分栏，右列 = 查询区 + 表格）。
  树数据由前端按当前财年目标行本地聚合，与右侧表格同一批数据，无需额外接口。
- 查询区：业务财年 | 门店编码（**精确**匹配 shopid）| 门店名称（**模糊**匹配 shopname/shoplname）|
  品牌（下拉，按 `brand`/`brand_name` 聚合）| 状态（未确认/已确认）| 查询 / 重置 / 刷新。
  重置保留财年、清空其余条件并取消左树选中；状态列文案统一为「未确认 / 已确认」。
- 列：序号 | 门店编号 | 门店名称 | 国家 | 区域 | 币种 | JAN–DEC（未税原币，**只读**）| 年度未税（原币）| 状态。
  序号与门店编号同为 `fixed`；汇总行给出每月未税合计与年度未税合计；底部合计按**币种分组**求和。
- **各月门店金额一律只读**（导入生成）：前端月度列由 `el-input-number` 改为只读 `span`；
  后端 `_set_cell` 对 `key=="shop_target"` 的 `m1..m12` 直接拒绝（`raise ValueError("门店销售目标由导入生成，各月门店金额不可修改；如需调整请重新导入")`）。
  如需调整请重新导入，逐月维护已下线。
- **只读带出展示字段**（`_shop_target_enrich()`，不写数据库）：历史导入数据大量缺国家/币种，
  现由 `OTB_shop` 镜像表补 `shopname` / `shoplname` / `country` / `city`，主数据字典 `shop_lookups()`
  补 `country_name`（01→UAE）与 `region_name`（CITY01→DUBAI），`OTB_country_tax.currency` 补 `src_currency`
  （UAE→AED、BAHRAIN→BHD、OMAN→OMR）。`/shop-target/list` 与 `/shop-target/export` 共用，导出也含这些列。
  单元格编辑后只回写金额字段，避免用原始行覆盖派生字段。
- **导入不换算**：`/shop-target/import` 只从门店档案带出 `country`，不做 `_fill_target_meta()`、
  不调 `_recalc_shop_target()`；导入文件自带 `src_currency` 则沿用，**否则按国家从 `OTB_country_tax.currency`
  带出写入**（UAE→AED / BAHRAIN→BHD / OMAN→OMR），保证导入后币种不为空。
  `/shop-target/list` 同样不做元数据填充；`/cell` 编辑也不再触发含税重算。
- **导入表头归一化**（`_canonical_header` / `_read_import_rows`，三处导入共用）：
  不区分大小写、忽略空格/下划线/连字符，`shopID` ≡ `shopid` ≡ `门店编号` ≡ `门店编码`；
  月份统一收敛成 `m1..m12`（认 `M1` / `JAN` / `1月` / `Month 1`）。
  按 `shopid` upsert，同一门店多行以最后一行为准。
- 导出只保留未税口径（同 `_untaxed_only()`）。
- **确认**：按门店提交确认；确认结果仅作为国家销售目标自动生成的来源，**不再直接生成总销售目标**。
- **生成国家销售目标口径**：`/sales/generate-from-shops` 走 `_fill_target_meta()` 从国家税率表带出本币/税率、
  `本币→AED` 带出汇率，避免把门店 BHD 原币金额当 AED 汇总（曾导致含税 AED 少算约 10 倍）。
- API：`GET /list`、`POST /import`、`POST /confirm`、`GET /export`。

### 销售目标查询 `otb_sales_target_query`（目标制定 4）

**侧边栏位置**：目标制定分组第 3 项；**口径**：按 **国家 × 品牌** 同时展示未税与含税，含税换算集中在这里实时计算。

- 数据来自 `OTB_country_sales_target`；`_sales_query_items()` 从 `OTB_country_tax` 取本币与税率、
  从 `OTB_currencyExchangeRate` 取 `本币→AED` 汇率，按 `含税 AED 万元 = 未税原币 × 汇率 × (1+税率%) ÷ 10000` 实时换算。
  录入页（门店销售目标、销售目标制定）一律只维护未税原币。
- 顶部独立「口径说明 + 换算参数」卡：图例、换算公式、按 **国家·品牌** 列出币种 / 汇率 / 税率；支持按业务财年、国家与**品牌**筛选。
- **两张独立卡片，各带合计（均含「品牌」列）**：
  - 卡片 1「未税销售目标（原币）」：国家 | 币种 | JAN–DEC | 年度合计；`show-summary` 汇总行给出每月与年度合计，
    卡片底部按币种给出年度未税合计（未税跨币种不可直接相加，汇总行注明仅作参考）。
  - 卡片 2「含税销售目标（AED 万元）」：同结构，`show-summary` 汇总行合计含税金额，
    卡片底部给出全部国家含税合计（AED 万元）。
  - 两卡片共用同一批筛选后的国家；青绿=未税、橙=含税（顶边色条、表头着色、汇总行着色）。
- 导出为「国家 × 口径」平表（12 个月 + 年度合计 + 汇率/税率参数），金额单元格 `0.000` 格式。
- API：`GET /sales-query/list`、`GET /sales-query/export`。

### 门店销售查询 `otb_shop_sales_query`（目标制定 2）

**页面风格与「门店销售目标」一致（左侧国家/区域树 + 右侧查询卡 + 表格），顶部两个页签按口径切换：未税（原币）/ 含税（AED 万元）。只读查询页，不录入、不修改数据。**

- 数据来自 `OTB_shop_sales_target`（门店销售目标），`_shop_sales_query_items()` 逐门店实时换算两种口径：
  - **未税（原币）**：直接取各月 `m1..m12` 原币未税额与 `annual_untaxed`。
  - **含税（AED 万元）**：`engine.aed_wan(未税, 汇率, 税率)` = `未税原币 × 汇率(本币→AED) × (1+税率%) ÷ 10000`，
    与「销售目标查询」同口径；汇率取 `OTB_currencyExchangeRate`（`tarcurrency='AED'`），税率取 `OTB_country_tax`。
  - 返回 `items`，每行附 `untaxed[]` / `taxed[]`（12 个月）、`annual_untaxed` / `annual_taxed`、`exrate`、`tax_rate` 及门店派生字段。
- 左树与筛选逻辑同门店销售目标：国家/区域树本地聚合并可折叠；门店编码精确、门店名称模糊、品牌下拉；重置保留财年。
- **两个页签各一张表**（序号 | 门店编号 | 门店名称 | 国家 | 区域 | 币种 | JAN–DEC | 年度合计），`show-summary` 汇总行给出每月与年度合计：
  - 未税页签：币种列显示门店原币；底部按币种分组给年度未税合计（跨币种不可直接相加）。
  - 含税页签：币种列固定 `AED`；底部给出全部门店含税合计（AED 万元）。
  - 青绿=未税、橙=含税（表头着色、金额着色、汇总行着色），与销售目标查询视觉一致。
- 导出为「门店 × 口径」平表（未税原币 / 含税 AED 万元各一行，12 个月 + 年度合计 + 汇率/税率），金额单元格 `0.000` 格式。
- API：`GET /shop-target/query/list`、`GET /shop-target/query/export`。

### 目标分解 1 · 销售分解 `otb_sales_target_split`

- 前置：总销售目标已确认；按 **BU+品类** 读取 `bidb.brand_category_rel` 生成行（截图中的 9 行品类）。
  |   |   |   |   |
  | - | - | - | - |
- 表结构（Step 2）：品类 | 品类销售占比(Q1,Q2,Q3,Q4) | 年度销售目标 | Q1/Q2/Q3/Q4(汇总值 + JAN/FEB/MAR)。
- **品牌查询**：页面顶部新增「品牌」下拉，按品类所属品牌（`brand_name`，取自品牌-品类关系，读取时由 `_apply_relationship_order` 补入行）过滤品类行；KPI 年度合计、Q1–Q4 销售总值、合计行与占比合计均按可见行重算。季度占比编辑与逐季确认仍按**整个 BU** 口径（不受品牌筛选影响）。
- 可编辑：**Q1–Q4 品类销售占比**，每季 9 品类合计必须 100%，否则标红。**编辑权限按视图控制**：仅当切换到单季视图（Q1 / Q2 / Q3 / Q4）且该季尚未确认时可改；「全年 · Q1–Q4 一起显示」视图一律只读（避免跨季误改）。
- 派生：
  - `Qn销售总值 = Qn品类销售占比 × 该季 9 品类合计`
  - `月值 = Qn销售总值 × 该月 Step1 含税目标 ÷ 该季三个月 Step1 含税目标之和`，末月配平
  - `年度销售目标 = Σ Q1–Q4`
- 状态：草稿 → 确认；确认后才能生成采购分解的初始化值。**确认方式：逐季确认**（Q1/Q2/Q3/Q4 各自「确认」按钮），不提供「一键确认四季」。
- **月值编辑权限**：仅 `source='manual'`（手工导入）且 `status!='confirmed'` 可改；
  `source='auto'`（由门店销售目标生成）或已确认后锁定，前端显示只读文本、状态列标注来源，
  后端 `/cell` 的 `_set_cell()` 同步拦截（返回 400 明确原因）。
- API：`GET /lines`、`POST /init`、`POST /share`、`POST /confirm`、`POST /confirm-quarter`、`POST /unconfirm-quarter`、`GET /export`。

### 目标分解 2 · 采购分解 `otb_purchase_target_split`

三块共用「全年 / Q1 / Q2 / Q3 / Q4」过滤条，切换时三块同步。

> **品牌查询**：页面顶部新增「品牌」下拉，按品类所属品牌（`brand_name`）过滤三表（A/B/C）品类行；KPI（①统一含税销售目标 ②新品采购 ③老品采购 ④总采购）与合计均按可见行重算。生成与确认仍按**整个 BU** 口径。

**① 新品采购规则（表 A）**

|   |   |   |   |   |
| - | - | - | - | - |

|   |   |   |   |   |
| - | - | - | - | - |

|   |   |   |   |   |
| - | - | - | - | - |

- 品类 | 新品比例(Q1–Q4) | 年度新品采购目标 | 年度差异值 | 每季(比例%, 采购总值, 汇总值, JAN, FEB, MAR, 差异值)
- 可编辑：新品比例（各品类自身新品占比，取值 0–100%，不要求跨品类合计 100%）、JAN/FEB/MAR 月度值。
- 采购总值（只读）：`Qn采购总值 = 当季品类销售总值 × 新品比例 ÷ 0.75 ÷ 0.95`（售罄率 0.75、折扣率 0.95）。
- 月度默认值：`JAN = (品类1月销售额 ÷ 当季销售总值) × Qn采购总值`，FEB/MAR 同理（即 `该月销售目标 ÷ 该季三个月销售目标合计 × Qn采购总值`，末月吸收尾差）；1/2/3 月默认值可手工修改。
- 派生：汇总值（只读）= JAN + FEB + MAR；`Qn差异值（只读）= Qn采购总值 − 汇总值`；年度新品采购目标 = ΣQn采购总值；`年度差异值（只读）= 年度采购目标 − 全年 12 个月手工值汇总`。
- **单季视图（Q1/Q2/Q3/Q4）隐藏「年度新品采购目标」与「年度差异值」两列**；**选择「全年 Q1–Q4 一起显示」时，所有单元格只读**。

**② 老品采购规划（表 B）**

|   |   |   |   |
| - | - | - | - |

|   |   |   |   |
| - | - | - | - |

|   |   |   |   |
| - | - | - | - |

- 品类 | 老品比例(Q1–Q4) | 年度老品采购目标 | 年度差异值 | 每季(比例%, 采购总值, 汇总值, JAN, FEB, MAR, 差异值)
- 老品比例 = `100% − 表A对应季新品比例`，派生只读。
- 采购总值（只读）：`Qn采购总值 = 当季品类销售总值 × 老品比例 ÷ 0.75 ÷ 0.95`。
- 可编辑：JAN/FEB/MAR 月度值（默认拆分公式同表 A，可手工修改）；汇总值与差异值派生规则同表 A。
- **单季视图隐藏「年度老品采购目标」与「年度差异值」；「全年」视图下所有单元格只读。**

**③ 采购汇总规划（表 C）**

- 全部派生只读：`年度总采购目标 = 表A年度 + 表B年度`；`Qn总值 = 表A + 表B`；`月值 = 表A同月 + 表B同月`。
- **「确认后」目标（2026-12-11 起）**：顶部 KPI 卡 ②新品/③老品/④总采购各在现有值下方增加「确认后」值；表 A/B/C 全年视图在「年度目标」列右侧各增加一列「确认年度新品采购目标 / 确认年度老品采购目标 / 确认年度总采购目标」。口径统一为 **「四季全确认才显示」**：仅当对应分项四季（新品看 `q1_new_status..q4_new_status`、老品看 `q1_old_status..q4_old_status`、总采购看新品且老品四季均确认）**全部 `confirmed`** 时，才显示整年合计；未全确认时 KPI/K 列显示「—」（合计行同步显示「—」）。确认机制未启用（新老品分开确认/整季确认均关闭）时一律显示「—」。前端实现：`allPartConfirmed(part)` + `newAnnualConfirmed/oldAnnualConfirmed/totalAnnualConfirmed/confirmAnnualShown` computed；新列 `column-key="annual-confirmed"`，`summaryMethod` 补合计。
- 季度视图显示「分配」按钮：全年隐藏；仅当前人员负责该品类可点；点击进入品类分解，带出品类与当前季度（Q2 → APR/MAY/JUN）。
- 状态：采购分解**按季确认**（4 个季度、4 个「确认」按钮，参照销售分解逐季确认；不提供单一「一键确认」）。确认某季后：该季采购比例/月度锁定不可改（需先「取消确认」）；该季才可「分配」进入品类分解。四季全部确认后主表状态自动置「已确认」。确认前置校验：对应季度**销售分解须已确认**、该季各品类新品比例均在 0–100%。
- API：`GET /table-a`、`GET /table-b`、`GET /table-c`、`POST /cell`、`POST /confirm-quarter`、`POST /unconfirm-quarter`、`POST /allocate`、`GET /export`。

### 目标分解 3 · 品类分解 `otb_category_plan`

- 新建独立页面，对应终版 HTML ③：品类策略规则（按小类设定 Strategy）+ 第2种模型。
- **品牌查询**：页面顶部新增「品牌」下拉，按品类所属品牌（`brand_name`，来自品牌-品类关系）过滤「品类」下拉选项；切换品牌自动选中该品牌下首个品类。数据仍按单个品类维度维护。
- 数据：119 行（TTL 总计 1 / TTL 小类 32 / 价格点明细 86），27 个中文字段 + 4 个英文分类（默认隐藏）。
- 关键口径（与终版原型一致）：
  - 采买金额 = 表 C 带出金额 × 小类 Strategy × 该行 OTB Mix%
  - TTL 小类 = 明细汇总；TTL 总计 = 32 个小类汇总（可能 ≠ 表 C 总采买值，无归一化）
  - TTL 小类 OTB Mix、新品数量、Full Plan SKU 均为**只读汇总**，随明细实时刷新
  - 金额比例、月份分配系数、新品数量仅明细可编辑，按季独立保存
  - 四枚胶囊：表 C 带出 / TTL 汇总 / 已分配 / 剩余分配，AED 与万元切换
- 进入权限：采购**目标**分解确认后，且当前人员负责该品类。
- API：`GET /state`、`POST /cell`、`POST /carry`、`POST /kpi-unit`、`GET /export`。

---

## 5. 通用公式与口径汇总

| 场景       | 公式                                  |
| -------- | ----------------------------------- |
| 含税 AED   | 原币 × 汇率 × (1 + 税率/100) ÷ 10000      |
| 季度拆月     | 月值 = 季值 × 该月销售目标 ÷ 该季三个月销售目标之和，末月配平 |
| 品类销售占比   | 每季 9 品类合计 100%；季销售总值 = 占比 × 该季合计    |
| 新品比例     | 各品类自身新品占比（0–100%，跨品类不求和到 100%）；老品比例 = 100% − 新品比例   |
| 新品采购     | 季度新品采购总值 = 季度销售 × 该品类新品比例 ÷ 售罄率(0.75) ÷ 折扣率(0.95)；月度值默认按当月销售占比拆分（末月配平），可手工修改 |
| 老品采购     | 季度老品采购总值 = 季度销售 × 老品比例 ÷ 售罄率(0.75) ÷ 折扣率(0.95) |
| 差异值      | Qn差异值 = Qn采购总值 − 当季月度汇总(JAN+FEB+MAR)；年度差异值 = 年度采购目标 − 全年 12 个月手工值汇总 |
| 总采购      | 表 A + 表 B，全部派生只读                      |
| 商品企划自动生成 | 只补空值，不覆盖手工录入                        |

---

## 6. 状态与权限

| 菜单       | 状态          | 确认人      | 下游依赖                |
| -------- | ----------- | -------- | ------------------- |
| 目标制定 3 销售目标制定 | 草稿→确认→生成总目标 | 商品总监     | 确认后生成总销售目标，供销售分解引用 |
| 目标制定 1 门店销售目标 | 草稿→确认       | 区域/品类负责人 | 销售目标制定自动生成国家目标的来源    |
| 目标分解 1 销售分解 | 草稿→确认       | 商品总监     | 采购分解初始化            |
| 目标分解 2 采购分解 | 草稿→确认       | 商品总监     | 品类分解分配权限          |
| 目标分解 3 品类分解  | 草稿→确认→发布    | 品类负责人    | 发布后只读               |

- 发布后所有数值只读；如需修改须新开版本。
- 「分配」按钮权限：当前人员 `usercode` 在 `OTB_category_owner` 中拥有该品类，或是管理员。

---

## 7. API 总览

统一前缀 `/api/otb-planning`，全部需登录。下表为需求期总览，**实现以 §11.2 清单为准**（业务财年前缀落地为 `/fiscal`）。

| 模块   | 主要端点                                                                                                                                            |         |                                                                                                      |
| ---- | ----------------------------------------------------------------------------------------------------------------------------------------------- | ------- | ---------------------------------------------------------------------------------------------------- |
| 门店   | `GET /shop/list`、`POST /shop/sync`、`POST /shop`、`PUT /shop/{id}`、`GET /shop/export`                                                             |         |                                                                                                      |
| 汇率   | `GET /currency/list`、`POST /currency/sync`、`POST /currency`、`PUT /currency/{id}`、`GET /currency/export`                                         |         |                                                                                                      |
| 税率   | `GET /tax/list`、`POST /tax`、`PUT /tax/{id}`                                                                                                     |         |                                                                                                      |
| 人员   | `GET /owner/users`、`GET /owner/positions`、`GET /owner/list`、`POST /owner/save`                                                                  |         |                                                                                                      |
| OTB  | `GET /fiscal/bu-options`、`GET /fiscal/list`、`POST /fiscal`、`PUT /fiscal/{id}`                                                                   |         |                                                                                                      |
| 商品企划 | `GET /plan/auto-preview`、`POST /plan/auto-generate`、`GET /plan/list`、`POST /plan`、`PUT /plan/{id}`                                              |         |                                                                                                      |
| 销售目标 | `GET /sales/step1`、`POST /sales/generate-from-shops`、`POST /sales/import`、`POST /sales/cell`、`POST /sales/confirm`、`POST /sales/generate-total` |         |                                                                                                      |
| 门店目标 | `GET /shop-target/list`、`POST /shop-target/import`、`POST /shop-target/confirm`                                                                  |         |                                                                                                      |
| 销售分解 | `GET /sales-split/lines`、`POST /sales-split/share`、`POST /sales-split/confirm`                                                                  |         |                                                                                                      |
| 采购分解 | \`GET /purchase-split/table-a                                                                                                                   | table-b | table-c`、`POST /purchase-split/cell`、`POST /purchase-split/confirm`、`POST /purchase-split/allocate\` |
| 品类分解 | `GET /category-plan/state`、`POST /category-plan/cell`、`POST /category-plan/carry`                                                               |         |                                                                                                      |
| 通用   | `GET /audit`、`POST /publish`、`GET /export`                                                                                                      |         |                                                                                                      |

---

## 8. 数据库脚本与菜单

执行顺序：

1. `backend/sql/otb_planning_schema.sql`：建上述业务表与审计表。
2. `deploy/sql/bidb_otb_planning_menu.sql`：幂等插入 12 条新菜单到 `bidb.ops_menu`，分三组 —— `otb-basic-group`（基本设定，1）、`otb-target-group`（目标制定，2）、`otb-split-group`（目标分解，3），三组置于侧边栏最前（既有分组从 10 开始，互不冲突）；同脚本还会把原「OTB设定」（`bu-group`）的 4 个菜单并入基本设定（BU定义排 2、BU-品牌关系排 3、品牌-品类关系排 4、月度销售曲线排 10，`bu-group` 随之清空消失），合计 16 项；已存在的老数据由 `UPDATE ... JOIN` 迁移分组、重排并同步中英文名称；授权 `ADMIN`。
3. 初始化数据：国家税率（UAE 5% / BH 10% / OM 10%）；门店与汇率镜像表从源表首次同步。

菜单 `path` 必须与 `frontend/src/utils/views.ts` 的 `VIEW_MAP` key 完全一致。

---

## 9. 验收清单

| #  | 验收项     | 判据                                             |
| -- | ------- | ---------------------------------------------- |
| 1  | 门店/汇率镜像 | 只维护 `OTB_` 表，源表零写入；同步、增改查、导出可用                 |
| 2  | 人员岗位    | 岗位取主岗位 `postname` 快照，人员来自 `ucsdb.account`      |
| 3  | 业务财年    | 财年+BU 唯一，状态可流转；菜单位于品类人员之前                      |
| 4  | 商品企划    | 按既有品类关系初始化；自动展开 5 级与价格带；只补空值                   |
| 5  | 销售目标    | 可由门店目标自动生成或手工导入（手工覆盖自动）；含税 AED 换算集中在查询页；确认后生成总销售目标 |
| 6  | 门店目标    | 门店×12月导入；确认结果供销售目标制定自动生成国家目标，不直接生成总销售目标         |
| 7  | 销售分解    | 按 BU+品类生成 9 行；占比每季合计 100%；月值权重拆分正确             |
| 8  | 采购分解    | 表 A/B/C 三块齐全；比例联动；月度默认公式正确且可改写；表 C 全只读         |
| 9  | 分配入口    | 季度显示、全年隐藏；越权人员不可点；带出品类和月份                      |
| 10 | 品类分解    | 对应终版③；119 行/27 列；TTL 汇总只读；公式一致                 |
| 11 | 状态权限    | 草稿→确认→发布；发布后只读；下游仅引用已确认数据                      |
| 12 | 零影响     | 既有 OTB router/service 与 XB 表未被修改               |

---

## 10. 交付文件清单

| 类型 | 文件                                                                                                                                            |
| -- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| 文档 | 本文档                                                                                                                                           |
| 后端 | `backend/app/routers/otb_planning.py`、`backend/app/services/otb_planning/*`、`backend/sql/otb_planning_schema.sql`、`backend/app/main.py`（单行注册） |
| 前端 | `frontend/src/api/otbPlanning.ts`、`frontend/src/views/otb/planning/*.vue`（12 个页面 + `shared.ts` 公共工具）、`frontend/src/utils/views.ts`（12 行注册）                       |
| 部署 | `deploy/sql/bidb_otb_planning_menu.sql`                                                                                                       |
| 测试 | `backend/tests/test_otb_planning_engine.py`                                                                                                   |

---

## 11. 实现附录（已落地）

### 11.1 部署顺序

```text
1) 建表 + 税率初始化：mysql < backend/sql/otb_planning_schema.sql
2) 季度确认列升级（若已建表）：mysql < backend/sql/otb_planning_quarter_confirm.sql
3) 菜单与角色授权：  mysql < deploy/sql/bidb_otb_planning_menu.sql
4) 后端启动（main.py 已注册 otb_planning.router）
5) 前端构建：npm run build
```

脚本均为幂等：建表用 `CREATE TABLE IF NOT EXISTS`，季度确认列用 `information_schema` 判存后再 `ALTER`，菜单与税率用 `WHERE NOT EXISTS` 去重，可重复执行。

### 11.2 接口清单（前缀 `/api/otb-planning`，共 69 个）

| 菜单 | 接口 |
| --- | --- |
| 基本设定 6 OTB门店 | `GET /shop/list`、`POST /shop/sync`、`POST /shop`、`PUT /shop/{id}`、`DELETE /shop/{id}`、`GET /shop/export`、`GET /shop/lookups`、`GET /shop/import-template`、`POST /shop/import` |
| 基本设定 7 币种转换 | `GET /currency/list`、`POST /currency/sync`、`POST /currency`、`PUT /currency/{id}`、`DELETE /currency/{id}`、`GET /currency/export` |
| 基本设定 8 国家税率 | `GET /tax/list`、`POST /tax`、`PUT /tax/{id}`、`DELETE /tax/{id}`、`GET /tax/export` |
| 目标制定 4 销售目标查询 | `GET /sales-query/list`、`GET /sales-query/export` |
| 基本设定 1 业务财年 | `GET /fiscal/bu-options`、`GET /fiscal/list`、`POST /fiscal`、`PUT /fiscal/{id}` |
| 基本设定 5 品类人员 | `GET /owner/users`、`GET /owner/positions`、`GET /owner/list`、`POST /owner/save` |
| 基本设定 9 商品企划 | `GET /plan/auto-preview`、`POST /plan/auto-generate`、`GET /plan/list`、`POST /plan`、`PUT /plan/{id}`、`DELETE /plan/{id}` |
| 目标制定 3 销售目标制定 | `GET /sales/step1`、`POST /sales/generate-from-shops`、`POST /sales/import`、`POST /sales/confirm`、`POST /sales/generate-total`、`GET /sales/export` |
| 目标制定 1 门店销售目标 | `GET /shop-target/list`、`POST /shop-target/import`、`POST /shop-target/confirm`、`GET /shop-target/export` |
| 目标制定 2 门店销售查询 | `GET /shop-target/query/list`、`GET /shop-target/query/export` |
| 目标分解 1 销售分解 | `GET /sales-split/lines`、`POST /sales-split/init`、`POST /sales-split/confirm`、`POST /sales-split/confirm-quarter`、`POST /sales-split/unconfirm-quarter`、`GET /sales-split/export` |
| 目标分解 2 采购分解 | `GET /purchase-split/table-a|b|c`、`POST /purchase-split/init`、`POST /purchase-split/confirm`、`POST /purchase-split/allocate`、`GET /purchase-split/export` |
| 目标分解 3 品类分解 | `GET /category-plan/state`、`POST /category-plan/init`、`POST /category-plan/cell`、`POST /category-plan/carry`、`GET /category-plan/export` |
| 通用 | `POST /cell`（按 `field` 前缀路由到模块）、`GET /audit`、`POST /publish` |

单元格编辑统一走 `POST /cell`，`field` 形如 `country.m3`、`shopTarget.m7`、`sales.q1_share`、`purchase.q1_total`、`purchase.ratio_q1`；后端按模块白名单校验字段后重算派生值。

### 11.3 关键实现口径

- 换算：`含税AED(万元) = 原币 × 汇率 × (1 + 税率/100) ÷ 10000`，目标金额统一四舍五入到 **3 位小数**（`engine.r3` / `aed_wan`）。
- **金额精度**：门店销售目标、销售目标制定（国家目标）、总销售目标与销售目标查询的未税/含税金额，
  录入、显示、汇总、导出一律 3 位小数；三张目标表金额列为 `DECIMAL(18,3)`，
  前端 `AMOUNT_DIGITS=3` / `fmt3()` / `el-input-number :precision=3`，后端 `/cell`、导入、生成均用 `engine.r3()` 归一，
  三个目标导出接口传 `_export_xlsx(..., "0.000")`。分解/品类规划等既有页面仍沿用原 1 位显示。
- 拆月：`月值 = 季值 × 该月权重 ÷ 该季权重合计`，末月吸收尾差，保证三个月之和严格等于季值。
- 销售分解：季度金额 = 该季各国总销售目标合计 × 品类占比；占比每季合计须为 100%，确认时校验。
- **按季确认（2026-12-10 起）**：销售分解 `OTB_sales_split` 增加 `q1_status`–`q4_status`（默认 `draft`）。每一季独立的「确认」按钮校验该季占比合计 = 100% 后置该季为 `confirmed`；已确认季度占比锁定不可再改，需先「取消确认」。季度确认后，采购分解**对应季度**才可编辑/分配；未确认季度采购列的编辑与「分配」一律拒绝（`_require_sales_quarter_confirmed`）。前端**不再提供「一键确认四季」**，仅保留逐季确认。
- 采购分解生成（`/purchase-split/init`）不再要求销售分解整年 `confirmed`，仅要求销售分解已生成（存在主表）；落地的编辑/分配由**逐季门禁**控制。
- **采购分解逐季确认（2026-12-11 起）**：`OTB_purchase_split` 增加 `q1_status`–`q4_status`（默认 `draft`）。`POST /purchase-split/confirm-quarter` 校验「销售分解该季已确认 + 该季新品比例 0–100%」后置该季 `confirmed`，四季全确认时同步主表 `status=confirmed`；`POST /purchase-split/unconfirm-quarter` 置回 `draft` 并把整年状态回退草稿。**确认某季后该季采购比例/月度锁定不可编辑**（`_require_purchase_quarter_editable`，需先取消确认），且该季才可「分配」进入品类分解（`purchase_allocate` 增加采购季度确认校验）。列未升级（`_purchase_qstatus_ready` 为假）时该功能优雅降级为旧「整年确认」口径。
- **采购分解新老品分开确认（2026-12-11 起）**：`OTB_purchase_split` 再增 8 列 `q1_new_status`–`q4_new_status`（新品/表 A）+ `q1_old_status`–`q4_old_status`（老品/表 B）（默认 `draft`）。`POST /purchase-split/confirm-part-quarter`（`extra.part=new|old`）分别确认该季新品/老品；`POST /purchase-split/unconfirm-part-quarter` 取消对应分项。**同一季度「新品」与「老品」均确认后，聚合该季 `q{q}_status=confirmed`**（`_sync_purchase_quarter_aggregate`），四季全确认时主表 `status=confirmed`；此时该季方可在表 C「分配」进入品类规划（`purchase_allocate` 双分项门禁）。单元格锁定按分项：表 A 以 `q{q}_new_status`、表 B 以 `q{q}_old_status` 锁定（`_require_purchase_quarter_editable(table_code)`）。列未升级（`_purchase_part_ready` 为假）时回退到整季确认口径。前端 `pq-bar` 每季拆「新品·Qn」「老品·Qn」两行各带确认/取消按钮。
- 采购分解（2026-12-11 口径调整）：**新品**季度采购总值**派生只读** = `季度销售 × 新品比例 ÷ 售罄率 ÷ 折扣率`（售罄率/折扣率取「OTB参数维护」按财年×BU 的有效值，缺省 75%/95%；`engine.purchase_value(sales, ratio, st%, dc%)`）；**老品**季度采购总值**派生只读** = `季度销售 × 老品比例`（= 季度销售 − 新品销售，**不除售罄率/折扣率**；`engine.old_purchase_value`）。JAN/FEB/MAR 月度值按「当月销售占当季销售比 × 当季采购总值」默认拆分、**可手工修改且编辑时保留**；「汇总值」= JAN+FEB+MAR；「差异值」= 采购总值 − 汇总值；表 C = 表 A + 表 B（全只读）。**表 C 每季度亦展示「差值」列 = 表C季度采购总值 − 表C月度汇总（= 表A差值 + 表B差值），由 `_sync_table_c`/`init_purchase_split_lines` 同步计算 `q{n}_diff` 与 `total_diff`**。选择「全年」视图时所有单元格只读；单季视图隐藏年度目标与年度差异值列。采购总值可编辑已从 `_set_cell` 白名单移除，仅 `ratio_q*` 与 `q{q}m{j}` 可写。
- 品类分解：`采买金额 = 带出总采买值 × Strategy × OTB Mix%`；TTL 小类与 TTL 行 Mix%/金额/新品数/SKU 数为价格带汇总，不可编辑。
- 数据流：门店销售目标（确认）→ 国家销售目标（自动汇总或手工导入覆盖）→ 总销售目标（确认后生成）。
- 权限：`POST /purchase-split/allocate` 校验 `OTB_category_owner`，非授权品类返回 403。

### 11.4 前端页面

| 菜单 | 组件 |
| --- | --- |
| OTB门店 | `views/otb/planning/OtbShop.vue` |
| 币种转换 | `views/otb/planning/OtbCurrencyExchangeRate.vue` |
| 国家税率 | `views/otb/planning/OtbCountryTax.vue` |
| 业务财年 | `views/otb/planning/OtbBusinessFiscalYear.vue` |
| 品类人员 | `views/otb/planning/OtbCategoryOwner.vue` |
| 商品企划 | `views/otb/planning/OtbMerchandisePlan.vue` |
| 销售目标制定 | `views/otb/planning/OtbSalesTarget.vue` |
| 销售目标查询 | `views/otb/planning/OtbSalesTargetQuery.vue` |
| 门店销售目标 | `views/otb/planning/OtbShopTarget.vue` |
| 门店销售查询 | `views/otb/planning/OtbShopSalesQuery.vue` |
| 销售分解 | `views/otb/planning/OtbSalesTargetSplit.vue` |
| 采购分解 | `views/otb/planning/OtbPurchaseTargetSplit.vue` |
| 品类分解 | `views/otb/planning/OtbCategoryPlan.vue` |

公共工具 `views/otb/planning/shared.ts`：`AMOUNT_DIGITS=3`、`fmt3()`（3 位小数格式化）等，供目标类页面共用。

页面内跳转：`Home.vue` 新增对 `appStore.activePath` 的监听，采购分解的「分配」按钮调用分配接口后 `appStore.setActivePath('/otb/otb_category_plan')` 即切到品类分解。

### 11.5 验证结果

| 项 | 结果 |
| --- | --- |
| 后端编译 `py_compile` | 通过（router / engine / store / main） |
| 路由静态检查 | 69 个接口，方法与路径无冲突 |
| 引擎单测 | 11/11 通过 |
| 菜单路径与 `VIEW_MAP` | 10/10 完全一致 |
| `vue-tsc --noEmit` | 0 错误 |
| `npm run build` | 成功（2426 modules，`index-DvzkbMdQ.js` / `index-Dp4R1lC0.css`，已同步 `backend/static`，`sha256` 一致） |

### 11.6 缺陷修复记录

**2026-12-10 · 销售分解/采购分解「生成」报错（500）**

- 现象：点「销售分解 → 生成分解」报错；`OTB_sales_split` 主表已生成 1 条草稿，但 `OTB_sales_split_line` 明细 0 行。
- 根因：`store.insert_row()` 原对所有表**无条件**注入 `createtime` 列。但明细表 `OTB_sales_split_line`、`OTB_purchase_split_line` **没有 `createtime` 列**，`INSERT` 触发 `1054 Unknown column 'createtime' in 'field list'`；主表 `OTB_sales_split` 有该列，故主表插入成功、明细全部失败。
- 影响：销售分解、采购分解的「生成」均无法落库（明细为空）。
- 修复：`insert_row()` 仅在 `SPLIT_TABLES`（`OTB_shop`、`OTB_currencyExchangeRate`，此两表 `createtime` 无库级默认值，须程序写「引入时间」）注入 `createtime`；其余表依赖列默认值 `DEFAULT CURRENT_TIMESTAMP`，不再注入。
- 涉及文件：`backend/app/services/otb_planning/store.py`；**无 SQL 变更，无需执行数据库脚本**。

**2026-12-10 · 销售分解「品类」中文名称空白**

- 现象：销售分解表格「品类编码」有值（如 101），但「品类」中文名列为空。
- 根因：`engine.init_sales_split_lines()` 取中文名用 `cat.get("note")`，而 `store.brand_categories()` 返回字段名为 `category_note`（英文名仍由 `categoryname` 正常带出），键名不一致导致中文名为空。
- 修复：取值改为 `cat.get("note") or cat.get("category_note") or cat.get("category_name")`。
- 涉及文件：`backend/app/services/otb_planning/engine.py`；**无 SQL 变更**。需重新点「生成分解」回填明细的品类名。
- 补充说明 Q1–Q4 销售占比（2026-12-10 调整）：初始化时各品类**均分**——以均等权重经 `engine.normalize_shares()` 归一化到每季合计 100%（如 MMS 10 个品类各 10%），四季度初始值相同；仅为**可编辑的默认占位值**，不代表真实业务占比，需人工按实际调整。

**2026-12-10 · 销售分解页面按原型 Step 2 样式重构**

- 按终版 HTML「Step 2 · 品类销售占比」还原布局：季度切换条（全年 / Q1–Q4 单季）、两行分组表头（品类｜品类销售占比 Q1–Q4｜年度销售目标｜每季〔汇总值 + JAN/FEB/MAR〕）、合计行；配色沿用原型（深蓝表头 `#2c5a8c`、黄底可编辑 `#fff6b0`、灰底派生 `#f1f4f8`、合计行 `#eaf2fb`）。
- 仅调整前端展示与布局，**不改后端计算口径**；占比仍为唯一录入项，编辑走 `POST /cell`（`sales.q*_share`）。单季切换只改显示范围，不改数据。
- 文件：`frontend/src/views/otb/planning/OtbSalesTargetSplit.vue`；`vue-tsc --noEmit` 0 错误、`vite build` 通过（2418 模块）；产物已同步 `backend/static`（`index-BTr7v8Ik.js` / `index-D6podNNf.css`）。

**2026-12-10 · 修改品类季度占比报错 `(1054, "Unknown column 'modifier' in 'field list'")`**

- 现象：销售分解页编辑任一品类「季度占比」时，后端 500，报 `1054 Unknown column 'modifier'`。
- 根因：`_set_cell()` 统一把 `{field: value, "modifier": operator}` 写入所有表，但明细表 `OTB_sales_split_line`、`OTB_purchase_split_line` **没有 `modifier` 列**（与 createtime 同类问题）。
- 修复：仅当 `key not in ("sales_split_line", "purchase_split_line")` 时才附带写入 `modifier`；明细表只写业务字段。
- 涉及文件：`backend/app/routers/otb_planning.py`；**无 SQL 变更**。

**2026-12-10 · 销售分解顶部 KPI 胶囊卡 + 每季度确认按钮（联动采购分解）**

- 顶部新增 KPI 胶囊条（对齐原型 `.otbkpi` / `.kpi.chip` 样式）：一枚「年度销售目标合计」主胶囊 + Q1–Q4 各季「总值」胶囊（值为该季各品类销售总值之和，来自销售分解派生）。每枚季度胶囊内嵌确认状态与「确认 / 取消确认」按钮，点即发起 `POST /sales-split/confirm-quarter` / `unconfirm-quarter`。
- 数据表：`OTB_sales_split` 新增 `q1_status`、`q2_status`、`q3_status`、`q4_status`（`VARCHAR(16) DEFAULT 'draft'`），脚本 `backend/sql/otb_planning_quarter_confirm.sql`（**需用户执行**）。
- 新增接口：`POST /sales-split/confirm-quarter`（`extra.q`；校验该季占比合计 100% → 置 `confirmed`）、`POST /sales-split/unconfirm-quarter`（置回 `draft`）。`GET /sales-split/lines` 与采购三表接口返回值新增 `qStatus`。`sales_split_init` 重置四季为 `draft`。
- 门禁：`_set_cell` 对已 `confirmed` 季度的 `sales.q{n}_share` 拒绝修改（提示先取消确认）；采购分解行 `sales.q` 对应季度未确认时禁止编辑（`_require_sales_quarter_confirmed`），`POST /purchase-split/allocate` 同样校验该季已确认。`purchase_split_init` 门槛由「整年 confirmed」放宽为「已生成销售分解」。
- 涉及文件：`backend/app/routers/otb_planning.py`、`frontend/src/api/otbPlanning.ts`、`frontend/src/views/otb/planning/OtbSalesTargetSplit.vue`、`frontend/src/views/otb/planning/OtbPurchaseTargetSplit.vue`。

**2026-12-10 · 采购分解页面按设计稿（原型 Step 3–5）样式重构**

- 按终版 HTML「Step 3–5 新品→老品→总采购」还原：顶部 KPI 胶囊条（① 统一含税销售目标 / ② 新品采购目标 / ③ 老品采购目标 / ④ 总采购目标，主胶囊深蓝）、Step 说明条、季度切换条（全年 / Q1–Q4 单季）、表A/B/C 页签及各自说明条 + 标签（`t-new` / `t-ok`）、两行分组表头（季度分组：比例% / 采购总值 / JAN-FEB-MAR / 差异值）、合计行、图例；配色沿用原型（分组头 `#173f6b`、叶子头 `#2c5a8c`、黄底可编辑 `#fff6b0`、灰底派生 `#f1f4f8`、合计行 `#eaf2fb`、负值 `#a32d2d`）。
- 计算与门禁不变：仅前端布局/样式重构；占比编辑走 `POST /cell`（`purchase.ratio_q*`），仍受「按季确认」门禁（未确认季度输入禁用、「分配」禁用）。
- 文件：`frontend/src/views/otb/planning/OtbPurchaseTargetSplit.vue`；`vue-tsc --noEmit` 0 错误、`vite build` 通过；产物 `index-BXBFROl5.js` / `index-C0c2WpjP.css` 已同步 `backend/static`。

**2026-12-10 · 采购分解页视觉收敛（「图片有点乱」修复）**

- 现象：宽屏下顶部 KPI 面板为整幅浅蓝底（`#eaf2fb`）铺满，但 4 枚胶囊用 `flex-wrap` 挤在最左 ~500px，换行成两排、右侧留下大片空白蓝区；同时「生成采购目标 / 确认」用的是 Element Plus 默认蓝 `#409eff` / 绿 `#67c23a`，与原型深蓝 `#12345a` / 青 `#0f6e56` 体系混排，整体观感杂乱。
- 修复（仅前端样式，不改计算与门禁）：
  1. **KPI 条改为四列等宽网格**（对齐原型 `.kpis{grid-template-columns:repeat(4,1fr)}`）：主胶囊「① 统一含税销售目标」为深蓝底白字，②③④ 为白底卡，标签上、数值下，四枚等分铺满面板，消除换行与右侧空白；窄屏（`≤1080px`）自动降为两列。
  2. **统一按钮/标签配色到原型体系**：`el-button--primary` → 深蓝 `#12345a`、`el-button--success` → 青 `#0f6e56`、`el-tag` success/warning/info 统一为青/琥珀/灰蓝低饱和底，去掉 EP 默认 `#409eff` 蓝与 `#67c23a` 绿。
  3. **精简纵向层级**：将「季度确认状态条」并入工具栏右侧区域、压缩 Step 说明条与页签说明条行高与内边距，减少顶部堆叠高度。
  4. **工具栏紧凑化**：按钮组左对齐、状态标签右对齐，避免与 KPI 面板产生视觉错位。
- 文件：`frontend/src/views/otb/planning/OtbPurchaseTargetSplit.vue`（`<style scoped>` 与模板结构，仅样式与布局层）；`vue-tsc --noEmit` 0 错误、`vite build` 通过（2418 模块）；产物 `index-BWuT8CMa.js` / `index-D_5rPeq4.css` 已同步 `backend/static`（`sha256` 一致）。

**2026-12-10 · OTB 菜单支持中 / 英 / 阿三语切换 + 阿语 RTL（第一阶段：菜单导航）**

- 需求：OTB 所有菜单需支持简体中文 / English / العربية 切换；阿语切换时采用完整 RTL 镜像。决策：分阶段实施，**本阶段先做「菜单导航文字」的三语切换 + 导航外壳 RTL 镜像**，页面正文逐页迁移留待后续阶段。
- 现状：`vue-i18n`（legacy=false，fallbackLocale=zhCN）与语言切换器（简体中文 / English / العربية）已就绪；但菜单名由后端 `/menu/my-menus` 提供（仅 `name` / `name_en`，无阿语），`Home.vue` 的 `menuName()/groupName()` 只区分 `zhCN` 与非中文（阿语回退英文）；Element Plus 2.14.8 无内置 RTL CSS。
- 实现：
  1. **菜单三语映射**：新增 `frontend/src/i18n/menuAr.js`，以 `menu_code`（=path）与 `group_code` 为键提供阿语名称，覆盖 4 个 OTB 分组（`otb-basic-group` / `otb-target-group` / `otb-split-group` / `otb-group`）与全部 OTB 菜单（业务财年、BU定义、BU-品牌、品牌-品类、品类人员、OTB门店、币种转换、国家税率、商品企划、月度销售曲线、门店销售目标、销售目标制定、销售目标查询、销售分解、采购分解、品类分解、OTB看板、品类Sale Mix、品牌汇总、商品订货补货、MMS2027 OTB 采买目标）。`Home.vue` 的 `menuName()/groupName()` 在 `lang==='ar'` 时优先取该映射，缺失回退 `name_en`。面包屑 / 页签标题经 `titleOf→menuName` 派生，自动联动。
  2. **阿语 RTL 外壳镜像**：`App.vue` 监听 locale，`lang==='ar'` 时给 `<html>` 设 `dir="rtl"`（并同步 `lang` 属性），否则 `ltr`；`.layout` 为 flex，`dir=rtl` 下侧边栏自动移到右侧、头部左右互换。`main.css` 增加 `[dir="rtl"]` 覆盖：侧边栏描边改左、`is-active` 高亮条改左、二级菜单缩进改右、logo 图标间距改左；并令 `.content` 保持 `direction:ltr`，使尚未翻译的页面正文（中文）不被破坏，待后续页面 i18n 时再放开为 RTL。
- 说明：Element Plus 2.14.8 无内置 RTL，表格/表单等组件的完整 RTL 需待页面正文翻译阶段随组件级覆盖一并处理；本阶段交付「菜单导航三语 + 导航外壳 RTL」。
- 文件：新增 `frontend/src/i18n/menuAr.js`；改 `frontend/src/views/layout/Home.vue`、`frontend/src/App.vue`、`frontend/src/styles/main.css`。`vue-tsc --noEmit` 0 错误、`vite build` 通过（2419 模块）；产物 `index-BqFqvUZ6.js` / `index-DDgbjnEO.css` 已同步 `backend/static`（`sha256` 一致）。

**2026-12-10 · 采购分解页 KPI 卡片塌陷为 12×12「错位」修复（`.chip` 类名冲突）**

- 现象：采购分解页顶部 4 枚 KPI 胶囊卡显示为极窄的竖条、数字溢出散落到面板上，整体错位（用户截图红框标注）。
- 根因：同文件 `<style scoped>` 内用于「图例色块」的 `.chip { display:inline-block; width:12px; height:12px; ... }` 与 KPI 卡片的 `.kpi.chip` **类名冲突**。`.kpi.chip` 未显式声明 `width/height`，故卡片的宽高被 `.chip` 的 `12px×12px` 覆盖（高度塌陷、宽度锁死 12px），数字与标签溢出到面板蓝底上，视觉错位。用 Playwright 复现：加入该 `.chip` 规则后卡片宽度即塌缩为 ~12px（×DSF），与线上表现一致；去掉后恢复 4 列等宽。
- 修复：将「图例色块」类名改为独立命名，消除冲突——模板 `<i class="chip chip-y">` → `<i class="lg-chip lg-y">`，`chip chip-g` → `lg-chip lg-g`；样式 `.chip/.chip-y/.chip-g` → `.lg-chip/.lg-y/.lg-g`。KPI 卡片类名 `.kpi.chip` 不改。
- 文件：`frontend/src/views/otb/planning/OtbPurchaseTargetSplit.vue`；**无 SQL 变更**。`vue-tsc --noEmit` 0 错误、`vite build` 通过（2419 模块）；产物 `index-RvNcpd4P.js` / `index-DSwmClck.css` 已同步 `backend/static`（`sha256` 一致）。需 **Ctrl+F5 硬刷新** 以加载新哈希资源、确认 KPI 面板恢复四列等宽。

**2026-12-11 · 采购分解「新品比例」口径澄清 + 确认门禁修正（端到端链路验证发现）**

- 现象（链路验证）：销售目标→销售分解→采购分解 端到端核对时发现，采购分解「确认」永远失败，报 `Q{n} 新品比例合计 300.00%，应为 100%`；此时表 A 每季新品比例合计为 300%（10 品类 × 默认 30%）。
- 根因：`init_purchase_split_lines()` 默认 `ratios = [30.0]*n`（每品类自身新品占比 30%），未归一化；而 `purchase_split_confirm()` 却按「每季合计 100%」校验（与销售分解的「品类销售占比」混淆），两者语义冲突。
- 口径确认（用户 2026-12-11 决策，**口径 B**）：**新品比例 = 各品类自身新品占比（默认 30%，取值 0–100%），跨品类不要求合计 100%**。公式：季度新品采购 = 季度销售 × 该品类新品比例；老品 = 季度销售 − 新品；老品比例 = 100% − 新品比例；表 C = A + B。因此引擎默认 30% 是**正确的**，错的是「合计 100%」的门禁与文案。
- 修复：
  1. 后端 `purchase_split_confirm()`：移除「每季新品比例合计 = 100%」校验，改为逐行校验 `0 ≤ ratio_q{n} ≤ 100`（超范围报错并指出品类）。
  2. 前端 `OtbPurchaseTargetSplit.vue`：Step 说明条公式改为「季度新品采购 = 季度销售 × Qn新品比例」；表 A 描述去掉「每季合计 100%」；合计行比例列对表 A 亦显示「—」（不求和成 300% 误导）。
  3. 设计文档 §3.2/§8/公式表 将「新品比例每季合计 100%」全部改为「各品类自身新品占比（0–100%，不求和）」。
- 文件：`backend/app/routers/otb_planning.py`、`backend/app/services/otb_planning/engine.py`（模块注释）、`frontend/src/views/otb/planning/OtbPurchaseTargetSplit.vue`；**无 SQL 变更**。`vue-tsc --noEmit` 0 错误、`vite build` 通过（2419 模块）；产物 `index-VdVlWAFF.js` / `index-CREoBwA4.css` 已同步 `backend/static`（`sha256` 一致）。后端 `.py` 改动需后端 reload/重启后生效。

**2026-12-11 · 新增「OTB参数维护」菜单（售罄率 / 折扣率，按财年维护）**

- 需求：OTB 需增加 **售罄率、折扣率**，允许维护，**按年设定**。决策（用户）：放在「基本设定」下新增独立菜单 `OTB参数维护`；粒度 = 财年 × BU（BU 可空=全局）；**本期仅维护 + 只读引用，不接入金额计算**。
- 表：`OTB_param_setting`（`id, fiscal_year, bu_code, sellthrough_rate, discount_rate, remark, status, creator, createtime, modifier, modifytime`），唯一键 `(fiscal_year, bu_code)`；售罄率/折扣率以百分比存储（默认 75.00 / 95.00）。建表脚本 `backend/sql/otb_param_setting.sql`（**需用户执行**）。
- 后端：`store.py` 增加 `param → OTB_param_setting` 映射；`otb_planning.py` 新增 `GET /param/list`、`GET /param/effective`、`GET /param/export`、`POST /param`、`PUT /param/{id}`、`DELETE /param/{id}`（校验财年必填、比例 0–100、同财年+BU 唯一）。
- 前端：新增 `views/otb/planning/OtbParamSetting.vue`（列表 + 新增/编辑/删除，财年下拉、BU 可选、售罄率%/折扣率%）；`api/otbPlanning.ts` 增加 `param*` 方法；`views.ts` 注册 `/otb/otb_param_setting`；`i18n/menuAr.js` 增加阿语名「إعدادات معاملات OTB」。
- 菜单脚本：`deploy/sql/bidb_otb_planning_param_menu.sql`（基本设定第 11 项 + ADMIN 授权，幂等，**需用户执行**）。`vue-tsc --noEmit` 0 错误、`vite build` 通过（2419 模块）；产物 `index-C8Pvpt8e.js` / `index-BfSzyFF9.css` 已同步 `backend/static`（`sha256` 一致）。后端 `.py` 改动需后端 reload/重启生效。

**2026-12-11 · 销售分解页 UI/交互调整（逐季确认 + 全年只读）**

- 需求（用户）：① 去掉「一键确认四季」，改为逐季确认；② KPI 季度胶囊出现两个「Q1」需修正；③「生成分解」「导出」放入「业务财年」查询卡；④「全年 · Q1–Q4 一起显示」视图下 Q1–Q4 占比不允许修改，仅切换单季视图时可改。
- 修复（`OtbSalesTargetSplit.vue`）：
  1. 删除「一键确认四季」按钮及其 `confirm()` 逻辑与 `Select` 图标；确认操作统一走 KPI 卡片内的逐季「确认/取消确认」。
  2. KPI 季度胶囊去掉重复「Q1」：圆点徽标 `Q{n}` 保留，标签 `Q{n} 总值` → `销售总值`，不再重复出现季度号。
  3. 将「生成分解」「导出」按钮从表格工具栏移入「业务财年」查询卡的操作区（与「刷新」并列），状态标签一并上移；移除原表格工具栏行。
  4. 占比输入框禁用条件改为 `chainQ === 0 || qStatus[q-1] === 'confirmed'`：全年视图只读，单季视图且该季未确认方可编辑；季度切换条增加「全年视图仅查看」提示。
- 后端口径不变（逐季确认接口 `confirm-quarter`/`unconfirm-quarter` 已存在）；无 SQL 变更。`vue-tsc --noEmit` 0 错误、`vite build` 通过（2419 模块）；产物 `index-D2lOWdUW.js` / `index-CwC-wQnI.css` 已同步 `backend/static`（`sha256` 一致）。

**2026-12-11 · 销售分解页 KPI 季度胶囊排成一行**

- 需求（用户）：Q1–Q4 销售总值需放在同一行显示（原 `flex-wrap:wrap` 会折成两排）。
- 修复：`.otbkpis` 由 `flex+wrap` 改为 **CSS Grid**：`grid-template-columns: minmax(210px,auto) repeat(4, minmax(0,1fr))`，年度合计占首列、Q1–Q4 各占一等分列，保证四季度总值始终同一行；`≤1080px` 降级为两列。`.otbkpi` 改 `display:flex; flex-wrap:wrap; width:100%; min-width:0`，单元格过窄时内部自动折行但不影响季度整体同行。
- 文件：`frontend/src/views/otb/planning/OtbSalesTargetSplit.vue`；无 SQL / 后端变更。`vue-tsc --noEmit` 0 错误、`vite build` 通过（2422 模块）；产物 `index-BWs8UKpj.js` / `index-Bmw1b8wV.css` 已同步 `backend/static`（`sha256` 一致）。需 **Ctrl+F5 硬刷新** 以加载新哈希资源、确认 Q1–Q4 销售总值同处一行。

**2026-12-11 · 菜单「BU定义」前移到「业务财年」之前 + 分解页品类顺序对齐品牌-品类关系 + 英文界面品类显英文名**

- 需求（用户）：① 基本设定组内把「BU定义」放在「业务财年」前面；② 销售分解、采购分解页的品类顺序需与「品牌-品类关系」的排序一致；③ 切换英文界面时品类显示英文名。
- ① 菜单排序：`deploy/sql/bidb_otb_menu_bu_before_fiscal.sql`（幂等，**需用户执行**）——`/bu/definition` sort_no=1、`/otb/otb_business_fiscal_year` sort_no=2（均在 `otb-basic-group`）；基线脚本 `deploy/sql/bidb_otb_planning_menu.sql` 同步调整顺序。
- ② 品类顺序：后端新增 `_apply_relationship_order(rows, bu_code)`，在 `GET /sales-split/lines` 与 `GET /purchase-split/table-a/b/c` 返回前，按 `store.brand_categories(bu_code)`（即 `brand_category_rel` 的 `sort_no`）对品类行动态重排，未知品类回退原 `sort_no`/`category_id`。属读取层重排，**无 SQL、无数据迁移**；关系调整后无需重新生成分解即可生效。
- ③ 英文品类名：同一函数在读取时为采购行补全 `category_name_en`（取自关系表 `categoryname`，采购明细表本身无该列，故不改表结构）；前端两页品类列改为按语言取值——`zhCN` 取 `category_name`，其余（`enUS`/`ar`）取 `category_name_en`（缺失回退中文）。
- 文件：`backend/app/routers/otb_planning.py`（新增 helper 并在两处接口调用）、`frontend/src/views/otb/planning/OtbSalesTargetSplit.vue`、`frontend/src/views/otb/planning/OtbPurchaseTargetSplit.vue`（各加 `useI18n` 与 `useEn` 计算属性）、`deploy/sql/bidb_otb_menu_bu_before_fiscal.sql`（新增，**需用户执行**）、`deploy/sql/bidb_otb_planning_menu.sql`（基线顺序同步）。`vue-tsc --noEmit` 0 错误、`vite build` 通过（2422 模块）；产物 `index-Bq6C0zB3.js` / `index-CKzpqQPc.css` 已同步 `backend/static`（`sha256` 一致）。后端 `.py` 改动需 reload/重启生效；菜单顺序脚本需用户执行后侧边栏顺序才变更。

**2026-12-11 · 销售目标制定 / 销售目标查询增加品牌维度（目标表加 brand 字段 + 品牌查询）**

- 需求（用户）：菜单「销售目标制定」与「销售目标查询」都要增加**品牌查询**。决策（用户）：**保持国家维度，但给目标表增加品牌字段，并支持按品牌查询/筛选**（即 `(国家, 品牌)` 维度）。
- DDL（**需用户执行**）：`backend/sql/otb_country_target_brand.sql`（幂等三段）——① `OTB_country_sales_target` 增加 `brand VARCHAR(32) NOT NULL DEFAULT ''`（`AFTER country`）；② 按 `OTB_shop` 各国家门店品牌回填历史行；③ 唯一键由 `(fiscal_year, country)` 改为 `(fiscal_year, country, brand)`。基线 `backend/sql/otb_planning_schema.sql` 同步。
- 后端：`GET /sales/step1` 支持 `brand` 参数并返回 `brand`/`brand_name`；`POST /sales/generate-from-shops` 改为按 `(国家, 品牌)` 汇总门店目标（门店品牌取 `OTB_shop.brand`）；`POST /sales/import` 按 `(财年, 国家, 品牌)` upsert，导入未带品牌时按该国家门店所属品牌回退；`GET /sales/export` 支持 `brand` 并补 `brand_name` 列；`_FIELD_HEADER_KEYS` 增加品牌表头别名。查询侧 `_sales_query_items(fiscalYear, brand="")`、`GET /sales-query/list`、`GET /sales-query/export` 均支持品牌过滤并在导出中加「品牌」列。`POST /sales/generate-total` 改为**先按国家聚合各品牌 AED 金额**再 upsert 一行总目标（避免多品牌重复/冲突）。
- 前端：`OtbSalesTarget.vue`、`OtbSalesTargetQuery.vue` 查询区新增**品牌下拉**（按 `brand`/`brand_name` 聚合），表格新增**品牌列**，底部合计与换算参数卡同步展示品牌；`api/otbPlanning.ts` 的 `salesStep1`/`salesExport`/`salesQueryList`/`salesQueryExport` 增加 `brand` 参数。
- 文件：`backend/app/routers/otb_planning.py`、`backend/app/services/otb_planning/store.py`、`backend/sql/otb_country_target_brand.sql`（新增，**需用户执行**）、`backend/sql/otb_planning_schema.sql`、`frontend/src/api/otbPlanning.ts`、`frontend/src/views/otb/planning/OtbSalesTarget.vue`、`frontend/src/views/otb/planning/OtbSalesTargetQuery.vue`。`py_compile` 通过、`vue-tsc --noEmit` 0 错误、`vite build` 通过（2422 模块）；产物 `index-BZcxEhsN.js` / `index-oDni0ptZ.css` 已同步 `backend/static`（`sha256` 一致）。后端 `.py` 改动需 reload/重启生效；建表/唯一键脚本需用户执行后品牌字段才落库。

**2026-12-11 · 销售分解 / 采购分解 / 品类分解增加品牌查询（筛选查看）**

- 需求（用户）：菜单「销售分解」「采购分解」「品类分解」也都要增加品牌查询。决策（用户）：采用**筛选查看**方式——顶部加「品牌」下拉，按品类所属品牌过滤品类行/品类选项、KPI 与合计按可见行重算；**不改分解表结构、不改生成与逐季确认逻辑**（仍按整个 BU 口径）。
- 后端：扩展 `_relationship_category_index()` 在 meta 中返回 `brand_name`；`_apply_relationship_order()` 为每条品类行补 `brand_name`（取自品牌-品类关系 `brand_category_rel.brand_name`，分解明细表本身无该列，读取层补全）。因此 `GET /sales-split/lines` 与 `GET /purchase-split/table-a/b/c` 返回行均带 `brand_name`；品类分解的品类来源 `GET /plan/auto-preview`（`store.brand_categories`）本就含 `brand_name`。无新接口、无 SQL。
- 前端：
  - `OtbSalesTargetSplit.vue`：加「品牌」下拉（`brandOpts` 由行 `brand_name` 聚合）；`visibleRows` 按品牌过滤作为表格数据；`annualTotal`/`quarterTotalsView`/`shareSumView`/合计行按可见行重算；品类列附品牌小字。逐季确认仍用后端整 BU `shareSum`。
  - `OtbPurchaseTargetSplit.vue`：加「品牌」下拉；A/B/C 三表 `rows` 按品牌过滤、KPI（统一含税销售/新品/老品/总采购）与合计按可见行重算；`salesAnnual` 改由销售分解行按品牌汇总。品类列附品牌小字。
  - `OtbCategoryPlan.vue`：加「品牌」下拉过滤「品类」下拉（`filteredCategories`，切换品牌自动选中该品牌首个品类）；BU 切换清空品牌筛选。
- 文件：`backend/app/routers/otb_planning.py`、`frontend/src/views/otb/planning/OtbSalesTargetSplit.vue`、`frontend/src/views/otb/planning/OtbPurchaseTargetSplit.vue`、`frontend/src/views/otb/planning/OtbCategoryPlan.vue`；**无 SQL 变更**。`py_compile` 通过、`vue-tsc --noEmit` 0 错误、`vite build` 通过（2422 模块）；产物 `index-D1bgGyuV.js` / `index-Y3B0dcTy.css` 已同步 `backend/static`（`sha256` 一致）。后端 `.py` 改动需 reload/重启生效；需 Ctrl+F5 硬刷新。

**2026-12-11 · 采购分解公式/布局重构（÷0.75÷0.95、派生只读、汇总值、全年只读、总采购目标修正）**

- 需求（用户）：①单季视图删除「年度新品/老品采购目标」与「年度差异值」两列；②「采购总值」改为只读，`= 当季品类销售总值 × 新品(老品)比例 ÷ 0.75 ÷ 0.95`；③新增「汇总值」列（只读）= JAN+FEB+MAR；④JAN 默认 `= (品类1月销售额 ÷ 当季销售总值) × 当季采购总值`，2/3 月同理，1/2/3 月默认值可改；⑤差异值（只读）= 当季采购总值 − 汇总值；⑥选择「全年 Q1–Q4 一起显示」时所有单元格全部只读；⑦反馈「总采购目标数据不对」，一并检查。
- 后端 engine：新增 `SELL_THROUGH=0.75 / DISCOUNT=0.95 / PURCHASE_DENOM` 与 `purchase_value(sales, ratio) = r1(sales × ratio ÷ 100 ÷ PURCHASE_DENOM)`；`init_purchase_split_lines` 表 A/B 季度采购总值改用 `purchase_value`（表 C 随 A+B 修正）。
- 后端 router：`_set_cell` 的 `purchase_split_line` 可写白名单移除 `q{q}_total`，仅保留 `ratio_q*` 与 `q{q}m{j}`；`_recalc_purchase_line` 重写——季度采购总值公式派生、**保留用户已录入月度值不被覆盖**、`q{n}_diff = 采购总值 − Σ三个月`、`annual_target = Σ季度采购总值`、`total_diff = 年度采购目标 − 全年 12 个月汇总`（修正原恒为 0）；表 C 仍由 `_sync_table_c` 维护 A+B。
- 前端 `OtbPurchaseTargetSplit.vue`：年度目标/年度差异值列加 `v-if="quarter===0"`（差异值另加 `tab!=='c'`）；采购总值列改只读加粗；新增「汇总值」列（`monthSum`）；月度/比例输入 `:disabled="quarter===0 || !isQConfirmed(q)"`（全年视图全只读）；`summaryMethod` 增加 `msum-` 合计；**KPI ④「总采购目标」改用 `grandTotal`（表 C 年度汇总 = 新品+老品，与当前查看的表无关）**，修复原 `totalAnnual` 随 tab 切换导致 KPI ④ 只显示新品/当前表合计的问题；底部「合计」图例改用 `tabTotal`（当前表合计）。
- 数据：库内 FY2027 既有采购分解数据为**旧公式**（无 ÷0.75÷0.95，表 C 总值 = 原始销售），需后端 reload 后在页面点「生成采购目标」重新生成方为正确口径。
- 文件：`backend/app/routers/otb_planning.py`、`backend/app/services/otb_planning/engine.py`、`frontend/src/views/otb/planning/OtbPurchaseTargetSplit.vue`；**无 SQL 变更**。`py_compile` 通过、`vue-tsc --noEmit` 0 错误、`vite build` 通过（2422 模块）；产物 `index-GKlh1oCg.js` / `index-CJ3gkwUz.css` 已同步 `backend/static`（`sha256` 一致）。后端 `.py` 改动需 reload/重启生效；需 Ctrl+F5 硬刷新，并重新「生成采购目标」。

**2026-12-11 · 采购分解改为「逐季确认」（4 季 4 个按钮，参照销售分解）**

- 需求（用户）：采购分解需按每季确认，4 个季度 4 个按钮，不能只加一个按钮；交互参照销售分解逐季确认。
- DDL（**需用户执行**）：`backend/sql/otb_purchase_split_quarter_confirm.sql`（幂等）为 `OTB_purchase_split` 增量添加 `q1_status..q4_status`（默认 `draft`），基线 `backend/sql/otb_planning_schema.sql` 同步。
- 后端 router：新增 `_purchase_qstatus_ready()`（列就绪判定，未升级优雅降级）；`_purchase_table` 返回新增 `purchaseQStatus`（采购逐季状态）与 `purchaseQuarterConfirm`（是否启用）；新增 `POST /purchase-split/confirm-quarter`（校验销售季度已确认 + 该季新品比例 0–100%，置该季 confirmed，四季全确认同步主表 status）与 `POST /purchase-split/unconfirm-quarter`（置回 draft、整年回退草稿）；新增 `_require_purchase_quarter_editable` 接入 `_set_cell`（采购某季确认后锁定该季比例/月度编辑）；`purchase_allocate` 增加「采购季度已确认」校验（配合销售季度确认双重门禁）。旧 `/purchase-split/confirm` 保留兼容。
- 前端 `OtbPurchaseTargetSplit.vue`：移除工具栏单一「确认」按钮；新增「采购分解季度确认」条（Q1–Q4 各 1 个「确认/取消确认」按钮，共 4 个；销售该季未确认时置灰并提示）；`pQStatus`/`purchaseQuarterConfirm`/`actingQ` 状态接入 `loadAll`；`isQEditable()` 综合「非全年视图 + 销售已确认 + 采购未确认锁定」控制输入禁用；`canAllocate()` 控制表 C「分配」可用性。
- API：`api/otbPlanning.ts` 增加 `purchaseConfirmQuarter` / `purchaseUnconfirmQuarter`。
- 文件：`backend/app/routers/otb_planning.py`、`backend/sql/otb_purchase_split_quarter_confirm.sql`（新增，**需用户执行**）、`backend/sql/otb_planning_schema.sql`、`frontend/src/api/otbPlanning.ts`、`frontend/src/views/otb/planning/OtbPurchaseTargetSplit.vue`。`py_compile` 通过、`vue-tsc --noEmit` 0 错误、`vite build` 通过（2422 模块）；产物 `index-LDNUau9y.js` / `index-Cu1Zdi8n.css` 已同步 `backend/static`（`sha256` 一致）。后端 `.py` 需 reload；季度状态列脚本需用户执行后逐季确认才生效；Ctrl+F5。

**2026-12-11 · OTB 页面中英文双语国际化（vue-i18n `otbPlan` 命名空间全覆盖）**

- 需求（用户）：`OTB对应的页面，需要支持中文及英文`。决策（用户）：范围＝**全部 OTB 页面**；方式＝**逐页写入 vue-i18n key**（抽成 `otbPlan.*` 写入 `i18n/otbPlan.js` 的 zhCN/enUS 双语包，`i18n/index.js` 将 `otbPlan.zhCN/enUS` 并入各语言包，`ar` 复用英文）。
- 词条：`otbPlan.js` 新增/补全 16 个命名空间（`common`、`fiscal`、`owner`、`currency`、`tax`、`param`、`shop`、`shopTarget`、`merch`、`salesTarget`、`salesQuery`、`salesSplit`、`purchaseSplit`、`categoryPlan`、`mms`），zhCN/enUS 键一一对应（新增 `exportFileName`/`tplFileName` 覆盖导出与模板文件名）。已做键平衡校验（两语言各命名空间键集合完全一致）。
- 页面：`views/otb/planning/*.vue` 12 个页面 + `views/otb/MmsOtbTarget.vue`（`/otb/mms-target`）全部接入 `useI18n`，模板文案、表头、说明条、按钮、成功提示、导出文件名均改用 `t('otbPlan.*')`。响应式要点：`baseCols`/`headerGroups`/`detailFields`/`summaryMethod`/`tabLabel` 等含 `t()` 的逻辑改为 `computed`（切换语言即时重算）；含 `<b>` 的长说明用 `v-html="t(...)"` + `.xxx :deep(b)`；带插值词条用 `t(key,{n|q|cat|...})`；品类名按 `locale !== 'zhCN'` 取 `category_name_en`；`MmsOtbTarget` 的 `SEED_STORES` 门店/国家/区域为**数据值**保留原样。顶层 `OtbDashboard/OtbCategory/OtbBrand/OtbBrandCategory/OtbSalesCurve/OtbReplenishment/BuDefinition/BuBrandRelation` 已使用既有 `otb.*`/`bu.*` 命名空间，本就双语。
- 文件：`frontend/src/i18n/otbPlan.js`、`frontend/src/views/otb/planning/*.vue`（12）、`frontend/src/views/otb/MmsOtbTarget.vue`；**无 SQL / 无后端变更**。`vue-tsc --noEmit` 0 错误、`vite build` 通过（2423 模块）；产物 `index-C5mQeuI5.js` / `index-Dqxx3FsK.css` 已同步 `backend/static`（`sha256` 一致）。仅前端，需 **Ctrl+F5 硬刷新**。

**2026-12-11 · 采购分解「新老品分开确认」+ 修复「新品比例输入报错」**

- 需求（用户）：采购分解需**新老品分开确认**——同一季度「新品」和「老品」都确认后，才能往下做品类规划；另：输入新品比例值后系统报错需修复。
- **缺陷根因（新品比例报错）**：`_recalc_purchase_line` 表 B 段落 `a_ratio = {q: ... for q in range(1, 5)}`（键 1..4），但循环 `for q in range(4)` 内取 `a_ratio[q]`（键 0..3）→ `KeyError: 0`；被 `edit_cell` 的 `except ... _fail(exc)` 转为 HTTP 400，`detail` 显示 `"0"`。**修复**：改为 `ratio_b = 100.0 - a_ratio[q + 1]`。
- DDL（**需用户执行**）：`backend/sql/otb_purchase_split_newold_confirm.sql`（幂等，逐列 `ALTER ... ADD COLUMN` 8 列：`q1..q4_new_status`、`q1..q4_old_status`，默认 `draft`；前置须先执行 `otb_purchase_split_quarter_confirm.sql`）；基线 `backend/sql/otb_planning_schema.sql` 同步加入这 8 列。
- 后端 router：新增 `_purchase_part_ready()`（新老品列就绪判定，未升级优雅降级）、`_sync_purchase_quarter_aggregate()`（按新品&老品两分项聚合该季 `q{q}_status`，四季全确认同步主表 `status`）；`_require_purchase_quarter_editable(purchase_split_id, q, table_code)` 增加 `table_code`，表 A 以 `q{q}_new_status` 锁定、表 B 以 `q{q}_old_status` 锁定；`_purchase_table` 返回新增 `purchaseNewStatus`/`purchaseOldStatus`/`purchasePartConfirm`；`confirm-quarter`/`unconfirm-quarter` 兼容分项（整季确认＝新品+老品同时确认）；新增 `POST /purchase-split/confirm-part-quarter`（`extra.part=new|old`，确认前对表 A 校验各品类新品比例 0–100%）与 `POST /purchase-split/unconfirm-part-quarter`；`purchase_allocate` 门禁改为**同季新品&老品均 confirmed** 才可进入品类分解。
- 前端 `OtbPurchaseTargetSplit.vue`：`pq-bar` 每季拆「新品·Qn（表A）」「老品·Qn（表B）」两行，各带确认/取消确认按钮（`pNewStatus`/`pOldStatus`/`actingPart`）；`canAllocate()` 需同季新品&老品均 `confirmed`；`isQEditable()` 表 A 看 `pNewStatus`、表 B 看 `pOldStatus`、表 C 恒只读；`purchasePartConfirm=false` 时回退整季单按钮并提示 `partNotEnabled`；「分配」按钮禁用时以 `partHint` 作 title 提示。
- API：`api/otbPlanning.ts` 增加 `purchaseConfirmPartQuarter` / `purchaseUnconfirmPartQuarter`。i18n：`purchaseSplit` 新增 `partNew/partOld/partHint/confirmPartOk/unconfirmPartMsg/unconfirmPartOk/partNotEnabled`（zhCN/enUS）。
- 文件：`backend/app/routers/otb_planning.py`、`backend/sql/otb_purchase_split_newold_confirm.sql`（新增，**需用户执行**）、`backend/sql/otb_planning_schema.sql`、`frontend/src/api/otbPlanning.ts`、`frontend/src/i18n/otbPlan.js`、`frontend/src/views/otb/planning/OtbPurchaseTargetSplit.vue`。`py_compile` 通过、`vue-tsc --noEmit` 0 错误、`vite build` 通过（2423 模块）；产物 `index-D5JLJNVa.js` / `index-DJ0k--i9.css` 已同步 `backend/static`（`sha256` 三处一致）。后端 `.py` 需 reload；新老品列脚本需用户执行后生效；库内 FY2027 采购分解为旧公式数据，需点「生成采购目标」重建；Ctrl+F5。

**2026-12-11 · 采购分解表 C「总采目标」每季度增加「差值」列**

- 需求（用户）：采购分解页，表 C（总采目标）每个季度在月份后增加一个「差值」列。
- 后端：`engine.init_purchase_split_lines` 与 `_sync_table_c` 为表 C 行补算 `q{q}_diff`（= 表C季度采购总值 − JAN..MAR 汇总 = 表A差值 + 表B差值）与 `total_diff`（= 年度采购目标 − 全年 12 月汇总）；`_PURCHASE_LINE_FIELDS` 已含这两类字段，可直接持久化。**无 SQL、无新列**（`q*_diff`/`total_diff` 列已存在）。
- 前端 `OtbPurchaseTargetSplit.vue`：季度「差异值」列（`colDiff`/`qdiff-${q}`）由原 `v-if="tab !== 'c'"` 改为 **A/B/C 均显示**，表 C 每季度在三个月后即展示差值；`summaryMethod` 的 `qdiff-` 合计对表 C 同样生效。
- 文件：`backend/app/services/otb_planning/engine.py`、`backend/app/routers/otb_planning.py`、`frontend/src/views/otb/planning/OtbPurchaseTargetSplit.vue`。`py_compile` 通过、`vue-tsc --noEmit` 0 错误、`vite build` 通过（2423 模块）；产物 `index-C1yFmGzF.js` / `index-nvysZIw4.css` 已同步 `backend/static`（`sha256` 三处一致）。后端 `.py` 需 reload；库内旧数据点「生成采购目标」重建后表 C 差值方为新口径；Ctrl+F5。

**2026-12-11 · 采购分解查询区改版（按钮下移 + 刷新→查询 + 收起查询）**

- 需求（用户）：把「生成采购目标」「导出当前表」按钮移到「业务财年」查询下方；「刷新」改为「查询」，「导出当前表」放在「查询」后面；增加一个向上折叠按钮。
- 前端 `OtbPurchaseTargetSplit.vue`：删除原 `.table-toolbar`（其按钮与状态标签整体移入查询卡）；查询卡 `.search-card-actions` 现为「状态标签（靠左，`margin-right:auto`）+ 生成采购目标 + 查询（原刷新，`common.search`）+ 导出当前表 + 收起查询按钮」。折叠按钮用 `text circle` 图标（展开时 `ArrowUp`/收起时 `ArrowDown`），绑定 `searchCollapsed`，`v-show="!searchCollapsed"` 控制查询条件表单显隐，`title` 提示 `collapseQuery`/`expandQuery`。
- i18n：`purchaseSplit` 新增 `collapseQuery`（收起查询）/`expandQuery`（展开查询），zhCN/enUS。
- 文件：`frontend/src/views/otb/planning/OtbPurchaseTargetSplit.vue`、`frontend/src/i18n/otbPlan.js`；**无 SQL / 无后端变更**。`vue-tsc --noEmit` 0 错误、`vite build` 通过（2423 模块）；产物 `index-BWElDKM7.js` / `index-O-HijyI0.css` 已同步 `backend/static`（`sha256` 三处一致）。仅前端，需 **Ctrl+F5**。

**2026-12-11 · 采购公式接入 OTB 参数 + 修正老品采购口径 + BU定义菜单前移**

- 需求（用户）：① 新品采购 `季度销售 × Qn新品比例 ÷ 0.75 ÷ 0.95` 的 0.75/0.95 **改取 OTB 参数值**；② 将「BU定义」移到「业务财年」前面；③ 老品采购总目标不对（连带总采购不对），校验逻辑。
- **老品口径缺陷（权威来源：`docs/MMS2027_OTB采买目标_系统开发文档.md` §5.3 第 169 行）**：`Qn老品采购 = r1(品类Qn销售 − 新品销售)`，**不除售罄率/折扣率**。原实现错把老品也 `÷ 0.75 ÷ 0.95`，使老品被放大 1/0.7125≈1.4 倍、总采购随之偏大。**修复**：新增 `engine.old_purchase_value(sales, ratio)=r1(sales×ratio/100)`（不除系数），A 用 `purchase_value`、B 用 `old_purchase_value`；`_sync_table_c` C=A+B 不变。实测 MMS/FY2027：老品合计 43589.0 → 31057.4，总采购 62270.1 → 49738.5，新品合计 18681.1 不变。
- **参数化（需求①）**：`engine.purchase_value(sales, ratio, sell_through_pct=None, discount_pct=None)` 接受百分比参数；新增 `purchase_denom()` = `售罄率%/100 × 折扣率%/100`（缺省 75/95 → 0.7125）。新增 `_effective_purchase_param(fiscalYear, buCode)`（BU 专属→财年全局→默认 75/95，表不存在时静默回退）；`purchase_split_init` 与 `_recalc_purchase_line` 均按财年×BU 取参数传入。老品不涉及参数（不除系数）。
- **菜单（需求②）**：`deploy/sql/bidb_otb_menu_bu_before_fiscal.sql` 重新整理为「暂存 91/92 → 落 1/2」幂等脚本（`idx_group` 非唯一，安全）；基线 `bidb_otb_planning_menu.sql` 第二段已为 BU定义=1/业务财年=2。**该 UPDATE 属数据库变更，需用户执行**（当前库仍为 业务财年=1/BU定义=2）。执行后刷新页面/重登生效。
- 前端：`i18n/otbPlan.js` 更新 `purchaseSplit.pbarDesc/descA/descB`、参数页 `tip`、`mms.p2Desc`（中英）——文案改为「新品÷售罄率÷折扣率（取 OTB 参数）、老品不除系数」。
- 文件：`backend/app/services/otb_planning/engine.py`、`backend/app/routers/otb_planning.py`、`deploy/sql/bidb_otb_menu_bu_before_fiscal.sql`、`frontend/src/i18n/otbPlan.js`。`py_compile` 通过、`vue-tsc --noEmit` 0 错误、`vite build` 通过（2423 模块）；产物 `index-BJoA25lQ.js` / `index-O-HijyI0.css` 已同步 `backend/static`（`sha256` 三处一致）。后端 `.py` 需 reload；库内旧采购数据需点「生成采购目标」重建为新口径；菜单排序需执行 SQL；Ctrl+F5。

**2026-12-11 · 采购分解新增「确认后」采购目标（KPI + 表格新增确认列）**

- 需求（用户）：采购分解卡片上「新品/老品/总采购目标」各增加一个「确认后」的采购目标；表 A/B/C 各增加一列「确认年度新品/老品/总采购采购目标」。经确认口径：**四季全确认才显示**；表 C 列名用「确认年度总采购目标」（用户原文「老品」为笔误）。
- 前端 `OtbPurchaseTargetSplit.vue`：KPI 卡 ②③④ 在原值下方新增 `.v-confirm` 行「确认后：<b>值/—</b>」（未全确认灰显、全确认后绿色高亮）；全年视图在「年度目标」列右侧新增列 `column-key="annual-confirmed"`（按 tab 表 A/B/C 分别取 `colConfirmNewAnnual/colConfirmOldAnnual/colConfirmTotalAnnual` 列名），单元格在 `confirmAnnualShown && annual_target≠0` 时显示 `annual_target`，否则「—」。
- 新增 computed：`allPartConfirmed(part)`（分项四季全 `confirmed`；新老品分开确认未启用时回退整季聚合 `pQStatus`，均未启用返回 false）、`newAnnualConfirmed/oldAnnualConfirmed/totalAnnualConfirmed`（总采购=新品且老品均全确认）、`confirmAnnualShown`（随 tab）、`confirmAnnualLabel`（随 tab）。`summaryMethod` 增加 `annual-confirmed` 分支：未全确认合计显示「—」，否则对非零行求和。
- i18n：`purchaseSplit` 新增 `kpiConfirmed`（确认后）、`colConfirmNewAnnual`、`colConfirmOldAnnual`、`colConfirmTotalAnnual`，zhCN/enUS（`purchaseSplit` 键各 75，双语一一对应）。
- 文件：`frontend/src/views/otb/planning/OtbPurchaseTargetSplit.vue`、`frontend/src/i18n/otbPlan.js`；**无 SQL / 无后端变更**。`vue-tsc --noEmit` 0 错误、`vite build` 通过（2423 模块）；产物 `index-oI5QeR-u.js` / `index-CPbnzauW.css` 已同步 `backend/static`（`sha256` 三处一致）。仅前端，需 **Ctrl+F5**。数值来源仍为现有 `annual_target`，需先确认对应分项四季（执行 `otb_purchase_split_newold_confirm.sql` 后才有分项状态）。

**2026-12-11 · 品类新增「新品默认比例」并被采购分解引用**

- 需求（用户）：在「品类」里设定一个**新品默认比例**，供后续（采购分解生成）引用。
- 数据库：`bidb.category_summary` 新增 `new_ratio DECIMAL(6,2) NOT NULL DEFAULT 30.00`（%/0–100），增量脚本 `backend/sql/otb_category_new_ratio.sql`（幂等加列，**需用户执行**）；基线 `backend/sql/bidb_schema.sql` 已同步列与迁移提示。历史行自动取默认 30。
- 后端：`CategoryIn` 增 `new_ratio`；`category_upsert` 条件写入 `new_ratio`（`_category_new_ratio_ready()` 缺列优雅降级、不报 1054）；新增 `otb_service.category_new_ratio_map(fy,bu)`。`purchase_split_init` 在未显式传 `ratios` 时，按 `store.category_default_ratios(fy,bu)`（读 `category_summary.new_ratio`）逐品类引用为表 A 新品比例初值，缺失品类/缺列回退 30%（`engine.init_purchase_split_lines` 不变，仍接收 ratios 列表）。
- 前端 `OtbCategory.vue`：新增可编辑列「新品默认比例 %」（`el-input-number`，0–100，精度 2，表头带说明 tooltip）；`loadData` 归一化 `new_ratio`（缺省 30）；`dirty` 纳入 `new_ratio` 变更（改后可点「批量保存」）；`batchSave` 已透传 `new_ratio`。
- i18n `i18n/index.js` `otb.cat`：新增 `newRatio`（新品默认比例 %）、`newRatioTip`，中英。
- 文件：`backend/sql/otb_category_new_ratio.sql`（新）、`backend/sql/bidb_schema.sql`、`backend/app/routers/otb.py`、`backend/app/services/otb/otb_service.py`、`backend/app/services/otb_planning/store.py`、`backend/app/routers/otb_planning.py`、`frontend/src/views/otb/OtbCategory.vue`、`frontend/src/i18n/index.js`。`py_compile` 通过、`vue-tsc --noEmit` 0 错误、`vite build` 通过（2423 模块）；产物 `index-XrTUBtV-.js` / `index-DrrefJ8o.css` 已同步 `backend/static`（`sha256` 三处一致）。**需用户执行 SQL 加列**、后端 `.py` reload；改比例后点「生成采购目标」重建采购分解即引用新默认比例；Ctrl+F5。

**2026-12-11 · 采购分解表 A/B/C 品类前增加「序号」列**

- 需求（用户）：表 A、表 B、表 C 在一个品类前面增加一个序号。
- 前端 `OtbPurchaseTargetSplit.vue`：在三表共用的 `el-table` 品类列前新增 `<el-table-column type="index">` 序号列（`column-key="seq"`、宽 58、居中、`fixed`），随 tab 对 A/B/C 均生效；序号为当前视图（按品牌过滤后）的行序 1..N。`summaryMethod` 对 `seq` 列返回空，合计行序号格留空。
- i18n `purchaseSplit` 新增 `colSeq`（序号 / No.），zh/en 各 76 键一一对应。
- 文件：`frontend/src/views/otb/planning/OtbPurchaseTargetSplit.vue`、`frontend/src/i18n/otbPlan.js`；**无 SQL / 无后端变更**。`vue-tsc --noEmit` 0 错误、`vite build` 通过（2423 模块）；产物 `index-IOzXdTMy.js` / `index-CsHTNI4z.css` 已同步 `backend/static`（`sha256` 三处一致）。仅前端，需 **Ctrl+F5**。

**2026-12-11 · 门店销售目标月额只读 + 新增「门店销售查询」页（未税原币 / 含税 AED 双口径）**

- 需求（用户）：① 门店销售目标「导入完成的金额，其各月的门店金额是不能修改的」；② 增加「门店销售查询」页，页面风格与门店销售目标一样，显示门店未税销售金额与含税销售金额（转换 AED），两个页签：未税（原币）/ 含税（AED）。
- **月额锁定**：前端 `OtbShopTarget.vue` 的 JAN–DEC 列由 `el-input-number` 改为只读 `span`（`fmt3(row.mN)`），并清理已无用的 `editCell()` 与 `AMOUNT_DIGITS` 导入；后端 `otb_planning.py` `_set_cell` 对 `key=="shop_target"` 的 `m1..m12` 直接拒绝（提示「门店销售目标由导入生成，各月门店金额不可修改；如需调整请重新导入」）。
- **门店销售查询后端**：新增 `_shop_sales_query_items(fiscalYear)` —— 逐门店输出 `untaxed[]`（原币 12 月）、`taxed[]`（`engine.aed_wan(未税, 汇率, 税率)` = AED 万元 12 月）、`annual_untaxed` / `annual_taxed`、`exrate`、`tax_rate`；汇率取 `OTB_currencyExchangeRate`（`tarcurrency='AED'`，带缓存），税率取 `OTB_country_tax`；含税口径与「销售目标查询」一致。新增 `GET /shop-target/query/list` 与 `GET /shop-target/query/export`（导出为「门店 × 口径」平表，未税原币/含税 AED 各一行，金额 `0.000`）。
- **门店销售查询前端**：新建 `views/otb/planning/OtbShopSalesQuery.vue`，布局与 `OtbShopTarget.vue` 一致（左国家/区域树可折叠 + 查询卡 + 表格），顶部 `el-tabs` 两个页签：未税（原币）/ 含税（AED 万元）。每页签一张表（序号｜门店编号｜门店名称｜国家｜区域｜币种｜JAN–DEC｜年度合计），`show-summary` 汇总每月与年度；未税底部按币种分组合计、含税底部给 AED 万元总合计；青绿=未税、橙=含税。数据源 `shopTargetQueryList`。
- **登记**：`views.ts` 新增 `'/otb/otb_shop_sales_query': OtbShopSalesQuery`；`api/otbPlanning.ts` 新增 `shopTargetQueryList/shopTargetQueryExport`；`i18n/otbPlan.js` 新增 `shopQuery` 命名空间（zh/en 各 13 键一一对应）；`deploy/sql/bidb_otb_planning_menu.sql` 目标制定组新增第 4 项门店销售查询（`group_sort=2, sort_no=4`，含授权 ADMIN，幂等）。
- 文件：`backend/app/routers/otb_planning.py`、`frontend/src/views/otb/planning/OtbShopTarget.vue`、`frontend/src/views/otb/planning/OtbShopSalesQuery.vue`（新）、`frontend/src/utils/views.ts`、`frontend/src/api/otbPlanning.ts`、`frontend/src/i18n/otbPlan.js`、`deploy/sql/bidb_otb_planning_menu.sql`。`py_compile` 通过、`vue-tsc --noEmit` 0 错误、`vite build` 通过（2426 模块）；产物 `index-CUr_dZxn.js` / `index-BPM_OinB.css` 已同步 `backend/static`（`sha256` 三处一致）。**需用户执行菜单 SQL**（插入门店销售查询菜单并授权）、后端 `.py` reload；Ctrl+F5。

**2026-12-11 · 门店销售查询菜单移到门店销售目标下方 + 品类「新品默认比例」列前移到品类名称后**

- 需求（用户）：① 将「门店销售查询」菜单放到「门店销售目标」菜单下面；② 品类页「没有看到新品默认比例 %」。
- **菜单排序**：`deploy/sql/bidb_otb_planning_menu.sql` 目标制定组调整为 门店销售目标=1 → **门店销售查询=2** → 销售目标制定=3 → 销售目标查询=4（原为 …/销售目标制定=2/销售目标查询=3/门店销售查询=4）。插入段与统一归位段均已同步；幂等，重跑即按 `sort_no` 重排。**需用户重新执行该 SQL**。
- **新品默认比例列未见原因**：经核对——`OtbCategory.vue` 列代码、i18n `otb.cat.newRatio/newRatioTip`、构建产物（`new_ratio` 与「新品默认比例」均在 JS bundle 内）均正常；`backend/static` 为正确被服务目录（`index.html` 指向当前构建）。该列原先排在 `cost_rate` 之后（第 10 列，约 1100px+），常规宽度屏幕需横向滚动才能看到。**修复**：将「新品默认比例 %」列从表尾前移到「品类名称」列之后，醒目可见。另：若尚未执行 `backend/sql/otb_category_new_ratio.sql` 加列，数据按 30% 兜底显示，**需用户执行该 SQL** 才能持久化保存。
- 文件：`frontend/src/views/otb/OtbCategory.vue`、`deploy/sql/bidb_otb_planning_menu.sql`、`docs/MMS2027_OTB_十菜单系统开发文档.md`。`vue-tsc --noEmit` 0 错误、`vite build` 通过（2426 模块）；产物 `index-BTsE64_W.js` / `index-D1i_9WR-.css` 已同步 `backend/static`（`sha256` 三处一致）。**需用户重跑菜单 SQL、执行加列 SQL（若未执行）**；Ctrl+F5。

**2026-12-11 · 「确认年度采购目标」口径修正为「已确认季度的采购总值之和」（按季累加）**

- 现象（用户）：采购分解页「年度总采购目标」与「确认年度总采购目标」显示完全一样（后面有差值列但两列相同）。
- 根因：`OtbPurchaseTargetSplit.vue` 中「年度…采购目标」列与「确认年度…采购目标」列**都取同一个字段 `annual_target`**（`annual-confirmed` 分支原实现为 `confirmAnnualShown && annual_target≠0` 时显示 `annual_target`），故两列恒等。
- **新口径（用户确认）**：「确认年度…采购目标」= **已确认季度的采购总值之和**（`Σ q{n}_total`，仅累加已确认季度，未确认季度计 0）。不再要求「四季全确认才显示」，改为**按季累加随时可见**。
  - 表 A（新品）：季度新品确认（`pNewStatus[q-1]=='confirmed'`；聚合确认模式下用 `pQStatus`）时累加该季 `q{n}_total`。
  - 表 B（老品）：同理按 `pOldStatus` 累加。
  - 表 C（总采购）：该季「新品且老品均确认」（或聚合确认确认）时累加该季 `q{n}_total`。
  - KPI 卡 ②③④「确认后」值同步改为新品/老品/总采购的**已确认季度累加值**；确认功能未启用（无分项/逐季确认）时仍显示「—」。
- 前端 `OtbPurchaseTargetSplit.vue`：移除 `allPartConfirmed / newAnnualConfirmed / oldAnnualConfirmed / totalAnnualConfirmed / confirmAnnualShown`；新增 `confirmFeatureEnabled`、`quarterPartConfirmed(q,part)`、`quarterTotalConfirmed(q)`、`rowConfirmedAnnual(row,which)`、`newConfirmedAnnual / oldConfirmedAnnual / totalConfirmedAnnual`；`annual-confirmed` 单元格与 `summaryMethod` 合计改为按季累加。**仅前端，无 SQL、无后端变更**。
- 文件：`frontend/src/views/otb/planning/OtbPurchaseTargetSplit.vue`。`vue-tsc --noEmit` 0 错误、`vite build` 通过（2426 模块）；产物 `index-DvzkbMdQ.js` / `index-Dp4R1lC0.css` 已同步 `backend/static`（`sha256` 三处一致）。仅前端，需 **Ctrl+F5**。

---

> 本文档为需求确认后的开发基线。后续变更须先更新本文档，再修改代码。
