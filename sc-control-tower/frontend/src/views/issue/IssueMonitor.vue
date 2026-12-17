<template>
  <div class="list-page">
    <div class="stat-row">
      <div class="stat-item"><span class="stat-label">{{ t('issue.all') }}</span><b>{{ counts['全部'] || 0 }}</b></div>
      <div class="stat-item"><span class="stat-label">{{ t('issue.pending') }}</span><b class="warn">{{ counts['待处理'] || 0 }}</b></div>
      <div class="stat-item"><span class="stat-label">{{ t('issue.assigned') }}</span><b class="primary">{{ counts['已指派'] || 0 }}</b></div>
      <div class="stat-item"><span class="stat-label">{{ t('issue.processing') }}</span><b class="primary">{{ counts['处理中'] || 0 }}</b></div>
      <div class="stat-item"><span class="stat-label">{{ t('issue.verify') }}</span><b class="warn">{{ counts['待验证'] || 0 }}</b></div>
      <div class="stat-item"><span class="stat-label">{{ t('issue.closed') }}</span><b class="success">{{ counts['已关闭'] || 0 }}</b></div>
    </div>

    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('issue.no')">
          <el-input v-model="keyword" :placeholder="t('issue.searchPlaceholder')" clearable @keyup.enter="loadData" />
        </el-form-item>
        <el-form-item :label="t('issue.status')">
          <el-select v-model="status" clearable>
            <el-option v-for="s in [1,2,3,4,5,6]" :key="s" :label="statusName(s)" :value="s" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('issue.type')">
          <el-select v-model="issueType" clearable>
            <el-option :label="t('issue.requirement')" :value="1" />
            <el-option :label="t('issue.bug')" :value="2" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('issue.priority')">
          <el-select v-model="priority" clearable>
            <el-option v-for="p in [1,2,3,4]" :key="p" :label="priorityName(p)" :value="p" />
          </el-select>
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button @click="reset"><el-icon><RefreshRight /></el-icon> {{ t('common.reset') }}</el-button>
        <el-button v-action="'query'" type="primary" @click="loadData"><el-icon><Search /></el-icon> {{ t('common.search') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left" />
        <div class="table-toolbar-right">
          <el-tooltip :content="t('common.refresh')" placement="top">
            <span class="table-toolbar-icon" @click="loadData"><el-icon><Refresh /></el-icon></span>
          </el-tooltip>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%" @row-dblclick="(r) => openDetail(r.id)">
          <el-table-column prop="issue_no" :label="t('issue.no')" min-width="150" sortable />
          <el-table-column prop="issue_type_name" :label="t('issue.type')" width="80" align="center">
            <template #default="{ row }">
              <el-tag :type="row.issue_type === 2 ? 'danger' : 'primary'" size="small">{{ row.issue_type_name }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="title" :label="t('issue.title')" min-width="200" show-overflow-tooltip />
          <el-table-column prop="reporter_name" :label="t('issue.reporter')" min-width="120" show-overflow-tooltip />
          <el-table-column prop="module" :label="t('issue.module')" min-width="110" show-overflow-tooltip />
          <el-table-column prop="priority_name" :label="t('issue.priority')" width="80" align="center">
            <template #default="{ row }">
              <el-tag :type="priorityTag(row.priority)" size="small">{{ row.priority_name }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="status_name" :label="t('issue.status')" width="95" align="center">
            <template #default="{ row }">
              <el-tag :type="statusTag(row.status)" size="small">{{ row.status_name }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="assignee_name" :label="t('issue.assignee')" min-width="120" show-overflow-tooltip />
          <el-table-column prop="created_time" :label="t('issue.createdTime')" min-width="155" sortable />
          <el-table-column :label="t('issue.action')" width="130" fixed="right" align="center">
            <template #default="{ row }">
              <el-tooltip :content="t('issue.view')" placement="top">
                <el-button link class="op-btn" @click="openDetail(row.id)"><el-icon><View /></el-icon></el-button>
              </el-tooltip>
              <el-button v-action="'assign'" v-if="[1,2,3].includes(row.status)" link type="success" size="small" @click="openDetail(row.id)">{{ t('issue.assign') }}</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="pager">
        <el-pagination
          v-model:current-page="page" v-model:page-size="pageSize"
          :total="total" :page-sizes="[20, 50, 100, 200]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadData" @current-change="loadData"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Search, RefreshRight, Refresh, View } from '@element-plus/icons-vue'
import { useIssueList } from '../../composables/useIssueList'

const { t, rows, total, page, pageSize, loading, keyword, status, issueType, priority,
  counts, loadData, reset, openDetail, statusName, priorityName, priorityTag, statusTag } = useIssueList('monitor')
</script>

<style scoped>
.stat-row { display: flex; gap: 10px; margin-bottom: 12px; flex-shrink: 0; flex-wrap: wrap; }
.stat-item { flex: 1; min-width: 110px; background: #fff; border: 1px solid #ebeef5; border-radius: 6px; padding: 10px 14px; display: flex; flex-direction: column; gap: 4px; }
.stat-label { color: #909399; font-size: 12px; }
.stat-item b { font-size: 20px; font-weight: 600; color: #303133; }
.stat-item b.warn { color: #e6a23c; }
.stat-item b.primary { color: #409eff; }
.stat-item b.success { color: #67c23a; }
html.dark .stat-item { background: #141414; border-color: #303133; }
</style>
