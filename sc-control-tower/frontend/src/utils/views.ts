/**
 * 页面组件登记表。
 *
 * 改造后地址栏固定为 #/page，菜单切换不再走路由，因此需要一张「菜单路径 -> 页面组件」
 * 的映射表供 Home 内部渲染使用。键必须与数据库 bidb.ops_menu.path 完全一致。
 *
 * 未在表中登记的路径（例如数据库新增了菜单但前端还没做页面）会由 Home 显示「页面不存在」提示，
 * 而不是白屏。
 */
import HomeDashboard from '../views/dashboard/HomeDashboard.vue'
import ContainerList from '../views/container/ContainerList.vue'
import ContainerQuery from '../views/container/ContainerQuery.vue'
import AirTracking from '../views/container/AirTracking.vue'
import AirQuery from '../views/container/AirQuery.vue'
import Dashboard from '../views/dashboard/Dashboard.vue'
import OtbDashboard from '../views/otb/OtbDashboard.vue'
import OtbCategory from '../views/otb/OtbCategory.vue'
import OtbBrand from '../views/otb/OtbBrand.vue'
import OtbBrandCategory from '../views/otb/OtbBrandCategory.vue'
import OtbSalesCurve from '../views/otb/OtbSalesCurve.vue'
import OtbReplenishment from '../views/otb/OtbReplenishment.vue'
import OtbProductShipment from '../views/otb/OtbProductShipment.vue'
import BuDefinition from '../views/otb/BuDefinition.vue'
import BuBrandRelation from '../views/otb/BuBrandRelation.vue'
import OtbShop from '../views/otb/planning/OtbShop.vue'
import OtbCurrencyExchangeRate from '../views/otb/planning/OtbCurrencyExchangeRate.vue'
import OtbCountryTax from '../views/otb/planning/OtbCountryTax.vue'
import OtbBusinessFiscalYear from '../views/otb/planning/OtbBusinessFiscalYear.vue'
import OtbBrandSeason from '../views/otb/planning/OtbBrandSeason.vue'
import OtbCategoryOwner from '../views/otb/planning/OtbCategoryOwner.vue'
import OtbMerchandisePlan from '../views/otb/planning/OtbMerchandisePlan.vue'
import OtbParamSetting from '../views/otb/planning/OtbParamSetting.vue'
import OtbSalesTarget from '../views/otb/planning/OtbSalesTarget.vue'
import OtbSalesTargetQuery from '../views/otb/planning/OtbSalesTargetQuery.vue'
import OtbShopTarget from '../views/otb/planning/OtbShopTarget.vue'
import OtbShopSalesQuery from '../views/otb/planning/OtbShopSalesQuery.vue'
import OtbSalesTargetSplit from '../views/otb/planning/OtbSalesTargetSplit.vue'
import OtbPurchaseTargetSplit from '../views/otb/planning/OtbPurchaseTargetSplit.vue'
import OtbCategoryPlan from '../views/otb/planning/OtbCategoryPlan.vue'
import OtbCategoryPriceBand from '../views/otb/planning/OtbCategoryPriceBand.vue'
import SystemLoginLog from '../views/system/SystemLoginLog.vue'
import SystemOnlineUsers from '../views/system/SystemOnlineUsers.vue'
import SystemChangePassword from '../views/system/SystemChangePassword.vue'
import IssueMy from '../views/issue/IssueMy.vue'
import IssueMonitor from '../views/issue/IssueMonitor.vue'
import IssueAssigned from '../views/issue/IssueAssigned.vue'
import IssueRoles from '../views/issue/IssueRoles.vue'
import IssueCreatePage from '../views/issue/IssueCreatePage.vue'
import IssueDetailPage from '../views/issue/IssueDetailPage.vue'
import SystemPermission from '../views/system/SystemPermission.vue'
import SystemMenu from '../views/system/SystemMenu.vue'
import DataPermission from '../views/system/DataPermission.vue'
import PersonnelQuery from '../views/system/PersonnelQuery.vue'
import PositionQuery from '../views/system/PositionQuery.vue'
import AttachmentManager from '../views/system/AttachmentManager.vue'
import SystemOperationLog from '../views/system/SystemOperationLog.vue'
import SystemLogManage from '../views/system/SystemLogManage.vue'
import SystemAnnouncement from '../views/system/SystemAnnouncement.vue'
import SystemSettings from '../views/system/SystemSettings.vue'
import FeituoQueryLog from '../views/system/FeituoQueryLog.vue'
import OceanQueryLog from '../views/system/OceanQueryLog.vue'
import AirQueryLog from '../views/system/AirQueryLog.vue'
import NoticePublish from '../views/notice/NoticePublish.vue'
import NoticeManage from '../views/notice/NoticeManage.vue'
import NoticeList from '../views/notice/NoticeList.vue'
import ReportQuery from '../views/report/ReportQuery.vue'
import MasterShop from '../views/master/MasterShop.vue'
import MasterCategory from '../views/master/MasterCategory.vue'
import MasterBrand from '../views/master/MasterBrand.vue'
import MasterGoods from '../views/master/MasterGoods.vue'
import MasterPlace from '../views/master/MasterPlace.vue'
import MasterVender from '../views/master/MasterVender.vue'
import MasterGoodsShop from '../views/master/MasterGoodsShop.vue'
import PurchaseOrderQuery from '../views/order/PurchaseOrderQuery.vue'
import DeliveryCheck from '../views/order/DeliveryCheck.vue'
import RationDiff from '../views/order/RationDiff.vue'
// 仓库计效（物流绩效）
import WhPositionGrade from '../views/whperf/PositionGrade.vue'
import WhPositionCoefficient from '../views/whperf/PositionCoefficient.vue'
import WhBuWarehouse from '../views/whperf/BuWarehouse.vue'
import WhEmployeeGrade from '../views/whperf/EmployeeGrade.vue'
import WhTeam from '../views/whperf/Team.vue'
import WhMonthPool from '../views/whperf/MonthPool.vue'
import WhAttendance from '../views/whperf/Attendance.vue'
import WhWorkload from '../views/whperf/Workload.vue'
import WhPayrollCalc from '../views/whperf/PayrollCalc.vue'
import WhPending from '../views/whperf/WhperfPending.vue'

