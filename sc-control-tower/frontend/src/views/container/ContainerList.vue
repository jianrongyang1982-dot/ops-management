<template>
  <div class="list-page">
    <div class="list-page-card">
      <!-- 查询条件：两行网格（第一行 6 项，第二行 3 项 + 按钮），避免全部挤在一行 -->
      <div class="container-filter">
        <div class="filter-grid">
          <div class="filter-item">
            <span class="filter-label">{{ t('container.brand') }}</span>
            <el-select v-model="filters.brand" clearable filterable :placeholder="t('common.pleaseSelect')">
              <el-option v-for="d in dict.brands" :key="d.value" :label="d.label" :value="d.value" />
            </el-select>
          </div>
          <div class="filter-item">
            <span class="filter-label">{{ t('container.forwarder') }}</span>
            <el-select v-model="filters.forwarder" clearable filterable :placeholder="t('common.pleaseSelect')">
              <el-option v-for="d in dict.forwarders" :key="d.value" :label="d.label" :value="d.value" />
            </el-select>
          </div>
          <div class="filter-item">
            <span class="filter-label">{{ t('container.shipCo') }}</span>
            <el-select v-model="filters.ship_co" clearable filterable :placeholder="t('common.pleaseSelect')">
              <el-option v-for="d in dict.shipCompanies" :key="d.value" :label="d.label" :value="d.value" />
            </el-select>
          </div>
          <div class="filter-item">
            <span class="filter-label">{{ t('container.cargoTypeFilter') }}</span>
            <el-select v-model="filters.cargotype" clearable :placeholder="t('common.pleaseSelect')">
              <el-option v-for="d in dict.cargotypes" :key="d.value" :label="d.label" :value="d.value" />
            </el-select>
          </div>
          <div class="filter-item">
            <span class="filter-label">{{ t('container.bl') }}</span>
            <el-input v-model="filters.bl" :placeholder="t('container.bl')" clearable />
          </div>
          <div class="filter-item">
            <span class="filter-label">{{ t('container.containerNo') }}</span>
            <el-input v-model="filters.container_no" :placeholder="t('container.containerNo')" clearable />
          </div>
          <div class="filter-item">
            <span class="filter-label">{{ t('container.creator') }}</span>
            <el-input v-model="filters.creator" :placeholder="t('container.creatorFilter')" clearable />
          </div>
          <div class="filter-item">
            <span class="filter-label">{{ t('container.status') }}</span>
            <el-select v-model="filters.status" clearable :placeholder="t('common.pleaseSelect')">
              <el-option v-for="s in statusOptions" :key="s.value" :label="t(s.labelKey)" :value="s.value" />
            </el-select>
          </div>
          <div class="filter-item">
            <span class="filter-label">{{ t('container.delayFilter') }}</span>
            <el-select v-model="filters.delay" clearable :placeholder="t('common.pleaseSelect')">
              <el-option :label="t('container.delayOnly')" value="yes" />
              <el-option :label="t('container.delayNormal')" value="no" />
            </el-select>
          </div>
          <div class="filter-item">
            <span class="filter-label">{{ t('container.bookingCancelledFilter') }}</span>
            <el-select v-model="filters.booking_cancelled" clearable :placeholder="t('common.pleaseSelect')">
              <el-option :label="t('container.bookingCancelledYes')" value="yes" />
              <el-option :label="t('container.bookingCancelledNo')" value="no" />
            </el-select>
          </div>
        </div>
        <div class="search-card-actions">
          <el-button @click="resetFilters"><el-icon><RefreshLeft /></el-icon> {{ t('common.reset') }}</el-button>
          <el-button v-action="'query'" type="primary" @click="loadData"><el-icon><Search /></el-icon> {{ t('common.search') }}</el-button>
        </div>
      </div>
      <div class="toolbar">
        <el-button v-action="'create'" type="success" @click="openCreate"><el-icon><Plus /></el-icon> {{ t('container.create') }}</el-button>
        <el-button v-action="'import'" type="warning" @click="openImport"><el-icon><Upload /></el-icon> {{ t('container.import') }}</el-button>
        <el-button v-action="'download_template'" @click="downloadTemplate"><el-icon><Download /></el-icon> {{ t('container.downloadTemplate') }}</el-button>
        <!-- 列设置：显隐 + 拖拽排序 -->
        <el-popover placement="bottom-start" :width="240" trigger="click">
          <template #reference>
            <el-button><el-icon><Setting /></el-icon> {{ t('common.columns') }}</el-button>
          </template>
          <div class="col-setting">
            <div class="col-setting-tip">{{ t('common.colSettingTip') }}</div>
            <draggable v-model="columns" item-key="key" handle=".col-drag-handle" @end="onColumnChange">
              <template #item="{ element }">
                <div class="col-setting-item">
                  <el-icon class="col-drag-handle"><Rank /></el-icon>
                  <el-checkbox v-model="element.visible" @change="onColumnChange">{{ t(element.labelKey) }}</el-checkbox>
                </div>
              </template>
            </draggable>
            <div class="col-setting-footer">
              <el-button link type="primary" size="small" @click="resetColumns">{{ t('common.resetDefault') }}</el-button>
            </div>
          </div>
        </el-popover>
        <!-- 视图切换：表格 / 卡片 -->
        <el-radio-group v-model="viewMode" size="small" @change="onViewChange">
          <el-radio-button value="table"><el-icon><List /></el-icon> {{ t('common.tableView') }}</el-radio-button>
          <el-radio-button value="card"><el-icon><Grid /></el-icon> {{ t('common.cardView') }}</el-radio-button>
        </el-radio-group>
        <!-- 右侧：自动同步状态 + 总数 -->
        <span class="toolbar-right">
          <span v-if="syncStatus" class="auto-sync-hint" :title="t('container.autoSyncTip')">
            {{ t('container.autoSyncHint', { m: syncStatus.interval_minutes, next: fmtNext(syncStatus.next_freightower) }) }}
          </span>
          <span>{{ t('common.total', { n: total }) }}</span>
        </span>
      </div>

      <!-- 数据表格（列由 columns 动态渲染，支持显隐与排序） -->
      <div class="table-flex" v-show="viewMode === 'table'">
        <el-table :data="rows" v-loading="loading && viewMode === 'table'" border stripe size="small" height="100%">
          <template v-for="col in columns" :key="col.key">
            <el-table-column v-if="col.visible" :prop="col.prop" :label="t(col.labelKey)"
                             :width="col.width" :min-width="col.minWidth" :fixed="col.fixed"
                             :show-overflow-tooltip="col.tooltip || false">
              <template v-if="col.slot === 'brand'" #default="{row}">
                {{ row.brand_name || row.brand }}
              </template>
              <template v-else-if="col.slot === 'status'" #default="{row}">
                <el-tag :type="statusType(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
                <el-tag v-if="row.is_delay" type="danger" size="small" style="margin-left:6px">{{ t('container.statusDelay') }}</el-tag>
                <el-tag v-if="isBookingCancelled(row)" type="danger" effect="dark" size="small" style="margin-left:6px" :title="t('container.bookingCancelledTip')">{{ t('container.bookingCancelled') }}</el-tag>
              </template>
              <template v-else-if="col.slot === 'url'" #default="{row}">
                <a v-if="row.url" :href="row.url" target="_blank" rel="noopener noreferrer" class="table-track-link">
                  <el-icon><Link /></el-icon> {{ t('container.trackLink') }}
                </a>
                <span v-else style="color:#c0c4cc">—</span>
              </template>
              <template v-else-if="col.slot === 'days'" #default="{row}">
                {{ dayText(row[col.prop]) }}
              </template>
              <template v-else-if="col.slot === 'datetime'" #default="{row}">
                {{ fmtDateTime(row[col.prop]) || '—' }}
              </template>
              <template v-else-if="col.slot === 'operation'" #default="{row}">
                <el-button link type="success" size="small" :loading="logisticsingId === row.id" @click="syncLogistics(row)">{{ t('container.logisticsAction') }}</el-button>
                <el-button v-action="'sync'" link type="warning" size="small" :loading="syncingId === row.id" @click="syncRow(row)">{{ t('container.syncAction') }}</el-button>
                <el-button link type="info" size="small" :loading="resettingId === row.id" @click="resetFlag(row)">{{ t('container.resetFlag') }}</el-button>
                <el-tooltip :content="t('common.edit')" placement="top">
                <el-button link class="op-btn" @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
              </el-tooltip>
                <el-tooltip :content="t('common.delete')" placement="top">
                <el-button link class="op-btn is-del" @click="handleDelete(row)"><el-icon><Delete /></el-icon></el-button>
              </el-tooltip>
              </template>
            </el-table-column>
          </template>
        </el-table>
      </div>

      <!-- 卡片视图：每行一张卡片，上方列信息 + 下方飞驼链路条 -->
      <div class="card-flex" v-show="viewMode === 'card'" v-loading="loading && viewMode === 'card'">
        <div class="card-grid">
          <div class="track-card" v-for="(row, idx) in rows" :key="row.id">
            <!-- 卡片头：序号 + 提单号 + 状态 + 操作 -->
            <div class="card-head">
              <div class="card-head-left">
                <span class="card-seq">{{ (filters.page - 1) * filters.page_size + idx + 1 }}</span>
                <span class="card-brand">{{ row.brand_name || row.brand }}</span>
                <span class="card-bl" :title="row.bl">{{ row.bl || '—' }}</span>
                <a v-if="row.url" class="card-track-link" :href="row.url" target="_blank" rel="noopener noreferrer" :title="row.url">
                  <el-icon><Link /></el-icon> {{ t('container.trackLink') }}
                </a>
                <span class="head-goods" :class="goodsTypeClass(row.cargotype)" :title="t('container.goodsType')">
                  <el-icon><component :is="goodsTypeIcon(row.cargotype)" /></el-icon>{{ goodsTypeText(row.cargotype) }}
                </span>
                <!-- 验收时长/上架时长只对商品有意义，非商品不显示 -->
                <template v-if="showLogistics(row)">
                  <span class="head-duration" :title="t('container.acceptDuration')">{{ t('container.acceptDuration') }} <b>{{ acceptDuration(row) }}</b></span>
                  <span class="head-duration" :title="t('container.shelfDuration')">{{ t('container.shelfDuration') }} <b>{{ shelfDuration(row) }}</b></span>
                </template>
              </div>
              <div class="card-head-right">
                <el-tag :type="statusType(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
                <el-tag v-if="row.is_delay" type="danger" size="small">{{ t('container.statusDelay') }}</el-tag>
                <el-tag v-if="isBookingCancelled(row)" type="danger" effect="dark" size="small" :title="t('container.bookingCancelledTip')">{{ t('container.bookingCancelled') }}</el-tag>
                <el-button link type="success" size="small" :loading="logisticsingId === row.id" @click="syncLogistics(row)">{{ t('container.logisticsAction') }}</el-button>
                <el-button v-action="'sync'" link type="warning" size="small" :loading="syncingId === row.id" @click="syncRow(row)">{{ t('container.syncAction') }}</el-button>
                <el-button link type="info" size="small" :loading="resettingId === row.id" @click="resetFlag(row)">{{ t('container.resetFlag') }}</el-button>
                <el-tooltip :content="t('common.edit')" placement="top">
                <el-button link class="op-btn" @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
              </el-tooltip>
                <el-tooltip :content="t('common.delete')" placement="top">
                <el-button link class="op-btn is-del" @click="handleDelete(row)"><el-icon><Delete /></el-icon></el-button>
              </el-tooltip>
              </div>
            </div>
            <!-- 卡片信息网格（列上面的信息） -->
            <div class="card-info">
              <div class="info-item"><span class="info-label">{{ t('container.containerNo') }}</span><span class="info-value">{{ row.container_no || '—' }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.warehouseBinNo') }}</span><span class="info-value">{{ row.warehousebinno || '—' }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.warehouse') }}</span><span class="info-value">{{ row.wh || '—' }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.forwarder') }}</span><span class="info-value" :title="forwarderText(row.forwarder)">{{ forwarderText(row.forwarder) }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.shipCo') }}</span><span class="info-value" :title="shipCoText(row.ship_co)">{{ shipCoText(row.ship_co) }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.shipName') }}</span><span class="info-value" :title="row.ship_name">{{ row.ship_name || '—' }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.voyage') }}</span><span class="info-value" :title="row.voyage">{{ row.voyage || '—' }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.pol') }}</span><span class="info-value" :title="row.pol">{{ row.pol_name || row.pol || '—' }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.pod') }}</span><span class="info-value">{{ row.pod || '—' }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.eta') }}</span><span class="info-value">{{ fmtDateTime(row.eta) || '—' }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.departDate') }}</span><span class="info-value">{{ fmtDateTime(row.departdate) || '—' }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.acdate') }}</span><span class="info-value">{{ fmtDateTime(row.acdate) || '—' }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.planDays') }}</span><span class="info-value">{{ dayText(row.plan_days) }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.actualDays') }}</span><span class="info-value">{{ dayText(row.actual_days) }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.currentStatus') }}</span><span class="info-value" :title="currentStatusText(row)">{{ currentStatusText(row) || '—' }}</span></div>
              <div class="info-item info-remark"><span class="info-label">{{ t('container.remark') }}</span><span class="info-value" :title="row.remark">{{ row.remark || '—' }}</span></div>
            </div>
            <!-- 审计信息：导入人员 / 导入时间 / 更新人员 / 更新时间 固定在同一行 -->
            <div class="card-audit">
              <div class="info-item"><span class="info-label">{{ t('container.creator') }}</span><span class="info-value">{{ row.creator || '—' }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.createtime') }}</span><span class="info-value">{{ fmtDateTime(row.createtime) || '—' }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.modifier') }}</span><span class="info-value">{{ row.modifier || '—' }}</span></div>
              <div class="info-item"><span class="info-label">{{ t('container.modifytime') }}</span><span class="info-value">{{ fmtDateTime(row.modifytime) || '—' }}</span></div>
            </div>
            <!-- 链路条：分两组（飞驼状态 + 物流状态），同一卡片 -->
            <div class="track-groups">
              <div class="track-group">
                <div class="track-group-title"><span class="track-group-badge freight">{{ t('container.trackGroupFreightower') }}</span></div>
                <div class="track-bar">
                  <div class="track-node" v-for="node in freightNodes(row)" :key="node.key"
                       :class="{ reached: !!node.date, estimated: node.estimated }"
                       :title="node.date ? (node.estimated ? t('container.planned') : (node.forecast ? t('container.forecast') : t('container.actual'))) : ''">
                    <div class="track-date">{{ node.date || t('common.empty') }}</div>
                    <div class="track-line"><span class="track-dot"></span></div>
                    <div class="track-label">{{ t(node.labelKey) }}<span v-if="node.date && node.estimated" class="plan-mark">{{ t('container.plannedMark') }}</span></div>
                  </div>
                </div>
              </div>
              <!-- 物流状态：非商品(cargotype=0)不涉及验收/上架，整组不显示 -->
              <div class="track-group logistic-group" v-if="showLogistics(row)">
                <div class="track-group-title"><span class="track-group-badge logistic">{{ t('container.trackGroupLogistics') }}</span></div>
                <div class="track-bar">
                  <div class="track-node" v-for="node in logisticsNodes(row)" :key="node.key" :class="{ reached: !!node.date }">
                    <div class="track-date">{{ node.fullDate || t('common.empty') }}</div>
                    <div class="track-line"><span class="track-dot"></span></div>
                    <div class="track-label">{{ t(node.labelKey) }}</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
        <div v-if="!rows.length" class="card-empty">{{ t('common.noData') }}</div>
      </div>
      <!-- 分页固定底端 -->
      <div class="pagination">
        <el-pagination background layout="total, sizes, prev, pager, next" :total="total"
                       v-model:current-page="filters.page" v-model:page-size="filters.page_size"
                       :page-sizes="[20, 50, 100]" @current-change="loadData" @size-change="loadData" />
      </div>
    </div>

    <!-- 录入/编辑对话框 -->
    <el-dialog v-model="formVisible" :title="editingId ? t('container.editTitle') : t('container.createTitle')" width="760px" destroy-on-close>
      <el-form :model="form" :label-width="locale === 'enUS' ? '130px' : '100px'" size="default">
        <!-- 序号由系统维护（新增自动累加、编辑不改），表单里不再显示 -->
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item :label="t('container.brand')" required>
            <el-select v-model="form.brand" filterable :placeholder="t('common.pleaseSelect')" style="width:100%">
              <el-option v-for="d in dict.brands" :key="d.value" :label="d.label" :value="d.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('container.cargoType')">
            <el-select v-model="form.cargotype" clearable :placeholder="t('common.pleaseSelect')" style="width:100%">
              <el-option v-for="d in dict.cargotypes" :key="d.value" :label="d.label" :value="d.value" />
            </el-select>
          </el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item :label="t('container.warehouse')">
            <el-select v-model="form.wh" filterable clearable :placeholder="t('common.pleaseSelect')" style="width:100%">
              <el-option v-for="d in dict.warehouses" :key="d.value" :label="d.label" :value="d.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('container.forwarder')">
            <el-select v-model="form.forwarder" filterable clearable :placeholder="t('common.pleaseSelect')" style="width:100%">
              <el-option v-for="d in dict.forwarders" :key="d.value" :label="d.label" :value="d.value" />
            </el-select>
          </el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item :label="t('container.bl')"><el-input v-model="form.bl" :placeholder="t('container.bl')" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('container.shipCo')">
            <el-select v-model="form.ship_co" filterable clearable :placeholder="t('common.pleaseSelect')" style="width:100%">
              <el-option v-for="d in dict.shipCompanies" :key="d.value" :label="d.label" :value="d.value" />
            </el-select>
          </el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item :label="t('container.shipName')"><el-input v-model="form.ship_name" :placeholder="t('container.shipName')" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('container.containerNo')" required><el-input v-model="form.container_no" :placeholder="t('container.requiredField')" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item :label="t('container.warehouseBinNo')"><el-input v-model="form.warehousebinno" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('container.pol')">
            <el-select v-model="form.pol" filterable clearable :placeholder="t('common.pleaseSelect')" style="width:100%">
              <el-option v-for="d in dict.pols" :key="d.value" :label="d.label" :value="d.value" />
            </el-select>
          </el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item :label="t('container.pod')">
            <el-select v-model="form.pod" filterable clearable :placeholder="t('common.pleaseSelect')" style="width:100%">
              <el-option v-for="d in dict.pods" :key="d.value" :label="d.label" :value="d.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('container.loadDate')">
            <el-date-picker v-model="form.load_date" type="datetime" :placeholder="t('container.selectDate')" style="width:100%" value-format="YYYY-MM-DDTHH:mm:ss" />
          </el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item :label="t('container.etaField')">
            <el-date-picker v-model="form.eta" type="datetime" :placeholder="t('container.selectDate')" style="width:100%" value-format="YYYY-MM-DDTHH:mm:ss" />
          </el-form-item></el-col>
        </el-row>
        <el-form-item :label="t('container.remark')"><el-input v-model="form.remark" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="formVisible=false">{{ t('common.cancel') }}</el-button>
        <el-button v-action="'save'" type="primary" :loading="saving" @click="submitForm">{{ t('common.save') }}</el-button>
      </template>
    </el-dialog>

    <!-- 导入对话框 -->
    <el-dialog v-model="importVisible" :title="t('container.importTitle')" width="500px">
      <el-alert type="info" :closable="false" show-icon style="margin-bottom:16px">
        {{ t('container.importTemplate') }}
      </el-alert>
      <el-upload ref="uploadRef" class="upload-demo" drag :auto-upload="false" :limit="1" accept=".xlsx,.xls" @change="onFileChange">
        <el-icon class="el-icon--upload"><upload-filled /></el-icon>
        <div class="el-upload__text">{{ t('container.importDrag') }}<em>{{ t('container.importClick') }}</em></div>
      </el-upload>
      <template #footer>
        <el-button @click="importVisible=false">{{ t('common.cancel') }}</el-button>
        <el-button v-action="'start_import'" type="primary" :loading="importing" @click="submitImport">{{ t('container.importStart') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import Draggable from 'vuedraggable'
import { Setting, Rank, List, Grid, Link, Goods, Box, EditPen, Delete } from '@element-plus/icons-vue'
import api from '../../api'
import { STATUS_KEY_MAP } from '../../i18n'
import { loadCommonDicts } from '../../composables/useCommonDicts'

const { t, locale } = useI18n()

// 表格列配置：key 唯一标识，labelKey 走 i18n，visible 显隐，顺序可拖拽，持久化到 localStorage
const DEFAULT_COLUMNS = [
  { key: 'sn', prop: 'sn', labelKey: 'container.sn', width: 70, visible: true },
  { key: 'brand', prop: 'brand_name', labelKey: 'container.brandName', width: 100, visible: true, slot: 'brand' },
  { key: 'bl', prop: 'bl', labelKey: 'container.bl', width: 150, visible: true, tooltip: true },
  { key: 'container_no', prop: 'container_no', labelKey: 'container.containerNo', width: 130, visible: true },
  { key: 'ship_name', prop: 'ship_name', labelKey: 'container.shipName', width: 130, visible: true, tooltip: true },
  { key: 'pol', prop: 'pol_name', labelKey: 'container.pol', width: 110, visible: true, tooltip: true },
  { key: 'pod', prop: 'pod', labelKey: 'container.pod', width: 90, visible: true },
  { key: 'eta', prop: 'eta', labelKey: 'container.eta', width: 110, visible: true },
  { key: 'departdate', prop: 'departdate', labelKey: 'container.departDate', width: 110, visible: true, slot: 'datetime' },
  { key: 'acdate', prop: 'acdate', labelKey: 'container.acdate', width: 110, visible: true },
  { key: 'plan_days', prop: 'plan_days', labelKey: 'container.planDays', width: 90, visible: true, slot: 'days' },
  { key: 'actual_days', prop: 'actual_days', labelKey: 'container.actualDays', width: 90, visible: true, slot: 'days' },
  { key: 'status', prop: 'status', labelKey: 'container.status', width: 100, visible: true, slot: 'status' },
  { key: 'url', prop: 'url', labelKey: 'container.trackLink', width: 100, visible: true, slot: 'url' },
  // 审计列：导入人员/导入时间默认隐藏（可在列设置开启），更新人员/更新时间默认展示
  { key: 'creator', prop: 'creator', labelKey: 'container.creator', width: 110, visible: false },
  { key: 'createtime', prop: 'createtime', labelKey: 'container.createtime', width: 150, visible: false, slot: 'datetime' },
  { key: 'modifier', prop: 'modifier', labelKey: 'container.modifier', width: 110, visible: true },
  { key: 'modifytime', prop: 'modifytime', labelKey: 'container.modifytime', width: 150, visible: true, slot: 'datetime' },
  { key: 'operation', labelKey: 'container.operation', width: 300, visible: true, fixed: 'right', slot: 'operation' },
]
const COLUMNS_KEY = 'container_columns'
const columns = ref<any[]>(loadColumns())

function loadColumns() {
  try {
    const saved = JSON.parse(localStorage.getItem(COLUMNS_KEY) || 'null')
    if (Array.isArray(saved) && saved.length) {
      // 用已保存的 key 顺序与显隐，合并默认配置（新增列也能出现）
      const map = Object.fromEntries(saved.map(c => [c.key, c]))
      const ordered = saved.map(c => DEFAULT_COLUMNS.find(d => d.key === c.key)).filter(Boolean)
      const missing = DEFAULT_COLUMNS.filter(d => !map[d.key])
      const merged = [...ordered, ...missing]
      merged.forEach(c => { c.visible = map[c.key] ? !!map[c.key].visible : c.visible })
      return merged.map(c => ({ ...c }))
    }
  } catch (e) { /* 忽略损坏的配置 */ }
  return DEFAULT_COLUMNS.map(c => ({ ...c }))
}

function onColumnChange() {
  localStorage.setItem(COLUMNS_KEY, JSON.stringify(
    columns.value.map(c => ({ key: c.key, visible: c.visible }))
  ))
}

function resetColumns() {
  columns.value = DEFAULT_COLUMNS.map(c => ({ ...c }))
  onColumnChange()
}

// 视图模式（表格/卡片），持久化
const VIEW_KEY = 'container_view_mode'
const viewMode = ref(localStorage.getItem(VIEW_KEY) === 'card' ? 'card' : 'table')
function onViewChange() {
  localStorage.setItem(VIEW_KEY, viewMode.value)
}

// 日期格式化：取 YYYY-MM-DD 部分，空返回空串
function fmtDate(v) {
  return v ? String(v).slice(0, 10) : ''
}

// 日期+时间格式化：YYYY-MM-DD HH:mm:ss（兼容后端 ISO 的 T）
function fmtDateTime(v) {
  if (!v) return ''
  return String(v).replace('T', ' ').slice(0, 19)
}

// 商品/非商：cargotype 0=非商(非商品)、1=商品（与每周更新 Excel 的「商品/非商」列一致）
// 空值按「商品」处理（历史数据未填时不显示 0/1，也不影响物流状态展示）
function isNonProduct(v) {
  return String(v) === '0'
}
function goodsTypeText(v) {
  return isNonProduct(v) ? t('container.nonProduct') : t('container.product')
}
// 商品用包裹图标(绿)、非商用箱子图标(橙)，一眼区分
function goodsTypeIcon(v) {
  return isNonProduct(v) ? Box : Goods
}
function goodsTypeClass(v) {
  return isNonProduct(v) ? 'non-product' : 'product'
}
// 非商品没有验收/上架流程，卡片不显示物流状态链路
function showLogistics(row) {
  return !isNonProduct(row.cargotype)
}

// 订舱状态：飞驼返回 bookingStatus=Cancelled 表示「订舱已取消」，提示人员去更新新的订舱单号
function isBookingCancelled(row) {
  return String(row.booking_status || '').toUpperCase() === 'CANCELLED'
}

// 字典代码 -> 展示 label（中文名 + 英文代码，如「亦邦 (YB)」「达飞 (CMDU)」）
function dictLabel(list, v) {
  if (!v) return '—'
  const hit = (list || []).find((d: any) => d.value === v)
  return hit ? hit.label : v
}
function forwarderText(v) { return dictLabel(dict.forwarders, v) }
function shipCoText(v) { return dictLabel(dict.shipCompanies, v) }

// 天数展示：后端已按日期计算（计划到达/装船、提柜/装船），空值显示占位符
function dayText(v) {
  if (v === null || v === undefined || v === '') return '—'
  return locale.value === 'enUS' ? `${v} d` : `${v} 天`
}

// 时长格式化：结束 - 开始，输出「X天X小时X分」
function diffText(start, end) {
  if (!start || !end) return '—'
  const t1 = new Date(String(start).replace('T', ' ').replace(/-/g, '/')).getTime()
  const t2 = new Date(String(end).replace('T', ' ').replace(/-/g, '/')).getTime()
  if (isNaN(t1) || isNaN(t2) || t2 < t1) return '—'
  const mins = Math.floor((t2 - t1) / 60000)
  const d = Math.floor(mins / 1440)
  const h = Math.floor((mins % 1440) / 60)
  const m = mins % 60
  if (locale.value === 'enUS') {
    return [d ? d + 'd' : '', h ? h + 'h' : '', (m || (!d && !h)) ? m + 'm' : ''].filter(Boolean).join(' ')
  }
  return [d ? d + '天' : '', h ? h + '小时' : '', (m || (!d && !h)) ? m + '分' : ''].filter(Boolean).join('')
}

// 验收时长 = 关单时间 - 最早（开始）验收时间
function acceptDuration(row) {
  return diffText(row.acceptanceStartTime, row.orderCloseTime)
}

// 上架时长 = 最晚上架时间 - 最早上架时间
function shelfDuration(row) {
  return diffText(row.earliestShelfTime, row.latestShelfTime)
}

// 飞驼 isEsti 映射：Y=计划（未实际发生），N=实际
function estiMap(row) {
  try { return JSON.parse(row.statusEsti || '{}') || {} } catch (e) { return {} }
}

// 当前状态：飞驼 currentStatus JSON，取中文/英文描述 + 时间
function currentStatusText(row) {
  try {
    const s = JSON.parse(row.currentStatus || '{}')
    if (!s || !s.eventCode) return ''
    const desc = locale.value === 'enUS'
      ? (s.descriptionEn || s.descriptionCn || '')
      : (s.descriptionCn || s.descriptionEn || '')
    const time = (s.eventTime || '').slice(0, 16)
    return [desc, time].filter(Boolean).join(' ')
  } catch (e) { return '' }
}

// 飞驼链路六节点（第一组）
// - isEsti=Y 的事件节点（提空柜/装船/提柜/还柜）显示为灰色计划节点
// - 预计到达：只有**真正装船**之后才亮色；未装船（loaddate 为空或 LOBD 为计划）一律灰色；
//   已实际到达(acdate)的记录始终亮色
// - 实际到达：只有真实到达（acdate=delivery.ata）才亮色，否则灰色
function freightNodes(row) {
  const esti = estiMap(row)
  const isPlan = code => String(esti[code] || '').toUpperCase() === 'Y'
  // 真正装船 = 有装船日期且该节点不是计划；已到港也视为已过装船阶段
  const shipped = (!!row.loaddate && !isPlan('LOBD')) || !!row.acdate
  return [
    { key: 'stsp', date: fmtDate(row.stspdate), labelKey: 'container.trackEmptyPickup', estimated: isPlan('STSP') },
    { key: 'load', date: fmtDate(row.loaddate), labelKey: 'container.trackLoaded', estimated: isPlan('LOBD') },
    { key: 'depart', date: fmtDate(row.departdate), labelKey: 'container.trackDeparture', estimated: isPlan('DLPT') },
    { key: 'plan', date: fmtDate(row.plandate), labelKey: 'container.trackEta', estimated: !row.plandate || !shipped, forecast: true },
    { key: 'actual', date: fmtDate(row.acdate), labelKey: 'container.trackAta', estimated: !row.acdate },
    { key: 'stcs', date: fmtDate(row.stcsdate), labelKey: 'container.trackPickup', estimated: isPlan('STCS') },
    { key: 'rcve', date: fmtDate(row.rcvedate), labelKey: 'container.trackReturn', estimated: isPlan('RCVE') },
  ]
}

// 物流链路五节点（第二组），日期+时间全部展示
function logisticsNodes(row) {
  return [
    { key: 'bill', date: fmtDate(row.billdate), fullDate: fmtDate(row.billdate), labelKey: 'container.trackOrderDate' },
    { key: 'accs', date: fmtDate(row.acceptanceStartTime), fullDate: fmtDateTime(row.acceptanceStartTime), labelKey: 'container.trackAcceptStart' },
    { key: 'accc', date: fmtDate(row.acceptanceCompleteTime), fullDate: fmtDateTime(row.acceptanceCompleteTime), labelKey: 'container.trackAcceptComplete' },
    { key: 'close', date: fmtDate(row.orderCloseTime), fullDate: fmtDateTime(row.orderCloseTime), labelKey: 'container.trackOrderClose' },
    { key: 'eshelf', date: fmtDate(row.earliestShelfTime), fullDate: fmtDateTime(row.earliestShelfTime), labelKey: 'container.trackEarliestShelf' },
    { key: 'lshelf', date: fmtDate(row.latestShelfTime), fullDate: fmtDateTime(row.latestShelfTime), labelKey: 'container.trackLatestShelf' },
  ]
}

const loading = ref(false)
const rows = ref<any[]>([])
const total = ref(0)
const filters = reactive({
  brand: '', forwarder: '', ship_co: '', cargotype: '', bl: '', container_no: '', status: '', delay: '', booking_cancelled: '', creator: '',
  page: 1, page_size: 20,
})
const dict = reactive({ brands: [], forwarders: [], shipCompanies: [], warehouses: [], pols: [], pods: [], cargotypes: [] })

// 状态下拉：只放业务阶段；“延误”已拆成独立的「是否延误」筛选
const statusOptions = computed(() => [
  { value: '在途', labelKey: 'container.statusTransit' },
  { value: '已到港', labelKey: 'container.statusArrived' },
  { value: '待提柜', labelKey: 'container.statusPickup' },
  { value: '已完成', labelKey: 'container.statusCompleted' },
])

function statusText(code) {
  const key = STATUS_KEY_MAP[code]
  return key ? t(key) : code
}

const formVisible = ref(false)
const editingId = ref(null)
const saving = ref(false)
const form = reactive<any>({})

const importVisible = ref(false)
const importing = ref(false)
const importFile = ref(null)
const syncingId = ref(null)
const logisticsingId = ref(null)
const resettingId = ref(null)

// 单条物流跟踪：按柜号+品牌查询 WMS 验收数据，回写三个时间字段后刷新
async function syncLogistics(row) {
  logisticsingId.value = row.id
  try {
    const res = await api.post(`/sync/logistics/${row.id}`)
    if (res.success) {
      ElMessage.success(t('container.logisticsOk', { n: Object.keys(res.fields || {}).length }))
      loadData()
    } else {
      ElMessage.warning(t('container.logisticsFail', { msg: res.message || '' }))
    }
  } catch (e) {
    // 拦截器已提示
  } finally {
    logisticsingId.value = null
  }
}

// 单条调用飞驼：先按提单号，失败按柜号+船公司+起运港，成功后刷新
async function syncRow(row) {
  syncingId.value = row.id
  try {
    const res = await api.post(`/sync/row/${row.id}`)
    if (res.success) {
      const mode = res.mode === 'containerNo' ? t('container.modeContainer') : t('container.modeBill')
      ElMessage.success(t('container.syncOk', { mode, n: Object.keys(res.fields || {}).length }))
      loadData()
    } else if (res.no_data) {
      // 飞驼订阅成功但暂无新数据（常见于已完成/已还柜的柜）：提示信息，不当作失败
      ElMessage.info(res.message || t('container.syncNoData'))
    } else {
      ElMessage.warning(t('container.syncFail', { msg: res.message || '' }))
    }
  } catch (e) {
    // 拦截器已提示
  } finally {
    syncingId.value = null
  }
}

// 重置：把 flag 从100改回0，恢复自动同步
async function resetFlag(row) {
  resettingId.value = row.id
  try {
    const res = await api.post(`/containers/${row.id}/reset-flag`)
    if (res.changed) {
      ElMessage.success(t('container.resetOk'))
      loadData()
    } else {
      ElMessage.info(t('container.resetNoop'))
    }
  } catch (e) {
    // 拦截器已提示
  } finally {
    resettingId.value = null
  }
}

onMounted(() => {
  loadDict()
  loadData()
  loadSyncStatus()
})

// 语言切换后重新加载字典（下拉 label 随语言变化）
watch(locale, () => { loadDict() })

async function loadDict() {
  const [common, f, s, w, pol, pod, c] = await Promise.all([
    loadCommonDicts(), api.get('/dict/forwarders'), api.get('/dict/ship-companies'),
    api.get('/dict/warehouses'), api.get('/dict/ports/pol'), api.get('/dict/ports/pod'),
    api.get('/dict/cargotypes'),
  ])
  dict.brands = common.brands
  dict.forwarders = f; dict.shipCompanies = s
  dict.warehouses = w; dict.pols = pol; dict.pods = pod
  // 货物类型字典 value 转成数字（0/1），否则 el-select 匹配不到 label，会直接显示 0/1
  dict.cargotypes = (c || []).map((d: any) => ({ value: Number(d.value), label: d.label }))
}

// 定时同步状态：显示「每 N 分钟 / 下次执行时间」，确认自动同步是否在跑
const syncStatus = ref<any>(null)
async function loadSyncStatus() {
  try {
    syncStatus.value = await api.get('/sync/status')
  } catch (e) {
    syncStatus.value = null
  }
}
// 后端给的是带时区的 ISO 时间，转成浏览器本地时间显示（月-日 时:分）
function fmtNext(v) {
  if (!v) return '—'
  const d = new Date(v)
  if (isNaN(d.getTime())) return String(v)
  const p = (n: number) => String(n).padStart(2, '0')
  return `${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

async function loadData() {
  loading.value = true
  try {
    const params = {}
    Object.keys(filters).forEach(k => {
      if (filters[k] !== '' && filters[k] !== null && filters[k] !== undefined) params[k] = filters[k]
    })
    const res = await api.get('/containers', { params })
    rows.value = res.items
    total.value = res.total
  } finally {
    loading.value = false
  }
}

function resetFilters() {
  Object.assign(filters, {
    brand: '', forwarder: '', ship_co: '', cargotype: '', bl: '', container_no: '', status: '', delay: '', booking_cancelled: '', creator: '', page: 1,
  })
  loadData()
}

function statusType(s) {
  return { '在途': 'primary', '延误': 'danger', '待提柜': 'warning', '已到港': 'success', '已完成': 'info' }[s] || 'info'
}

function openCreate() {
  editingId.value = null
  Object.keys(form).forEach(k => delete form[k])
  // 货物类型默认商品（可改）；序号由后端自动累加，表单不再录入
  Object.assign(form, { cargotype: 1 })
  formVisible.value = true
}

function openEdit(row) {
  editingId.value = row.id
  Object.assign(form, row)
  // 历史数据 cargotype 为空时按商品显示，允许修改
  if (form.cargotype === null || form.cargotype === undefined || form.cargotype === '') form.cargotype = 1
  formVisible.value = true
}

async function submitForm() {
  if (!form.brand) { ElMessage.warning(t('container.needBrand')); return }
  if (!form.container_no) { ElMessage.warning(t('container.needContainerNo')); return }
  saving.value = true
  try {
    const payload = { ...form }
    delete payload.id; delete payload.brand_name; delete payload.status
    delete payload.delay_days; delete payload.is_delay; delete payload.createtime; delete payload.period
    delete payload.creator; delete payload.modifier; delete payload.modifytime
    // 序号由系统维护：新增自动累加、编辑不改，提交时不带 sn
    delete payload.sn; delete payload.pol_name
    delete payload.stspdate; delete payload.loaddate; delete payload.plandate
    delete payload.acdate; delete payload.stcsdate; delete payload.rcvedate
    delete payload.plan_days; delete payload.actual_days
    if (editingId.value) {
      await api.put(`/containers/${editingId.value}`, payload)
      ElMessage.success(t('container.editSuccess'))
    } else {
      await api.post('/containers', payload)
      ElMessage.success(t('container.createSuccess'))
    }
    formVisible.value = false
    loadData()
  } catch (e) {} finally {
    saving.value = false
  }
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(t('container.deleteConfirm', { no: row.container_no }), t('common.tip'), { type: 'warning' })
    await api.delete(`/containers/${row.id}`)
    ElMessage.success(t('container.deleteSuccess'))
    loadData()
  } catch (e) {}
}

function openImport() { importVisible.value = true }
function onFileChange(file) { importFile.value = file.raw }

async function submitImport() {
  if (!importFile.value) { ElMessage.warning(t('container.needFile')); return }
  importing.value = true
  try {
    const fd = new FormData()
    fd.append('file', importFile.value)
    const res = await api.post('/containers/import', fd, { headers: { 'Content-Type': 'multipart/form-data' } })
    ElMessage.success(t('container.importResult', {
      imported: res.imported, skipped_duplicate: res.skipped_duplicate, skipped_invalid: res.skipped_invalid,
      updated_cargotype: res.updated_cargotype ?? 0, sheets: res.sheets ?? 1,
    }))
    if (res.errors?.length) {
      ElMessageBox.alert(res.errors.slice(0, 20).join('\n'), t('container.importTip'), { type: 'warning' })
    }
    importVisible.value = false
    loadData()
  } finally {
    importing.value = false
  }
}

function downloadTemplate() {
  window.open('/container-template.xlsx', '_blank')
}
</script>
