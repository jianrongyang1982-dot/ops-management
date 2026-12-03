import { createRouter, createWebHistory } from 'vue-router'
import Login from '../views/auth/Login.vue'
import Home from '../views/layout/Home.vue'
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

const routes = [
  { path: '/login', name: 'Login', component: Login },
  // 旧地址重定向，保证已有收藏夹/链接继续可用
  { path: '/container', redirect: '/container/list' },
  { path: '/dashboard', redirect: '/container/dashboard' },
  {
    path: '/',
    name: 'Home',
    component: Home,
    children: [
      { path: '', redirect: '/home' },
      { path: 'home', name: 'HomeDashboard', component: HomeDashboard },
      { path: 'container/list', name: 'Container', component: ContainerList },
      { path: 'container/dashboard', name: 'Dashboard', component: Dashboard },
      { path: 'performance/coefficients', name: 'PerformanceCoefficient', component: PerformanceCoefficient },
      { path: 'performance/employee', name: 'PerformanceEmployee', component: PerformanceEmployee },
      { path: 'otb/dashboard', name: 'OtbDashboard', component: OtbDashboard },
      { path: 'otb/category', name: 'OtbCategory', component: OtbCategory },
      { path: 'otb/brand', name: 'OtbBrand', component: OtbBrand },
      { path: 'otb/brand-category', name: 'OtbBrandCategory', component: OtbBrandCategory },
      { path: 'otb/sales-curve', name: 'OtbSalesCurve', component: OtbSalesCurve },
      { path: 'otb/replenishment', name: 'OtbReplenishment', component: OtbReplenishment },
      { path: 'bu/definition', name: 'BuDefinition', component: BuDefinition },
      { path: 'bu/brand', name: 'BuBrandRelation', component: BuBrandRelation },
      { path: 'system/login-log', name: 'SystemLoginLog', component: SystemLoginLog },
      { path: 'system/online-users', name: 'SystemOnlineUsers', component: SystemOnlineUsers },
      { path: 'system/operation-log', name: 'SystemOperationLog', component: SystemOperationLog },
      { path: 'system/log-manage', name: 'SystemLogManage', component: SystemLogManage },
      { path: 'system/announcement', name: 'SystemAnnouncement', component: SystemAnnouncement },
      { path: 'system/api-manage', name: 'SystemApiManage', component: SystemApiManage },
      { path: 'system/settings', name: 'SystemSettings', component: SystemSettings },
      { path: 'system/change-password', name: 'SystemChangePassword', component: SystemChangePassword },
      { path: 'issue/my', name: 'IssueMy', component: IssueMy },
      { path: 'issue/monitor', name: 'IssueMonitor', component: IssueMonitor },
      { path: 'issue/assigned', name: 'IssueAssigned', component: IssueAssigned },
      { path: 'issue/roles', name: 'IssueRoles', component: IssueRoles },
      { path: 'issue/create', name: 'IssueCreate', component: IssueCreatePage },
      { path: 'issue/detail/:id', name: 'IssueDetail', component: IssueDetailPage },
      { path: 'system/permission', name: 'SystemPermission', component: SystemPermission },
      { path: 'notice/publish', name: 'NoticePublish', component: NoticePublish },
      { path: 'notice/manage', name: 'NoticeManage', component: NoticeManage },
      { path: 'notice/list', name: 'NoticeList', component: NoticeList },
      // 主数据模块：全部只读，严禁修改与删除
      { path: 'master/shop', name: 'MasterShop', component: MasterShop },
      { path: 'master/category', name: 'MasterCategory', component: MasterCategory },
      { path: 'master/brand', name: 'MasterBrand', component: MasterBrand },
      { path: 'master/goods', name: 'MasterGoods', component: MasterGoods },
      { path: 'master/place', name: 'MasterPlace', component: MasterPlace },
      { path: 'order/purchase-query', name: 'PurchaseOrderQuery', component: PurchaseOrderQuery },
      // 报表模块：统一使用配置驱动的通用查询组件
      // 库存相关 5 个报表已迁至 inventory 模块（见下方 inventory/*），这里保留旧地址重定向
      { path: 'report/inventory', redirect: '/inventory/inventory' },
      { path: 'report/in-transit', redirect: '/inventory/in-transit' },
      { path: 'report/inventory-ledger', redirect: '/inventory/inventory-ledger' },
      { path: 'report/slow-moving', redirect: '/inventory/slow-moving' },
      { path: 'report/category-inventory', redirect: '/inventory/category-inventory' },
      { path: 'report/purchase-order', name: 'ReportPurchaseOrder', component: ReportQuery },
      { path: 'report/container-acceptance', name: 'ReportContainerAcceptance', component: ReportQuery },
      { path: 'report/shipping-notice', name: 'ReportShippingNotice', component: ReportQuery },
      { path: 'report/delivery-note', name: 'ReportDeliveryNote', component: ReportQuery },
      { path: 'report/return-notice', name: 'ReportReturnNotice', component: ReportQuery },
      { path: 'report/return-tracking', name: 'ReportReturnTracking', component: ReportQuery },
      { path: 'report/product-tracking', name: 'ReportProductTracking', component: ReportQuery },
      // 库存模块：由报表模块迁出，代码统一用通用查询组件
      // 注意：ReportQuery 用「路径第二段」推断报表编码，因此第二段必须等于报表 code
      { path: 'inventory/inventory', name: 'InventoryQuery', component: ReportQuery },
      { path: 'inventory/in-transit', name: 'InventoryInTransit', component: ReportQuery },
      { path: 'inventory/inventory-ledger', name: 'InventoryLedger', component: ReportQuery },
      { path: 'inventory/slow-moving', name: 'InventorySlowMoving', component: ReportQuery },
      { path: 'inventory/category-inventory', name: 'InventoryCategoryInventory', component: ReportQuery },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  if (to.path !== '/login' && !token) {
    next('/login')
  } else if (to.path === '/login' && token) {
    next('/')
  } else {
    next()
  }
})

export default router
