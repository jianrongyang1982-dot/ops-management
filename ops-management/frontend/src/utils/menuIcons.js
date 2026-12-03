import {
  Box, DataBoard, TrendCharts, Setting, User, Connection, OfficeBuilding,
  Grid, Shop, ShoppingCart, Bell, Document, Tools, Lock, House, Star,
  Location, Folder, PriceTag, Goods, Tickets, Search, Timer, Van,
  RefreshLeft, Guide,
} from '@element-plus/icons-vue'

// 数据库 menu.icon -> Element Plus 图标组件
// 未在此登记的图标会回退成 Document，新增菜单时记得同步这里
// 注意：Element Plus 没有 Truck 图标，货车统一用 Van
export const MENU_ICONS = {
  Box, DataBoard, TrendCharts, Setting, User, Connection, OfficeBuilding,
  Grid, Shop, ShoppingCart, Bell, Document, Tools, Lock, House, Star,
  Location, Folder, PriceTag, Goods, Tickets, Search, Timer, Van,
  RefreshLeft, Guide,
}

export function menuIcon(name) {
  return MENU_ICONS[name] || Document
}
