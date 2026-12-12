/**
 * 通用前端导出工具：把（可能多页的）数据汇总后导出为 CSV。
 * CSV 带 UTF-8 BOM，Excel 直接打开不乱码；字段全部加引号并转义内部引号。
 */

/** 单个单元格转义：空值 -> ''，其余转字符串后加引号、双引号转义 */
export function csvCell(v: any): string {
  const s = v === null || v === undefined ? '' : String(v)
  return '"' + s.replace(/"/g, '""') + '"'
}

/** 触发浏览器下载 CSV 文件 */
export function downloadCsv(filename: string, header: string[], rows: any[][]): void {
  const lines = [header.map(csvCell).join(',')]
  for (const r of rows) lines.push(r.map(csvCell).join(','))
  const csv = '\uFEFF' + lines.join('\r\n')
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}

/** 文件名时间戳：YYYYMMDD_HHmmss */
export function stamp(): string {
  const d = new Date()
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}_${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`
}

/**
 * 逐页拉取全部数据（用于「导出全部」，不受前端当前分页限制）。
 * @param fetchPage (page, pageSize) => Promise<{ items, total }>
 * @param pageSize  每页条数（须不超过后端该接口 page_size 上限）
 */
export async function collectAllPages<T = any>(
  fetchPage: (page: number, pageSize: number) => Promise<{ items: T[]; total: number }>,
  pageSize = 500,
): Promise<T[]> {
  const first = await fetchPage(1, pageSize)
  const all: T[] = Array.isArray(first.items) ? [...first.items] : []
  const total = Number(first.total ?? all.length)
  let page = 2
  let guard = 0
  while (all.length < total && guard < 2000) {
    const res = await fetchPage(page, pageSize)
    const items = Array.isArray(res.items) ? res.items : []
    if (!items.length) break
    all.push(...items)
    page += 1
    guard += 1
  }
  return all
}