/** 首页路径常量（多处复用，避免散落字符串）；同时决定登录后地址栏固定值 #/page */
export const HOME_PATH = '/page'

/** 菜单路径 -> 页面组件 */
export const VIEW_MAP: Record<string, any> = {
  [HOME_PATH]: HomeDashboard,

  // 物流跟踪（原集装箱）
  '/container/list': ContainerList,
  '/container/air-list': AirTracking,
  '/container/query': ContainerQuery,
  '/container/air-query': AirQuery,
  '/container/dashboard': Dashboard,

  // OTB
  '/otb/dashboard': OtbDashboard,
  '/otb/category': OtbCategory,
  '/otb/brand': OtbBrand,
  '/otb/brand-category': OtbBrandCategory,
  '/otb/sales-curve': OtbSalesCurve,
  '/otb/replenishment': OtbReplenishment,
  '/otb/product-shipment': OtbProductShipment,

  // OTB 编制 · 基础设定
  '/otb/otb_shop': OtbShop,
  '/otb/otb_currencyExchangeRate': OtbCurrencyExchangeRate,
  '/otb/otb_country_tax': OtbCountryTax,
  '/otb/otb_business_fiscal_year': OtbBusinessFiscalYear,
  '/otb/otb_brand_season': OtbBrandSeason,
  '/otb/otb_category_owner': OtbCategoryOwner,
  '/otb/otb_merchandise_plan': OtbMerchandisePlan,
  '/otb/otb_category_price_band': OtbCategoryPriceBand,
  '/otb/otb_param_setting': OtbParamSetting,

  // OTB 编制 · 目标编制
  '/otb/otb_sales_target': OtbSalesTarget,
  '/otb/otb_sales_target_query': OtbSalesTargetQuery,
  '/otb/otb_shop_target': OtbShopTarget,
  '/otb/otb_shop_sales_query': OtbShopSalesQuery,

  // OTB 编制 · 分解产出
  '/otb/otb_sales_target_split': OtbSalesTargetSplit,
  '/otb/otb_purchase_target_split': OtbPurchaseTargetSplit,

  // OTB 编制 · 品类规划
  '/otb/otb_category_plan': OtbCategoryPlan,

  // BU
  '/bu/definition': BuDefinition,
  '/bu/brand': BuBrandRelation,

  // 订货单
  '/order/purchase-query': PurchaseOrderQuery,
  '/order/delivery-check': DeliveryCheck,
  '/order/ration-diff': RationDiff,

  // 主数据（全部只读）
  '/master/shop': MasterShop,
  '/master/category': MasterCategory,
  '/master/brand': MasterBrand,
  '/master/goods': MasterGoods,
  '/master/place': MasterPlace,
  '/master/vender': MasterVender,
  '/master/goods-shop': MasterGoodsShop,

  // 库存（由报表迁出）
  '/inventory/inventory': ReportQuery,
  '/inventory/in-transit': ReportQuery,
  '/inventory/inventory-ledger': ReportQuery,
  '/inventory/slow-moving': ReportQuery,
  '/inventory/category-inventory': ReportQuery,

  // 报表
  '/report/purchase-order': ReportQuery,
  '/report/container-acceptance': ReportQuery,
  '/report/shipping-notice': ReportQuery,
  '/report/delivery-note': ReportQuery,
  '/report/return-notice': ReportQuery,
  '/report/return-tracking': ReportQuery,
  '/report/product-tracking': ReportQuery,

  // 报障工单
  '/issue/my': IssueMy,
  '/issue/monitor': IssueMonitor,
  '/issue/assigned': IssueAssigned,
  '/issue/roles': IssueRoles,
  '/issue/create': IssueCreatePage,

  // 通知公告
  '/notice/publish': NoticePublish,
  '/notice/manage': NoticeManage,
  '/notice/list': NoticeList,

  // 系统
  '/system/login-log': SystemLoginLog,
  '/system/online-users': SystemOnlineUsers,
  '/system/operation-log': SystemOperationLog,
  '/system/log-manage': SystemLogManage,
  '/system/announcement': SystemAnnouncement,
  '/system/settings': SystemSettings,
  '/system/change-password': SystemChangePassword,
  '/system/permission': SystemPermission,
  '/system/menu-config': SystemMenu,
  '/system/data-permission': DataPermission,
  '/system/personnel': PersonnelQuery,
  '/system/positions': PositionQuery,
  '/system/attachments': AttachmentManager,
  // 飞驼查询日志：已拆分为海运 / 空运两个日志页（旧单一菜单已停用，路径仍指向海运日志以兼容）
  '/system/ocean-query-log': OceanQueryLog,
  '/system/air-query-log': AirQueryLog,
  '/system/feituo-query-log': FeituoQueryLog,

  // 仓库计效（物流绩效）
  '/whperf/position-grade': WhPositionGrade,
  '/whperf/position-coefficient': WhPositionCoefficient,
  '/whperf/bu-warehouse': WhBuWarehouse,
  '/whperf/employee-grade': WhEmployeeGrade,
  '/whperf/team': WhTeam,
  '/whperf/month-pool': WhMonthPool,
  '/whperf/attendance': WhAttendance,
  '/whperf/workload': WhWorkload,
  '/whperf/payroll-calc': WhPayrollCalc,
  '/whperf/payroll-confirm': WhPending,
  '/whperf/payroll-detail': WhPending,
  '/whperf/summary': WhPending,
  '/whperf/audit': WhPending,
}

/**
 * 按路径取页面组件。
 * 支持「列表 + 详情」这类带参数的内部页面：/issue/detail/:id
 */
export function resolveView(path: string) {
  if (!path) return null
  if (VIEW_MAP[path]) return VIEW_MAP[path]
  // 详情类页面：/issue/detail/123 归到 /issue/detail/:id
  const segments = path.split('/').filter(Boolean)
  if (segments.length >= 3) {
    const prefix = '/' + segments.slice(0, 2).join('/') + '/:id'
    if (VIEW_MAP[prefix]) return VIEW_MAP[prefix]
  }
  return null
}

/** 详情页的参数名映射：取出路径里的 id */
export function viewParams(path: string): Record<string, string> {
  const segments = path.split('/').filter(Boolean)
  if (segments.length >= 3) return { id: segments[2] }
  return {}
}
