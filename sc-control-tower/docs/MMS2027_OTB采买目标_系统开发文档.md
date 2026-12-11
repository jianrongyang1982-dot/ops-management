# MMS 2027 OTB 采买目标 · 系统开发文档

> 版本：终版对齐 1.0  
> 权威来源：`MMS2027_OTB采买目标_流程与呈现规格_终版.html`（工作区，253,103 bytes）  
> 目标工程：`sc-control-tower`（FastAPI + Vue 3 + Element Plus + MySQL/OceanBase）  
> 原则：**append-only、模型与数据分离、一个实例一个 OTB 出口、每个数字有出处**，不改动既有 OTB / XB 模块。

---

## 1. 文档目的与范围

本文档把终版 HTML 原型中的**交互、字段、公式、权限、校验口径**逐项落成系统工程规格，作为后端、前端、数据库脚本与验收的共同依据。原型是唯一口径权威：任何实现与原型冲突时，以原型为准并更新本文档。

本次纳入系统的功能范围：

1. 模块一：门店销售目标（按 BU 导入，门店 × 12 月）。
2. 权威五步 OTB 计算链路：币种转换 → 品类销售占比 → 新品采购 → 老品采购 → 总采购。
3. 三张采购表（A 新品 / B 老品 / C 总采购）拆解至 1–12 月，季度过滤三表联动。
4. 品项负责人权限、表 C「分配」入口、表 C 品类季度金额带出。
5. 品类策略规则（3C）按小类设定 Strategy 并回写第2种模型。
6. 第2种模型：119 行 × 27 中文字段 + 4 英文分类（默认隐藏），含新品金额分配、月份系数/金额/新品数量。
7. TTL 行只读汇总（OTB Mix、新品数量、Full Plan SKU），明细行黄底可编辑。
8. 四枚金额胶囊（表 C 带出 / TTL 汇总 / 已分配 / 剩余分配）、AED–万元切换。
9. 审计留痕、草稿版本、发布快照。

不纳入：既有 `/api/otb/*` 的接口与表、XB 冻结结构、Android/mobile 端适配。

---

## 2. 终版功能对齐矩阵

| # | 终版 HTML 章节/元素 | 系统落地位置 | 实现要点 |
|---|---|---|---|
| 1 | §1 门店销售目标 / `#t1` | `MmsOtbTarget.vue` 页签①、`mms_otb_doc.storeTargets` | 8 门店 × 12 月，原币未税；含税 AED 为派生 |
| 2 | §8 Step 1 币种转换 / `#tFx` | `engine.compute_fx` | BHD 9.74 / OMR 9.55 / AED 1.00；税率可编辑；元→万元 AED |
| 3 | §8 Step 2 品类销售占比 / `#tChain2` | `engine.compute_chain_sales` | 36 格可编辑；父表头「品类销售占比」下 Q1–Q4；金额列名为「汇总值」；月汇总/差异列已删除 |
| 4 | §8 Step 3–5 表 A/B/C / `#tNewBuy` `#tOldBuy` `#tTotalBuy` | `engine.compute_chain_buy` | 新品比例 36 格可编辑；老品比例取补；表 A/B 月度可编辑；表 C 派生只读 |
| 5 | 三条 `.chain3qBar` 季度切换 | 前端共享 `chain3Q` 状态 | 全年隐藏「分配」；单季显示；切换同步第2种模型月份与带出金额 |
| 6 | 品项负责人权限 / `#ownerSel` | `mms_otb_owner` 表 + `/owners` 接口 | 仅负责品类可点分配；服务端二次校验 |
| 7 | 表 C「分配」入口 | `/allocate` 接口 | 带入品类 + 季度，定位第2种模型，滚动到 `#catRuleCard` |
| 8 | 品类策略规则 / `#strategy3` | `mms_otb_doc.strategy3` | 按「小类」匹配；「重点小类」→重点；「必须品少量开发」→同行「增加小类」值 |
| 9 | 第2种模型 / `#t3m2` | `engine.compute_model2` | 119 行、27 列、4 英文分类隐藏；只展示当前品类 |
| 10 | 四枚胶囊 / `#m2OtbKpis` | `GET /state` 返回 `kpis` | 表 C 带出胶囊位于首位，同款 `otbkpi` 样式 |
| 11 | TTL 小类 OTB Mix 只读汇总 | `compute_model2` | 明细 Mix 之和，随明细实时刷新 |
| 12 | TTL 行新品数量 / Full Plan SKU 只读汇总 | `compute_model2` | 明细求和，总计 = 32 个小类汇总 |
| 13 | 金额比例 / 月份系数 / 新品数量 | `mms_otb_doc.model2Input` | 按季独立保存；TTL 行留空；系数默认 1/3 |
| 14 | AED / 万元切换 | 前端 `kpiUnit` 状态 | 两组胶囊共用单位；服务端只返回 AED 原值 |
| 15 | §7 验收清单 1–10 | 本文档 §10 | 自动化验证 + 页面断言 |

