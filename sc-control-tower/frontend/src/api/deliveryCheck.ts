/**
 * 配送检查 API
 * 机构列表 / 存货地列表 / 导入订单明细 / 按机构+存货地带出可用库存
 */
import api from './index'

const BASE = '/delivery-check'

export const deliveryCheckApi = {
  /** 机构列表（keyword 模糊搜索，配送中心优先） */
  shops: (keyword = '') => api.get(`${BASE}/shops`, { params: { keyword } }),
  /** 指定机构下的存货地列表 */
  places: (shopid: string) => api.get(`${BASE}/places`, { params: { shopid } }),
  /** 导入订单明细 Excel，返回解析后的明细项 */
  importExcel: (file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    return api.post(`${BASE}/import`, fd)
  },
  /** 按机构 + 存货地 + 明细检查可用库存 */
  check: (shopid: string, placeid: string, items: { code: string; qty: number }[]) =>
    api.post(`${BASE}/check`, { shopid, placeid, items }),
}
