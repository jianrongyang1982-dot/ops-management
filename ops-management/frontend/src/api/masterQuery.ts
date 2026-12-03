import api from './index'

/**
 * 主数据统一查询封装。
 *
 * 对齐集团中台 privatePara/search 的请求格式：
 *   POST /api/master-data/{entity}/query
 *   body: { pageNo, pageSize, condition: [{ field, operation, value }] }
 *
 * 后端返回：
 *   { returncode: "0", data: { pageNo, pageSize, pageCount, total, pageData, columns } }
 *
 * operation 约定：
 *   eq     关键词/等值（后端对 keyword、code_kw、name_kw、barcode_kw 等参数名走原有模糊/精确逻辑）
 *   like   对真实表字段做 LIKE %value%
 *   exact  对真实表字段做 = value
 *   in     对真实表字段做 IN (value[])
 *   tree   类别/树节点，值为节点 id（后端按 headcatidlist 等规则展开子孙）
 */
export type ConditionOp = 'eq' | 'like' | 'exact' | 'in' | 'tree'

export interface Condition {
  field: string
  operation: ConditionOp
  value: unknown
}

/** 收集条件：空值自动跳过，避免后端把空串当条件 */
export class ConditionBuilder {
  private items: Condition[] = []

  add(field: string, operation: ConditionOp, value: unknown): this {
    if (value === null || value === undefined) return this
    if (typeof value === 'string' && !value.trim()) return this
    if (Array.isArray(value) && !value.length) return this
    this.items.push({ field, operation, value })
    return this
  }

  /** 前端筛选项对象 -> 逐个字段 exact；值形如 "brandid:1001" 或直接值 */
  addFilters(filters: Record<string, string | undefined | null>): this {
    Object.keys(filters || {}).forEach((k) => this.add(k, 'exact', filters[k]))
    return this
  }

  build(): Condition[] {
    return this.items
  }
}

export interface MasterPageResult<T = any> {
  pageNo: number
  pageSize: number
  pageCount: number
  total: number
  pageData: T[]
  columns: any[]
  error?: string
}

/**
 * 发起主数据分页查询。
 * 后端 returncode != "0" 时抛出异常，交由页面 catch 清空表格。
 */
export async function queryMaster(
  entity: string,
  pageNo: number,
  pageSize: number,
  condition: Condition[] = [],
): Promise<MasterPageResult> {
  const res: any = await api.post(`/master-data/${entity}/query`, {
    pageNo,
    pageSize,
    condition,
  })
  if (!res || res.returncode !== '0') {
    throw new Error(res?.error || `主数据查询失败: ${entity}`)
  }
  const data = res.data || {}
  return {
    pageNo: data.pageNo ?? pageNo,
    pageSize: data.pageSize ?? pageSize,
    pageCount: data.pageCount ?? 0,
    total: data.total ?? 0,
    pageData: data.pageData || [],
    columns: data.columns || [],
  }
}