---

## 3. 系统架构与接入点

```
frontend/src/views/otb/MmsOtbTarget.vue   ← 三个页签、全部表格与交互
frontend/src/api/mmsOtbTarget.ts          ← 复用 axios 实例（baseURL /api）
frontend/src/utils/views.ts               ← 注册 '/otb/mms-target'
backend/app/routers/mms_otb_target.py     ← APIRouter /api/mms-otb-target
backend/app/services/mms_otb/engine.py    ← 权威公式引擎（无 IO、可单测）
backend/app/services/mms_otb/store.py     ← 文档持久化 + 审计 + 版本快照
backend/app/services/mms_otb/seed_data.json ← 从终版 HTML 抽取的权威种子
backend/sql/mms_otb_target.sql            ← 业务表
deploy/sql/bidb_mms_otb_target_menu.sql   ← 菜单与角色授权
backend/app/main.py                       ← include_router 一行注册
```

- 后端复用 `app.core.database.pool`（`MySQLPool`），库沿用 `settings.DB_NAME`。
- 认证复用 `app.core.auth.get_current_user`；`usercode` 作为操作人与权限键。
- 前端地址栏仍为 `#/page`，菜单路径 `/otb/mms-target` 必须与 `bidb.ops_menu.path`、`VIEW_MAP` 完全一致。
- 新模块**不修改** `backend/app/routers/otb.py`、`backend/app/services/otb/otb_service.py`。

---

## 4. 数据模型（append-only）

### 4.1 `mms_otb_plan` 编制主文档

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | BIGINT PK AUTO | 主键 |
| `fiscal_year` | INT | 2027 |
| `version_no` | INT | 草稿版本，每次编辑 +1 |
| `status` | VARCHAR(16) | `draft` / `published` |
| `doc_json` | LONGTEXT | 全量输入文档 JSON（门店目标、汇率、占比、三表手工值、第2种模型输入等） |
| `digest` | VARCHAR(64) | `doc_json` 的 SHA-256，用于快照去重 |
| `created_by` / `created_time` | VARCHAR / DATETIME | 创建留痕 |
| `updated_by` / `updated_time` | VARCHAR / DATETIME | 更新留痕 |

唯一键：`(fiscal_year, version_no, status)`。同一财年只保留一个 `draft` 文档；发布时把当前 `draft` 复制为 `published` 快照，不覆盖历史。

### 4.2 `mms_otb_cell_log` 单元格审计

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | BIGINT PK AUTO | 主键 |
| `plan_id` | BIGINT | 关联 `mms_otb_plan.id` |
| `sheet` | VARCHAR(32) | `store` / `fx` / `chain2` / `newBuy` / `oldBuy` / `model2` |
| `cell_key` | VARCHAR(128) | 如 `chain2.qRatio.3-2`、`model2.mix.57` |
| `old_value` / `new_value` | VARCHAR(255) | 变更前后值 |
| `operator` | VARCHAR(64) | `usercode` |
| `operated_at` | DATETIME | 操作时间 |

### 4.3 `mms_otb_owner` 品类负责人

`id` / `usercode` / `user_name` / `category` / `status` / `updated_by` / `updated_time`；唯一键 `(usercode, category)`。初始化数据来自原型 `OWNERS`（张敏、李静、王磊、陈晨、赵宇）。

