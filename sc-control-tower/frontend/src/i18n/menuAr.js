// 菜单导航 · 阿拉伯语名称映射（menu_code / group_code -> 阿语）
// 说明：
//  - 后端菜单表仅提供 menu_name（中文）与 menu_name_en（英文），无阿语字段；
//  - 前端以 menu_code（= Home.vue 中 m.code）与 group_code 为键补全阿语；
//  - 键必须用 menu_code（不等同 path：如 nmg-basic / nmg-apply / nmg-warehouse / nmg-dashboard / /home）；
//  - 已按当前中文菜单全量对齐（2026-12-17），未收录者回退英文，不报错、不空白。

// 分组名（group_code -> 阿语）
export const MENU_GROUP_AR = {
  'home': 'الرئيسية',
  'master-group': 'البيانات الرئيسية',
  'otb-basic-group': 'الإعدادات الأساسية',
  'otb-merchandise-group': 'تخطيط البضائع',
  'otb-target-group': 'تحديد الأهداف',
  'otb-split-group': 'تقسيم الأهداف',
  'otb-group': 'إعادة التوريد',
  'order-group': 'إدارة الطلبات',
  'container-group': 'تتبع الخدمات اللوجستية',
  'inventory-group': 'إدارة المخزون',
  'report-group': 'إدارة التقارير',
  'nmg-group': 'إدارة المواد',
  'issue-group': 'الإبلاغ عن الأعطال',
  'notice-group': 'الإشعارات',
  'system-group': 'إدارة النظام',
}

