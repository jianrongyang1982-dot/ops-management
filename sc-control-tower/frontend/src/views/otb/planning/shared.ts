/**
 * OTB 编制十菜单公用常量与工具。
 */
export const FISCAL_YEARS = ['FY2027', 'FY2028', 'FY2029']

export const MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN',
  'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']

export const QUARTER_MONTHS: Record<number, string[]> = {
  1: ['JAN', 'FEB', 'MAR'],
  2: ['APR', 'MAY', 'JUN'],
  3: ['JUL', 'AUG', 'SEP'],
  4: ['OCT', 'NOV', 'DEC'],
}

/** 金额显示：千分位 + 指定小数位（默认 1 位，供分解/规划等老页面沿用）。 */
export function fmt(v: any, digits = 1): string {
  const n = Number(v)
  if (!isFinite(n) || v === null || v === undefined || v === '') return ''
  return n.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })
}

/** 销售目标金额统一保留 3 位小数（门店/国家/总目标、未税与含税口径一致）。 */
export const AMOUNT_DIGITS = 3
export function fmt3(v: any): string {
  return fmt(v, AMOUNT_DIGITS)
}

/** 百分比显示。 */
export function pct(v: any, digits = 2): string {
  const n = Number(v)
  if (!isFinite(n)) return ''
  return `${n.toFixed(digits)}%`
}

/** 季度列定义：q1..q4 及各自三个月列名。 */
export const QUARTER_KEYS = [1, 2, 3, 4]

/** 单元格编辑请求的 field 前缀（后端 key_map）。 */
export const CELL_PREFIX = {
  country: 'country',
  shopTarget: 'shopTarget',
  sales: 'sales',
  purchase: 'purchase',
  plan: 'plan',
  shop: 'shop',
  currency: 'currency',
} as const

/** 读取上传文件的原始 File 对象（el-upload on-change 回调）。 */
export function rawFile(file: any): File | null {
  return (file && (file.raw as File)) || null
}

/** 解析事件目标值，避免 vue-tsc 对 EventTarget 的类型报错。 */
export function val(e: Event): string {
  return (e.target as HTMLInputElement)?.value ?? ''
}