### 4.4 `mms_otb_import_batch` 门店目标导入批次

`id` / `plan_id` / `bu` / `batch_no` / `file_name` / `row_count` / `total_amount` / `payload_json` / `imported_by` / `imported_at`。导入快照不可变，仅追加。

### 4.5 输入文档结构（`doc_json`）

```jsonc
{
  "fiscalYear": 2027,
  "storeTargets": [[300,300, ...], ...],   // 8 × 12，未税原币
  "fx": [{"c":"UAE","cur":"AED","rate":1,"tax":5,"m":[...]}, ...],
  "chain2": [{"n":"...","qVal":[q1,q2,q3,q4],"annual":...}],  // 占比派生自 qVal
  "chain3RatioQ": [[...],[...],...],      // 9 × 4，可编辑
  "qNewBuy": [[4],...], "qNewBuyDirty": [[4],...],
  "mNewBuy": [[12],...], "mOldBuy": [[12],...],
  "model2": {
    "rows": [[...], ...],                  // 119 × 25 原值
    "mix9": [[...], ...],
    "strategy3": [[...], ...],
    "ratio": [119],                        // 金额比例
    "coef": [119][4][3],                   // 按季 × 3 月
    "qty":  [119][4][3],                   // 按季 × 3 月
    "qShare": [119][4]                     // 采买占比（原型隐藏但保留内部派生）
  },
  "carry": {"cat":"3C Electronics","q":1}, // 表 C 带出来源
  "kpiUnit": "AED"                          // 仅前端展示态，可存可不存
}
```

> 种子文件 `seed_data.json` 由终版 HTML 注入探针后经无头浏览器导出，包含 `model2Rows`（119 × 25）、`mix9`（119）、`strategy3`（15）、`chain2`（9）、`fxBase`（3）、`stores`（8）、`owners`（5）等，避免人工转录误差。

---

## 5. 权威计算口径（后端唯一实现）

所有金额内部单位：**万元 · 含税 AED**；第2种模型单位：**AED**。四舍五入统一 `r1 = round(x*10)/10`，占比 `r2 = round(x*100)/100`。

### 5.1 Step 1 币种转换

```
月含税 AED(万元) = 原币月值 × 汇率 × (1 + 税率/100) / 10000
年度含税 AED     = Σ 12 个月
季度总值         = 该季 3 个月之和
```
汇率：UAE/AED 1.00（税 5%）、Bahrain/BHD 9.74（税 10%）、Oman/OMR 9.55（税 10%）。

### 5.2 Step 2 品类销售占比

- 唯一录入：`chain2[i].qVal[q]`（9 品类 × 4 季）。
- `该季 9 品类合计 = Σ qVal[*][q]`；占比 = `qVal[i][q] / 该季合计 × 100`，合计行恒为 100.00%。
- `月值[i][q*3+k] = qVal[i][q] × 该月 Step1 销售目标 / 该季三个月 Step1 销售目标之和`，第三个月吸收尾差。
- 年度销售目标 = 种子值 `annual`（原型口径说明为 Σ 季度，保留种子值以保证与截图一致）。

### 5.3 Step 3–5 三张采购表

```
新品比例 Qiq      = chain3RatioQ[i][q]           // 9×4，编辑
老品比例 Qiq      = 100 − 新品比例                // 派生只读
新品销售 Qiq      = r1(品类季销售 × 新品比例/100)
年度新品销售      = Σ 4 季新品销售
年度新品采购      = r1(年度新品销售 / 0.75 / 0.95)
Qn新品采购        = r1(年度新品采购 × 品类 Qn销售 / 品类年度销售)，Q4 吸收尾差
Qn老品采购        = r1(品类 Qn销售 − 新品销售)   // 不除系数
Qn总采购          = 新品采购 + 老品采购
月度值             = Qn 值 × 该月品类销售 / 该季品类三个月销售之和，末月配平
表 C 月度          = 表 A 月度 + 表 B 月度        // 只读
季度差异           = Qn采购总值 − 三个月手工值之和（正=缺分配，负=超分配）
```
表 A / B 的 12 个月手工值优先于派生值；表 A Qn 采购总值手工改写标记优先。

