/**
 * 配送差异单查询（特殊） API
 * 按单据号 / 相关单号 / 门店号查询入库为 0 的配送差异；标记 / 取消标记已处理
 */
import api from './index'

const BASE = '/ration-diff'

export interface RationDiffQuery {
  sheetid?: string
  refsheetid?: string
  inshopid?: string
  only_unprocessed?: boolean
  page?: number
  page_size?: number
}

export const rationDiffApi = {
  /** 分页查询入库数量为 0 的配送差异 */
  query: (params: RationDiffQuery) => api.get(`${BASE}/query`, { params }),
  /** 标记（processed=true）或取消标记（false）给定单据号 */
  mark: (sheetids: string[], processed: boolean) =>
    api.post(`${BASE}/mark`, { sheetids, processed }),
}

export default rationDiffApi
