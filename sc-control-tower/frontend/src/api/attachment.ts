/**
 * 附件（MinIO 对象存储）API
 * 上传 / 列表 / 取下载地址（私有桶预签名、公共桶直链）/ 删除
 */
import api from './index'

const BASE = '/attachments'

export const attachmentApi = {
  /** 上传附件；isPublic=true 存公共桶（图片直链），否则私有桶（预签名下载） */
  upload: (file: File, isPublic = false) => {
    const fd = new FormData()
    fd.append('file', file)
    if (isPublic) fd.append('public', 'true')
    // 不手动设置 Content-Type，交给 axios 自动带 boundary
    return api.post(`${BASE}/upload`, fd)
  },
  /** 附件列表（按文件名过滤） */
  list: (keyword = '') => api.get(BASE, { params: { keyword } }),
  /** 取下载地址：私有桶返回预签名，公共桶返回直链 */
  url: (key: string, isPublic = false) => api.get(`${BASE}/url`, { params: { key, public: isPublic } }),
  /** 删除对象 */
  remove: (key: string, isPublic = false) => api.delete(BASE, { params: { key, public: isPublic } }),
}