### 5.4 表 C 品类季度金额带出

```
carryAmt(cat, q) = chainBuy.rows[cat].qTotal[q-1] × 10000    // 万元 → AED
```
点击「带出表C金额」、表 C「分配」或切换季度时：`carry = {cat, q}`；`model2.base = carryAmt`；`factor = 1`。

### 5.5 第2种模型

- 三级结构：`TTL 总计 1 行` / `TTL 小类合计 32 行` / `价格点明细 86 行`。
- Strategy：明细行由规则表按「小类」自动带入（只读）；TTL 小类行可编辑；顶部 = 32 个小类之和（当前 96%）。
- OTB Mix：明细行可编辑；TTL 小类 = 其下明细 Mix% 之和（只读，随明细刷新）；顶部不展示。
- 采买金额：
  ```
  top        = base × factor
  明细 OTB   = top × (所属 TTL 小类 Strategy/100) × (该行 OTB Mix/100)
  TTL 小类   = Σ 其下明细
  TTL 总计   = Σ 32 个小类   // 可能 ≠ 表 C 总采买值；无 95.8% 归一化
  ```
- `Planned Buy Qty = 采买金额 / Planned Price`（吊牌价），TTL 小类汇总，顶部留空。
- `Depth SKU = Planned Buy Qty / Full Plan SKU`，仅明细行，TTL 行留空。
- 新品金额分配：
  ```
  分配总金额   = 该行 OTB × 金额比例/100        // 比例仅明细可编辑，TTL 留空
  月份分配金额 = 分配总金额 × 月份系数/100      // 3 列，按季独立，TTL 留空
  新品数量     = 手工 3 列                      // TTL 小类/总计 = 明细之和（只读）
  ```
- 月份映射：Q1→JAN/FEB/MAR、Q2→APR/MAY/JUN、Q3→JUL/AUG/SEP、Q4→OCT/NOV/DEC。
- 季度分配占比：仅内部派生使用（顶部按 OTB 金额加权），界面不展示。

### 5.6 胶囊

- ① 表 C 带出：`carryAmt`，来源文案 `表C带出 · {cat} · Q{q}`。
- ② TTL 小类汇总：第2种模型 TTL 总计 OTB。
- ③ 当前已分配额：86 个明细行「分配总金额」之和。
- ④ 剩余分配额：② − ③。
- 单位 AED 或万元（÷10000，保留 1 位），两组胶囊同步。

---

## 6. API 契约

统一前缀 `/api/mms-otb-target`，全部需要登录（`Depends(get_current_user)`）。响应直接返回业务对象（与工程现有风格一致，不额外包 `code/data`）。

| 方法 | 路径 | 请求 | 响应 | 说明 |
|---|---|---|---|---|
| GET | `/state` | `fiscalYear=2027` | `{meta, doc, derived, kpis, permissions, versionNo, status}` | 页面初始化；`derived` 由引擎实时计算 |
| POST | `/cell` | `{sheet, cellKey, value, fiscalYear?}` | `{ok, versionNo, derived, kpis}` | 单元格编辑；服务端校验字段权限、写审计、版本 +1、重算 |
| POST | `/allocate` | `{cat, q}` | `{ok, carry, derived, kpis}` | 权限校验后带出金额并定位 |
| POST | `/carry` | `{cat, q}` | `{ok, carry, derived, kpis}` | 「带出表C金额」按钮 |
| POST | `/reset` | `{}` | `{ok, derived, kpis}` | 恢复种子数据，生成新版本 |
| POST | `/store-targets/import` | `{bu, rows: [[12月],...]}` | `{ok, batchNo, derived}` | 门店目标按 BU 覆盖导入，写不可变批次 |
| GET | `/audit` | `limit=200` | `{items:[...]}` | 单元格变更审计 |
| GET | `/owners` | — | `{items:[{usercode,user_name,category}]}` | 负责人配置 |
| POST | `/owners` | `{items:[...]}` | `{ok}` | 保存负责人配置 |
| POST | `/publish` | `{}` | `{ok, versionNo}` | 生成 published 快照 |
| GET | `/export` | — | JSON 文件流 | 导出当前文档 |

