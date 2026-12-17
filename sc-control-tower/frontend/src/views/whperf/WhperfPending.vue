<template>
  <div class="list-page">
    <div class="table-card pending-card">
      <div class="pending-head">
        <el-icon class="ph-icon"><Tools /></el-icon>
        <div>
          <div class="ph-title">{{ meta.zh }}</div>
          <div class="ph-sub">{{ meta.en }}</div>
        </div>
        <el-tag type="warning" effect="plain" style="margin-left:auto">{{ wt('开发中 · 待确认', 'In progress · Pending') }}</el-tag>
      </div>
      <el-divider />
      <p class="ph-desc">{{ isZh ? meta.descZh : meta.descEn }}</p>
      <div class="ph-block">
        <div class="ph-block-title">{{ wt('依赖的待确认项', 'Pending dependencies') }}</div>
        <ul class="pending">
          <li v-for="(p, i) in (isZh ? meta.itemsZh : meta.itemsEn)" :key="i">{{ p }}</li>
        </ul>
      </div>
      <el-alert type="info" :closable="false" show-icon
        :title="wt('本页所需明细表/业务规则确认并建表后即可开发启用。','This page will be enabled once the required detail tables and rules are confirmed and created.')" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Tools } from '@element-plus/icons-vue'
import { useWt } from './useWt'
import { useAppStore } from '../../stores/app'

const { wt, isZh } = useWt()
const appStore = useAppStore()
// 当前菜单路径形如 /whperf/team，取末段作为页面标识
const pageKey = computed(() => String(appStore.activePath || '/whperf/summary').split('/').filter(Boolean).pop() || 'summary')

const DICT: Record<string, any> = {
  team: {
    zh: '小组与成员', en: 'Teams & Members',
    descZh: '每日在 PDA 端设置作业小组并绑定成员，PC 端提供查询与异常调整。',
    descEn: 'Set work groups and bind members on PDA daily; PC side provides query and exception adjustment.',
    itemsZh: ['小组绑定人员名单来源（PDA 接口 / 导入）', '各岗位组类型（验收组/上架组/扫描组/补货组）与成员关系表', '每日快照 vs 实时调整的生效口径'],
    itemsEn: ['Source of member binding (PDA API / import)', 'Group types per post & member relation table', 'Daily snapshot vs real-time adjustment rule'],
  },
  attendance: {
    zh: '考勤与月度系数', en: 'Attendance & Monthly Factor',
    descZh: '每月导入员工考勤，按制度计算「资格×积分兑现」月度绩效系数。',
    descEn: 'Import attendance monthly; compute monthly performance factor (eligibility × points ratio).',
    itemsZh: ['考勤 CSV 真实字段模板', '月度积分来源（手工/按 WH002/WH003 扣分明细自动算）', '试用期/请假/缺勤归零的判定边界与小数位'],
    itemsEn: ['Real attendance CSV template', 'Monthly points source (manual / auto from WH002/WH003)', 'Zero-out rules and decimal precision'],
  },
  workload: {
    zh: '作业量采集', en: 'Workload Collection',
    descZh: '系统自动从 WMS 取各岗位作业量（柜数/库位/Pcs/Boxes），复用现有员工绩效取数逻辑。',
    descEn: 'Auto-collect workload from WMS (containers/locations/pcs/boxes), reusing existing logic.',
    itemsZh: ['各岗位作业量 SQL 与取数时点', '组岗成员参与量采集口径（一柜多人）', 'Receving/Putaway 计费维度、Delivery 计费主体'],
    itemsEn: ['Workload SQL & timing per post', 'Group member contribution collection (multi-person per container)', 'Billing dimension for Receving/Putaway, subject for Delivery'],
  },
  'payroll-confirm': {
    zh: '工资发放与归档', en: 'Payroll Run & Archive',
    descZh: '按测算结果确认发放并归档当月工资，锁定期间。',
    descEn: 'Confirm and archive monthly payroll based on calculation, lock the period.',
    itemsZh: ['发放审批流与权限', '归档快照字段（单价/系数/明细）', '冲正/回滚口径'],
    itemsEn: ['Approval flow & permissions', 'Archive snapshot fields', 'Reversal/rollback rule'],
  },
  'payroll-detail': {
    zh: '工资明细', en: 'Payroll Detail',
    descZh: '查询个人工资明细：基本工资 + 岗位工资 + 绩效金额。',
    descEn: 'Query personal payroll detail: base + position wage + performance.',
    itemsZh: ['明细字段与三语显示', '导出格式', '与发放归档的关联'],
    itemsEn: ['Detail fields & i18n', 'Export format', 'Link to payroll archive'],
  },
  summary: {
    zh: '汇总分析', en: 'Summary Analysis',
    descZh: '按 BU / 岗位 / 期间汇总绩效池、岗位工资、绩效金额与人数，含图表。',
    descEn: 'Aggregate pool, position wage, performance and headcount by BU/post/period with charts.',
    itemsZh: ['统计维度与口径', '图表类型与导出', '与历史金额（Jan-Oct）的对接'],
    itemsEn: ['Aggregation dimensions', 'Chart types & export', 'Link to historical amounts (Jan-Oct)'],
  },
  audit: {
    zh: '审计与期间', en: 'Audit & Period',
    descZh: '期间管理（草稿/已确认/已锁定）与操作审计留痕。',
    descEn: 'Period states (draft/confirmed/locked) and operation audit trail.',
    itemsZh: ['期间状态流转规则', '审计留痕字段', '重算/解锁权限'],
    itemsEn: ['Period state transitions', 'Audit trail fields', 'Recalc/unlock permissions'],
  },
}

const meta = computed(() => DICT[pageKey.value] || DICT.summary)
</script>

<style scoped>
.pending-card { padding: 20px 24px; }
.pending-head { display: flex; align-items: center; gap: 12px; }
.ph-icon { font-size: 26px; color: var(--el-color-warning); }
.ph-title { font-size: 18px; font-weight: 600; }
.ph-sub { font-size: 12px; color: var(--el-text-color-secondary); }
.ph-desc { font-size: 13px; color: var(--el-text-color-regular); line-height: 1.8; margin: 6px 0 12px; }
.ph-block-title { font-weight: 600; font-size: 13px; margin-bottom: 6px; }
.pending { margin: 0 0 14px; padding-left: 18px; font-size: 13px; line-height: 1.9; color: var(--el-text-color-regular); }
</style>
