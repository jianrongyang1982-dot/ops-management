<template>
  <div class="dict-picker">
    <!-- 与库存查询（ReportQuery）的字典字段同一套交互：输入框 + 放大镜 → 弹窗多选 -->
    <el-input
      :model-value="inputText" :placeholder="placeholder" clearable
      @update:model-value="onInput"
    >
      <template #suffix>
        <el-tooltip :content="t('report.dictSelect')" placement="top">
          <el-icon class="dict-search-icon" @click.stop="openDialog"><Search /></el-icon>
        </el-tooltip>
      </template>
    </el-input>

    <el-dialog
      v-model="dialog.visible" :title="t('report.dictTitle')" width="920px"
      destroy-on-close append-to-body
    >
      <div class="dict-dialog">
        <div class="dict-search">
          <el-input
            v-model="dialog.keyword" :placeholder="t('report.dictSearchPlaceholder')"
            clearable @keyup.enter="query" style="width: 320px"
          >
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
          <el-button type="primary" @click="query">{{ t('report.dictQuery') }}</el-button>
          <el-button @click="resetSearch">{{ t('report.reset') }}</el-button>
        </div>
        <div class="dict-body">
          <div class="dict-list">
            <el-table
              :data="dialog.items" v-loading="dialog.loading" border size="small" height="360"
              @row-click="toggleRow"
            >
              <el-table-column width="42" align="center">
                <template #default="{ row }">
                  <el-checkbox :model-value="isSelected(row)" @click.stop @change="(v) => toggleSelect(row, v)" />
                </template>
              </el-table-column>
              <el-table-column type="index" :label="t('report.dictSeq')" width="80" align="center" />
              <el-table-column prop="code" :label="t('report.dictCode')" width="140" sortable show-overflow-tooltip />
              <el-table-column prop="name" :label="t('report.dictName')" sortable show-overflow-tooltip />
            </el-table>
            <div class="dict-pager">
              <el-pagination
                v-model:current-page="dialog.page" v-model:page-size="dialog.pageSize"
                :total="dialog.total" :page-sizes="[20, 50, 100]"
                layout="total, sizes, prev, pager, next, jumper" small
                @size-change="loadPage" @current-change="loadPage"
              />
            </div>
          </div>
          <div class="dict-selected">
            <div class="dict-selected-head">{{ t('report.dictSelected') }}</div>
            <div class="dict-selected-body">
              <div
                v-for="item in dialog.selected" :key="item.code" class="dict-selected-item"
                :title="`${item.code} ${item.name}`"
              >
                <span>{{ item.code }} {{ item.name }}</span>
                <el-icon class="dict-selected-remove" @click="removeSelected(item)"><Close /></el-icon>
              </div>
              <el-empty v-if="!dialog.selected.length" :description="t('report.dictNoData')" :image-size="60" />
            </div>
          </div>
        </div>
      </div>
      <template #footer>
        <el-button @click="dialog.visible = false">{{ t('report.cancel') }}</el-button>
        <el-button type="primary" @click="confirm">{{ t('report.ok') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
/**
 * 字典多选组件（机构 / 品牌 / 类别 / 货主 / 存货地…）。
 *
 * 交互与「库存查询」的字典字段保持一致：输入框只读展示已选编码（逗号分隔），
 * 点放大镜弹出对话框，支持搜索、分页、多选、已选列表。
 * 对外只收发 code 数组（v-model），名称仅用于弹窗展示。
 */
import { ref, watch, nextTick } from 'vue'
import { useI18n } from 'vue-i18n'
import { Search, Close } from '@element-plus/icons-vue'
import api from '../api'

interface DictItem { code: string; name: string }

const props = withDefaults(defineProps<{
  modelValue?: string[]
  /** 字典类型，对应后端 /report/dict/{kind}，如 shop / brand / category / owner / place */
  kind?: string
  placeholder?: string
}>(), {
  modelValue: () => [],
  kind: 'shop',
  placeholder: '',
})

const emit = defineEmits<{ (e: 'update:modelValue', value: string[]): void }>()

const { t } = useI18n()

/** code -> name 缓存：外部只传 code，弹窗里靠它显示名称 */
const nameCache = ref<Record<string, string>>({})

// 输入框保留用户原始文本（含结尾分隔符），不能从编码数组反推，
// 否则刚输入 "A," 就被回写成 "A"，无法继续输入第二个编码。
const inputText = ref((props.modelValue || []).join(', '))
let internalChange = false

watch(() => props.modelValue, (v) => {
  if (internalChange) return
  const next = (v || []).join(', ')
  if (next !== inputText.value) inputText.value = next
})

/** 手动输入：逗号/中文逗号/空格/分号均可分隔，与库存查询的字典字段完全一致 */
function onInput(value: string) {
  inputText.value = value
  const codes = String(value || '')
    .split(/[,，\s;；]+/)
    .map((s) => s.trim())
    .filter(Boolean)
  internalChange = true
  emit('update:modelValue', codes)
  nextTick(() => { internalChange = false })
}

const dialog = ref({
  visible: false,
  keyword: '',
  page: 1,
  pageSize: 20,
  total: 0,
  items: [] as DictItem[],
  selected: [] as DictItem[],
  loading: false,
})

function openDialog() {
  dialog.value.keyword = ''
  dialog.value.page = 1
  dialog.value.items = []
  dialog.value.total = 0
  dialog.value.selected = (props.modelValue || []).map((code) => ({
    code,
    // 手工输入的编码没有名称，弹窗里先用编码占位（与库存查询一致）
    name: nameCache.value[code] || code,
  }))
  dialog.value.visible = true
  loadPage()
}

async function loadPage() {
  dialog.value.loading = true
  try {
    const res: any = await api.get(`/report/dict/${props.kind}`, {
      params: {
        keyword: dialog.value.keyword,
        page: dialog.value.page,
        page_size: dialog.value.pageSize,
      },
    })
    dialog.value.items = res.items || []
    dialog.value.total = res.total || 0
  } catch {
    dialog.value.items = []
    dialog.value.total = 0
  } finally {
    dialog.value.loading = false
  }
}

function query() { dialog.value.page = 1; loadPage() }
function resetSearch() { dialog.value.keyword = ''; dialog.value.page = 1; loadPage() }

function isSelected(row: DictItem) {
  return dialog.value.selected.some((x) => x.code === row.code)
}

function toggleRow(row: DictItem) {
  toggleSelect(row, !isSelected(row))
}

function toggleSelect(row: DictItem, checked: boolean) {
  const idx = dialog.value.selected.findIndex((x) => x.code === row.code)
  if (checked && idx < 0) dialog.value.selected.push({ code: row.code, name: row.name })
  else if (!checked && idx >= 0) dialog.value.selected.splice(idx, 1)
}

function removeSelected(item: DictItem) {
  const idx = dialog.value.selected.findIndex((x) => x.code === item.code)
  if (idx >= 0) dialog.value.selected.splice(idx, 1)
}

function confirm() {
  const selected = [...dialog.value.selected]
  selected.forEach((x) => { nameCache.value[x.code] = x.name })
  const codes = selected.map((x) => x.code)
  inputText.value = codes.join(', ')
  internalChange = true
  emit('update:modelValue', codes)
  nextTick(() => { internalChange = false })
  dialog.value.visible = false
}
</script>

<style scoped>
.dict-picker { width: 100%; }
.dict-search-icon { cursor: pointer; color: var(--fa-text-3, #6b7280); }
.dict-search-icon:hover { color: var(--el-color-primary); }

.dict-dialog { display: flex; flex-direction: column; gap: 12px; }
.dict-search { display: flex; align-items: center; gap: 8px; }
.dict-body { display: flex; gap: 12px; min-height: 400px; }
.dict-list { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.dict-pager { display: flex; justify-content: flex-end; margin-top: 8px; }
.dict-selected {
  width: 260px; flex-shrink: 0; border: 1px solid var(--fa-border, #e6e8ec);
  border-radius: 6px; display: flex; flex-direction: column; overflow: hidden;
}
.dict-selected-head {
  height: 40px; line-height: 40px; padding: 0 12px; font-weight: 600; font-size: 13px;
  border-bottom: 1px solid var(--fa-border, #e6e8ec); background: var(--fa-surface-2, #fafbfc);
}
.dict-selected-body { flex: 1; overflow-y: auto; padding: 8px; }
.dict-selected-item {
  display: flex; align-items: center; justify-content: space-between; gap: 6px;
  padding: 5px 8px; margin-bottom: 4px; border-radius: 4px;
  background: var(--fa-surface-2, #fafbfc); font-size: 12.5px;
}
.dict-selected-item span { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.dict-selected-remove { cursor: pointer; color: #909399; flex-shrink: 0; }
.dict-selected-remove:hover { color: #f56c6c; }
</style>