`/cell` 的 `sheet` / `cellKey` 约定：

| sheet | cellKey 示例 | 可编辑 |
|---|---|---|
| `store` | `0-0`（门店索引-月索引） | 是（演示态） |
| `fx` | `1-rate`、`1-tax` | 是 |
| `chain2` | `3-qVal-2`（品类索引-季度索引） | 是 |
| `chain3RatioQ` | `4-2` | 是 |
| `newBuy` | `q-3-1` / `m-3-5` | 是 |
| `oldBuy` | `q-3-1` / `m-3-5` | 是 |
| `model2` | `mix-57` / `strategy-12` / `ratio-57` / `coef-57-2-1` / `qty-57-2-1` | 明细行是；TTL 行拒绝 |

**服务端必须拒绝**对只读字段（绿色派生、TTL 汇总、表 C、财务固定系数）的写入，返回 400 并在审计中记录拒绝原因。

---

## 7. 权限与审计

| 角色/来源 | 可编辑 | 只读 |
|---|---|---|
| 商品总监 | Step 2 品类销售占比 Q1–Q4（36 格） | 其余派生 |
| 品类经理 | 负责品类的表 A 新品比例、表 A/B 月度、第2种模型明细行 Mix / 金额比例 / 系数 / 数量 / SKU / TTL 小类 Strategy | 财务系数、导入值、TTL 汇总、表 C |
| 财务 | 参数中心维护售罄 0.75 / 折扣 0.95 | 页面全部只读引用 |
| 系统 | 门店目标导入、负责人配置、发布 | — |

- 表 C「分配」按钮：全年视图不渲染；季度视图仅 `usercode` 在 `mms_otb_owner` 中拥有该品类时可点；服务端 `/allocate` 二次校验。
- 每次 `/cell` 成功写入生成新草稿版本并写 `mms_otb_cell_log`；发布版本不可编辑。
- 第2种模型 TTL 行 `mix-*` / `ratio-*` / `coef-*` / `qty-*` 一律拒绝；`strategy-*` 在 TTL 小类行允许。

---

## 8. 前端页面规格

页面组件 `MmsOtbTarget.vue`，三个页签：

### 页签① 门店销售目标
- 表格 `#t1`：门店编号 / 名称 / 国家 / 区域 / 国家分组 / 1–12 月；黄色输入。
- KPI：门店数、年度销售目标合计、Q1 合计、Q3+Q4 合计。
- 按钮：「同步到演示口径」（使用 DEMO 月度值）、「还原截图值」。

### 页签② OTB TTL 推导
- 权威链路卡：四枚 Step KPI、固定系数只读卡、Step 1 汇率表、Step 2 占比表、表 A/B/C。
- Step 2 表头：父组「品类销售占比」→ Q1–Q4；季度金额列统一「汇总值」；季度过滤 5 按钮。
- 表 A/B/C 各自一条季度过滤条，三条状态同步；切季度同步第2种模型月份与带出金额。
- 权限卡：当前人员下拉、负责品类列表、设置负责品类。
- 表 C 季度视图显示「分配」按钮。

### 页签③ 品类规划
- 顺序：品类策略规则 → 只读当前品类提示 → 第2种模型。
- 第2种模型：四枚胶囊（带出胶囊首位）、过滤条（品类/大类/中类/小类/价格带、只看 TTL、英文分类显隐）、27 列主表。
- 主表表头分组：商品结构(4) / 策略与价格(3) / 采购占比目标(4) / 深度与贡献(1) / 新品金额分配(2) / 月份分配系数(3) / 月份分配金额(3) / 新品数量(3) / Full Plan SKU(3) / 开发需求(1) = 27 列。英文分类 4 列默认隐藏，展开后 31 列。
- 黄色：明细 Mix、金额比例、月份系数、新品数量、Full Plan SPU/SKC/SKU、TTL 小类 Strategy；灰底：TTL 汇总、派生列；白色：主数据。
- 顶部 TTL 总计行始终显示，不随过滤隐藏。