// 菜单名（menu_code -> 阿语）
export const MENU_ITEM_AR = {
  // ---- 主数据 master-group ----
  '/master/shop': 'بيانات المؤسسة',
  '/master/category': 'بيانات الفئات',
  '/master/brand': 'بيانات العلامات التجارية',
  '/master/goods': 'بيانات الأصناف',
  '/master/place': 'بيانات مواقع التخزين',
  '/master/vender': 'استعلام بيانات الموردين',
  '/master/goods-shop': 'علاقة التوريد',
  // ---- 基本设定 otb-basic-group ----
  '/bu/definition': 'تعريف وحدات الأعمال (BU)',
  '/otb/otb_business_fiscal_year': 'السنة المالية للأعمال',
  '/bu/brand': 'علاقة وحدة الأعمال بالعلامة',
  '/otb/brand-category': 'علاقة العلامة بالفئة',
  '/otb/otb_category_owner': 'مسؤولو الفئات',
  '/otb/otb_shop': 'متاجر OTB',
  '/otb/otb_currencyExchangeRate': 'تحويل العملات',
  '/otb/otb_country_tax': 'معدل الضريبة حسب الدولة',
  '/otb/sales-curve': 'منحنى المبيعات الشهري',
  '/otb/category': 'مزيج مبيعات الفئة',
  // ---- 商品企划 otb-merchandise-group ----
  '/otb/otb_brand_season': 'موسم العلامة التجارية',
  '/otb/otb_category_price_band': 'إعداد نطاق الأسعار',
  '/otb/otb_merchandise_plan': 'نطاق الأسعار الفصلي',
  '/otb/otb_param_setting': 'صيانة المعاملات',
  // ---- 目标制定 otb-target-group ----
  '/otb/otb_shop_target': 'هدف مبيعات المتجر',
  '/otb/otb_shop_sales_query': 'استعلام مبيعات المتجر',
  '/otb/otb_sales_target': 'إعداد هدف المبيعات',
  '/otb/otb_sales_target_query': 'استعلام هدف المبيعات',
  '/otb/brand': 'هدف مبيعات الفئة XB',
  // ---- 目标分解 otb-split-group ----
  '/otb/otb_sales_target_split': 'تقسيم المبيعات',
  '/otb/otb_purchase_target_split': 'تقسيم الشراء',
  '/otb/otb_category_plan': 'قواعد الفئات',
  // ---- 商品补货 otb-group ----
  '/otb/dashboard': 'لوحة OTB',
  '/otb/replenishment': 'طلب وتوريد الأصناف',
  '/otb/product-shipment': 'شحن البضائع',
  // ---- 订单管理 order-group ----
  '/order/purchase-query': 'استعلام أوامر الشراء',
  '/order/delivery-check': 'فحص التوزيع',
  '/order/ration-diff': 'استعلام فروقات التوزيع',
  // ---- 物流跟踪 container-group ----
  '/container/list': 'تتبع الحاويات',
  '/container/air-list': 'تتبع بوليصة الشحن الجوي',
  '/container/dashboard': 'لوحة الحاويات',
  '/container/query': 'استعلام الحاويات',
  '/container/air-query': 'استعلام بوليصة الشحن الجوي',
  // ---- 库存管理 inventory-group ----
  '/inventory/inventory': 'استعلام المخزون',
  '/inventory/in-transit': 'مخزون قيد النقل',
  '/inventory/inventory-ledger': 'دفتر المخزون',
  '/inventory/slow-moving': 'المخزون الراكد',
  '/inventory/category-inventory': 'مخزون الفئات',
  // ---- 报表管理 report-group ----
  '/report/purchase-order': 'استعلام إشعار أوامر الشراء',
  '/report/container-acceptance': 'فحص استلام الحاويات',
  '/report/shipping-notice': 'استعلام إشعار الشحن',
  '/report/delivery-note': 'استعلام أمر التوزيع',
  '/report/return-notice': 'استعلام إشعار الإرجاع',
  '/report/return-tracking': 'تتبع الإشعار الإرجاعي',
  '/report/product-tracking': 'استعلام تتبع الأصناف',
  // ---- 物料管理 nmg-group ----
  'nmg-basic': 'الإعدادات الأساسية',
  '/nonmerch/category': 'تصنيف المواد',
  '/nonmerch/deposit': 'طلب إيداع المواد',
  '/nonmerch/receive': 'فحص الاستلام',
  '/nonmerch/dashboard': 'لوحة غير البضائع',
  'nmg-apply': 'إنجاز المعاملات',
  '/nonmerch/item': 'بيانات المواد الرئيسية',
  '/nonmerch/issue': 'طلب صرف المواد',
  '/nonmerch/pallet': 'ربط المنصات',
  'nmg-warehouse': 'المستودعات والمخزون',
  '/nonmerch/label': 'التصنيف والملصقات',
  '/nonmerch/scrap': 'طلب إتلاف المواد',
  '/nonmerch/putaway': 'عملية الرفع',
  'nmg-dashboard': 'لوحة الإدارة',
  '/nonmerch/settings': 'إعداد المعاملات',
  '/nonmerch/my': 'طلباتي',
  '/nonmerch/outbound': 'انتقاء الصادر',
  '/nonmerch/task': 'إسناد المهام',
  '/nonmerch/stock': 'سجل المخزون',
  '/nonmerch/task-track': 'تتبع المهام',
  '/nonmerch/store-stock': 'المخزون في المتجر',
  '/nonmerch/handover': 'تسليم الناقل',
  '/nonmerch/scrap-approve': 'اعتماد الإتلاف وتنفيذه',
  '/nonmerch/install': 'التركيب والاستلام',
  '/nonmerch/review': 'الصلاحية والمراجعة',
  // ---- 系统报障 issue-group ----
  '/issue/my': 'بلاغاتي',
  '/issue/assigned': 'المسندة إليّ',
  '/issue/monitor': 'منصة مراقبة تقنية المعلومات',
  '/issue/roles': 'إعداد الأدوار',
  // ---- 通知公告 notice-group ----
  '/notice/publish': 'نشر إشعار',
  '/notice/manage': 'إدارة الإشعارات',
  '/notice/list': 'قائمة الإشعارات',
  // ---- 系统管理 system-group ----
  'system-log-folder': 'إدارة السجلات',
  'system-perm-folder': 'إدارة الصلاحيات',
  '/system/login-log': 'سجل تسجيل الدخول',
  '/system/online-users': 'المستخدمون المتصلون',
  '/system/change-password': 'تغيير كلمة المرور',
  '/system/permission': 'إعداد الصلاحيات',
  '/system/data-permission': 'صلاحيات البيانات',
  '/system/menu-config': 'إعداد القوائم',
  '/system/ocean-query-log': 'سجل استعلام الشحن البحري',
  '/system/air-query-log': 'سجل استعلام الشحن الجوي',
  '/system/personnel': 'استعلام الموظفين',
  '/system/attachments': 'إدارة المرفقات',
  '/system/announcement': 'إدارة الإعلانات',
  '/system/feituo-query-log': 'سجل استعلام Freightower',

  // ---- 首页（home 组，导航隐藏，仅兜底）----
  '/home': 'الرئيسية',
  '/page': 'الرئيسية',
}
