<template>
  <div class="list-page">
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
          <el-table-column prop="title" :label="t('issue.title')" min-width="220" show-overflow-tooltip />
          <el-table-column prop="reporter_name" :label="t('issue.reporter')" min-width="130" show-overflow-tooltip />
          <el-table-column prop="priority_name" :label="t('issue.priority')" width="80" align="center">
            <template #default="{ row }">
              <el-tag :type="priorityTag(row.priority)" size="small">{{ row.priority_name }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="status_name" :label="t('issue.status')" width="100" align="center">
            <template #default="{ row }">
              <el-tag :type="statusTag(row.status)" size="small">{{ row.status_name }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="assigned_time" :label="t('issue.assignedTime')" min-width="155" sortable />
          <el-table-column prop="created_time" :label="t('issue.createdTime')" min-width="155" sortable />
          <el-table-column :label="t('issue.action')" width="90" fixed="right" align="center">
            <template #default="{ row }">
              <el-tooltip :content="t('issue.view')" placement="top">
                <el-button link class="op-btn" @click="openDetail(row.id)"><el-icon><View /></el-icon></el-button>
              </el-tooltip>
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

const { t, rows, total, page, pageSize, loading, keyword, status, issueType,
  loadData, reset, openDetail, statusName, priorityTag, statusTag } = useIssueList('assigned')
</script>
