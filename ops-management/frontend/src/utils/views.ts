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
import Dashboard from '../views/dashboard/Dashboard.vue'
import PerformanceCoefficient from '../views/performance/PerformanceCoefficient.vue'
import PerformanceEmployee from '../views/performance/PerformanceEmployee.vue'
import OtbDashboard from '../views/otb/OtbDashboard.vue'
import OtbCategory from '../views/otb/OtbCategory.vue'
import OtbBrand from '../views/otb/OtbBrand.vue'
import OtbBrandCategory from '../views/otb/OtbBrandCategory.vue'
import OtbSalesCurve from '../views/otb/OtbSalesCurve.vue'
import OtbReplenishment from '../views/otb/OtbReplenishment.vue'
import BuDefinition from '../views/otb/BuDefinition.vue'
import BuBrandRelation from '../views/otb/BuBrandRelation.vue'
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
import SystemOperationLog from '../views/system/SystemOperationLog.vue'
import SystemLogManage from '../views/system/SystemLogManage.vue'
import SystemAnnouncement from '../views/system/SystemAnnouncement.vue'
import SystemApiManage from '../views/system/SystemApiManage.vue'
import SystemSettings from '../views/system/SystemSettings.vue'
import NoticePublish from '../views/notice/NoticePublish.vue'
import NoticeManage from '../views/notice/NoticeManage.vue'
import NoticeList from '../views/notice/NoticeList.vue'
import ReportQuery from '../views/report/ReportQuery.vue'
import MasterShop from '../views/master/MasterShop.vue'
import MasterCategory from '../views/master/MasterCategory.vue'
import MasterBrand from '../views/master/MasterBrand.vue'
import MasterGoods from '../views/master/MasterGoods.vue'
import MasterPlace from '../views/master/MasterPlace.vue'
import PurchaseOrderQuery from '../views/order/PurchaseOrderQuery.vue'

/** 首页路径常量（多处复用，避免散落字符串）；同时决定登录后地址栏固定值 #/page */
export const HOME_PATH = '/page'

/** 菜单路径 -> 页面组件 */
export const VIEW_MAP: Record<string, any> = {
  [HOME_PATH]: HomeDashboard,

  // 集装箱
  '/container/list': ContainerList,
  '/container/dashboard': Dashboard,

  // 绩效
  '/performance/coefficients': PerformanceCoefficient,
  '/performance/employee': PerformanceEmployee,

  // OTB
  '/otb/dashboard': OtbDashboard,
  '/otb/category': OtbCategory,
  '/otb/brand': OtbBrand,
  '/otb/brand-category': OtbBrandCategory,
  '/otb/sales-curve': OtbSalesCurve,
  '/otb/replenishment': OtbReplenishment,

  // BU
  '/bu/definition': BuDefinition,
  '/bu/brand': BuBrandRelation,

  // 订货单
  '/order/purchase-query': PurchaseOrderQuery,

  // 主数据（全部只读）
  '/master/shop': MasterShop,
  '/master/category': MasterCategory,
  '/master/brand': MasterBrand,
  '/master/goods': MasterGoods,
  '/master/place': MasterPlace,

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
  '/system/api-manage': SystemApiManage,
  '/system/settings': SystemSettings,
  '/system/change-password': SystemChangePassword,
  '/system/permission': SystemPermission,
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