### 交互约定
- 单元格编辑调用 `/cell`，防抖 200ms；返回后整体替换 `derived` 与 `kpis`，本地不重复实现公式。
- 单位切换只改前端展示；胶囊数值由后端返回 AED 原值再换算。
- 页面所有文案与终版 HTML 保持一致，不引入新口径。

---

## 9. 数据库脚本与菜单

执行顺序：

1. `backend/sql/mms_otb_target.sql` — 建 4 张业务表。
2. `deploy/sql/bidb_mms_otb_target_menu.sql` — 幂等插入菜单：
   - 一级分组：`otb-mms-group` / `MMS 采买目标` / `MMS OTB Target`，`group_sort = 8`。
   - 二级菜单：`/otb/mms-target` / `MMS 2027 OTB 采买目标`，图标 `TrendCharts`。
   - 授权 `ADMIN` 角色；幂等条件 `NOT EXISTS (SELECT 1 ... WHERE menu_code='/otb/mms-target')`。
3. 服务首次启动调用 `store.ensure_seed()`：若 `mms_otb_plan` 无 draft 文档，则从 `seed_data.json` 初始化版本 1。

---

## 10. 验证与验收

| # | 验收项 | 判据 | 验证方式 |
|---|---|---|---|
| 1 | 门店目标导入 | 8 × 12 齐全，批次不可变 | 接口单测 + 页面断言 |
| 2 | Step 1 汇率 | BHD/OMR/AED 汇率税率可编辑，含税 AED 实时重算 | 引擎断言 |
| 3 | Step 2 占比 | 36 格可编辑；合计 100%；月值=季度×月权重；无月汇总/差异列 | 引擎 + DOM 断言 |
| 4 | 采买系数三表 | 新品比例 36 格可编辑；老品互补；总采购=新品+老品 | 引擎断言 |
| 5 | 三表拆 12 月 | 三个月之和=季度值；表 C=表 A+B；三条过滤同步 | 引擎 + DOM |
| 6 | 分配与权限 | 全年隐藏分配；季度仅负责人可点；服务端拒绝越权 | 接口断言 |
| 7 | 季度切换 | 切 Q2 → 月份 APR/MAY/JUN 且带出金额同步 | DOM 断言 |
| 8 | 第2种模型 | 119 行 / 27 列；TTL Mix 汇总只读；SKU 汇总只读；公式正确 | 引擎 + DOM |
| 9 | 权限留痕 | 只读字段拒绝写入；每次编辑生成版本与审计 | 接口断言 |
| 10 | XB 零影响 | 未修改既有 OTB router/service 与 XB 表 | Git diff 核查 |

验证命令：

```bash
python -m py_compile backend/app/routers/mms_otb_target.py backend/app/services/mms_otb/*.py
cd frontend && npm run build
python -m pytest backend/tests/test_mms_otb_engine.py -q
```

---

## 11. 交付文件清单

| 文件 | 作用 |
|---|---|
| `docs/MMS2027_OTB采买目标_系统开发文档.md` | 本文档 |
| `backend/app/services/mms_otb/seed_data.json` | 权威种子数据 |
| `backend/app/services/mms_otb/__init__.py` | 包声明 |
| `backend/app/services/mms_otb/engine.py` | 权威公式引擎 |
| `backend/app/services/mms_otb/store.py` | 文档持久化 / 审计 / 版本 |
| `backend/app/routers/mms_otb_target.py` | API 路由 |
| `backend/app/main.py` | router 注册（单行改动） |
| `backend/sql/mms_otb_target.sql` | 业务表 DDL |
| `deploy/sql/bidb_mms_otb_target_menu.sql` | 菜单与授权 |
| `frontend/src/api/mmsOtbTarget.ts` | 前端 API |
| `frontend/src/views/otb/MmsOtbTarget.vue` | 页面组件 |
| `frontend/src/utils/views.ts` | 页面注册（单行改动） |
| `backend/tests/test_mms_otb_engine.py` | 引擎单测 |

---

> 本文档与终版 HTML 同步维护。后续需求变更须先改原型与本文档，再改代码。
