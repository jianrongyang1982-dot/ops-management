// OTB 菜单导航 · 阿拉伯语名称映射
// 说明：
//  - 后端菜单表仅提供 menu_name（中文）与 menu_name_en（英文），无阿语字段；
//  - 为免数据库结构变更，这里以 menu_code（= path）与 group_code 为键在前端补全阿语名称；
//  - 未收录的菜单在阿语下回退英文（name_en），不报错、不空白。
// 键与 deploy/sql/bidb_otb_planning_menu.sql、bidb_mms_otb_target_menu.sql、bidb_menu_permission.sql 保持一致。

// 分组名（group_code -> 阿语）
export const MENU_GROUP_AR = {
  'otb-basic-group': 'الإعدادات الأساسية',
  'otb-target-group': 'تحديد الأهداف',
  'otb-split-group': 'تقسيم الأهداف',
  'otb-group': 'OTB وإعادة التوريد',
  'container-group': 'تتبع الخدمات اللوجستية',
  'system-group': 'إدارة النظام',
}

// 菜单名（menu_code = path -> 阿语）
export const MENU_ITEM_AR = {
  // ---- 基本设定 otb-basic-group ----
  '/otb/otb_business_fiscal_year': 'السنة المالية للأعمال',
  '/bu/definition': 'تعريف BU',
  '/bu/brand': 'علاقة BU بالعلامة',
  '/otb/brand-category': 'علاقة العلامة بالفئة',
  '/otb/otb_category_owner': 'مسؤول الفئة',
  '/otb/otb_shop': 'متجر OTB',
  '/otb/otb_currencyExchangeRate': 'تحويل العملات',
  '/otb/otb_country_tax': 'معدل الضريبة حسب الدولة',
  '/otb/otb_merchandise_plan': 'تخطيط البضائع',
  '/otb/sales-curve': 'منحنى المبيعات الشهري',
  '/otb/otb_param_setting': 'إعدادات معاملات OTB',

  // ---- 目标制定 otb-target-group ----
  '/otb/otb_shop_target': 'هدف مبيعات المتجر',
  '/otb/otb_sales_target': 'إعداد هدف المبيعات',
  '/otb/otb_sales_target_query': 'استعلام هدف المبيعات',

  // ---- 目标分解 otb-split-group ----
  '/otb/otb_sales_target_split': 'تقسيم المبيعات',
  '/otb/otb_purchase_target_split': 'تقسيم الشراء',
  '/otb/otb_category_plan': 'تقسيم الفئات',

  // ---- OTB 与商品补货 otb-group ----
  '/otb/dashboard': 'لوحة OTB',
  '/otb/category': 'مزيج مبيعات الفئة',
  '/otb/brand': 'ملخص العلامة التجارية',
  '/otb/replenishment': 'توريد الأصناف',
  '/otb/mms-target': 'هدف شراء MMS 2027 OTB',

  // ---- 物流跟踪 container-group ----
  '/container/list': 'تتبع الحاويات',
  '/container/air-list': 'تتبع الشحن الجوي',
  '/container/dashboard': 'لوحة الحاويات',
  '/container/query': 'استعلام الحاويات',
  '/container/air-query': 'استعلام بوليصة الشحن الجوي',

  // ---- 系统管理 system-group ----
  '/system/permission': 'تكوين صلاحيات القوائم',
  '/system/data-permission': 'إدارة صلاحيات البيانات',
  '/system/personnel': 'استعلام الموظفين',
  '/system/positions': 'استعلام الوظائف',
  '/system/ocean-query-log': 'سجل استعلام الشحن البحري',
  '/system/air-query-log': 'سجل استعلام الشحن الجوي',
}
