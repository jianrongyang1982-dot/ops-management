<template>
  <div class="mms-otb-page">
    <div class="mms-head">
      <div>
        <div class="mms-title">{{ t('otbPlan.mms.title') }}</div>
        <div class="mms-sub">{{ t('otbPlan.mms.sub') }}</div>
      </div>
      <div class="mms-head-actions">
        <el-button size="small" @click="load">{{ t('otbPlan.common.refresh') }}</el-button>
        <el-button size="small" @click="doReset">{{ t('otbPlan.mms.btnReset') }}</el-button>
        <el-button size="small" type="primary" @click="doPublish">{{ t('otbPlan.mms.btnPublish') }}</el-button>
        <span class="mms-version">{{ t('otbPlan.mms.draftVer', { n: state?.versionNo || 0 }) }}</span>
      </div>
    </div>

    <div class="mms-tabs">
      <button :class="{ act: activeTab === 'p1' }" @click="activeTab = 'p1'">{{ t('otbPlan.mms.tab1') }}</button>
      <button :class="{ act: activeTab === 'p2' }" @click="activeTab = 'p2'">{{ t('otbPlan.mms.tab2') }}</button>
      <button :class="{ act: activeTab === 'p3' }" @click="activeTab = 'p3'">{{ t('otbPlan.mms.tab3') }}</button>
    </div>

    <div v-if="loading" class="mms-loading">{{ t('otbPlan.mms.loading') }}</div>

    <template v-else-if="state">
      <!-- ============ 页签① 门店销售目标 ============ -->
      <section v-show="activeTab === 'p1'" class="mms-pane">
        <div class="mms-bar">
          <div>
            <div class="mms-bartitle">{{ t('otbPlan.mms.p1Title') }}</div>
            <div class="mms-bardesc">{{ t('otbPlan.mms.p1Desc') }}</div>
          </div>
          <div>
            <el-button size="small" @click="doStoreDemo">{{ t('otbPlan.mms.btnStoreDemo') }}</el-button>
            <el-button size="small" @click="doStoreScreenshot">{{ t('otbPlan.mms.btnStoreShot') }}</el-button>
          </div>
        </div>
        <div class="mms-kpis">
          <div class="mms-kpi"><span>{{ t('otbPlan.mms.kStores') }}</span><b>{{ doc.storeTargets?.length || 0 }}</b></div>
          <div class="mms-kpi"><span>{{ t('otbPlan.mms.kAnnual') }}</span><b>{{ kpis.chK1 }}</b></div>
          <div class="mms-kpi"><span>{{ t('otbPlan.mms.kQ1') }}</span><b>{{ kpis.chQ?.[0] }}</b></div>
          <div class="mms-kpi"><span>{{ t('otbPlan.mms.kQ34') }}</span><b>{{ num1(kpis.chQ?.[2]) + num1(kpis.chQ?.[3]) }}</b></div>
        </div>
        <div class="mms-scroll">
          <table class="mms-grid">
            <thead>
              <tr><th>{{ t('otbPlan.mms.hShopId') }}</th><th>{{ t('otbPlan.mms.hShopName') }}</th><th>{{ t('otbPlan.mms.hCountry') }}</th><th>{{ t('otbPlan.mms.hRegion') }}</th><th>{{ t('otbPlan.mms.hCountryGroup') }}</th><th v-for="m in MONTHS" :key="m">{{ m }}</th></tr>
            </thead>
            <tbody>
              <tr v-for="(store, i) in seedStores" :key="store.id">
                <td class="lbl">{{ store.id }}</td><td>{{ store.nm }}</td><td>{{ store.ctry }}</td>
                <td>{{ store.reg }}</td><td>UAE+BH+OM</td>
                <td v-for="(m, j) in MONTHS" :key="m" class="yin">
                  <input :value="doc.storeTargets?.[i]?.[j]" @input="editCell('store', `${i}-${j}`, val($event))" />
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- ============ 页签② OTB TTL 推导 ============ -->
      <section v-show="activeTab === 'p2'" class="mms-pane">
        <div class="mms-card hl">
          <div class="mms-bar">
            <div>
              <div class="mms-bartitle">{{ t('otbPlan.mms.p2Title') }}</div>
              <div class="mms-bardesc">{{ t('otbPlan.mms.p2Desc') }}</div>
            </div>
            <span class="mms-tag ok">{{ t('otbPlan.mms.tagFinance') }}</span>
          </div>
          <div class="mms-kpis chips">
            <div class="mms-kpi"><span>{{ t('otbPlan.mms.kpi1') }}</span><b>{{ kpis.chK1 }}</b></div>
            <div class="mms-kpi"><span>{{ t('otbPlan.mms.kpi2') }}</span><b>{{ kpis.chK3 }}</b></div>
            <div class="mms-kpi"><span>{{ t('otbPlan.mms.kpi3') }}</span><b>{{ kpis.chK4 }}</b></div>
            <div class="mms-kpi main"><span>{{ t('otbPlan.mms.kpi4') }}</span><b>{{ kpis.chK5 }}</b></div>
          </div>

          <div class="mms-subtitle">{{ t('otbPlan.mms.step1') }}</div>
          <div class="mms-scroll">
            <table class="mms-grid">
              <thead><tr><th>{{ t('otbPlan.mms.hCountry') }}</th><th>{{ t('otbPlan.mms.hCurrency') }}</th><th>{{ t('otbPlan.mms.hRate') }}</th><th>{{ t('otbPlan.mms.hTax') }}</th><th v-for="m in MONTHS" :key="m">{{ m }}</th><th>{{ t('otbPlan.mms.hAnnualAed') }}</th></tr></thead>
              <tbody>
                <tr v-for="(r, i) in fx.rows" :key="r.c">
                  <td class="lbl">{{ r.c }}</td><td>{{ r.cur }}</td>
                  <td class="yin"><input :value="r.rate" @input="editCell('fx', `${i}-rate`, val($event))" /></td>
                  <td class="yin"><input :value="r.tax" @input="editCell('fx', `${i}-tax`, val($event))" /></td>
                  <td v-for="(v, j) in r.m" :key="j" class="num derived">{{ fmt1(v) }}</td>
                  <td class="sum">{{ fmt1(r.aed) }}</td>
                </tr>
                <tr class="total"><td colspan="4">{{ t('otbPlan.mms.total') }}</td><td v-for="(v, j) in fx.m" :key="j" class="sum">{{ fmt1(v) }}</td><td class="sum">{{ fmt1(fx.aed) }}</td></tr>
              </tbody>
            </table>
          </div>

          <div class="mms-subtitle">{{ t('otbPlan.mms.step2') }}</div>
          <div class="mms-switch">
            <button v-for="q in 5" :key="q" :class="{ act: chainQ === q - 1 }" @click="chainQ = q - 1">
              {{ q === 1 ? t('otbPlan.mms.fullYear') : `Q${q - 1} · ${['JAN–MAR','APR–JUN','JUL–SEP','OCT–DEC'][q - 2]}` }}
            </button>
          </div>
          <div class="mms-kpis chips">
            <div v-for="q in 4" :key="q" class="mms-kpi" :class="{ main: chainQ === q }"><span>{{ t('otbPlan.mms.qTotal', { q }) }}</span><b>{{ kpis.chQ?.[q - 1] }}</b></div>
          </div>
          <div class="mms-scroll">
            <table class="mms-grid">
              <colgroup><col v-for="c in step2GridCols" :key="c.k" :style="{ width: c.w }" /></colgroup>
              <thead>
                <tr>
                  <th rowspan="2">{{ t('otbPlan.mms.hCategory') }}</th>
                  <th :colspan="qlist.length" class="g2">{{ t('otbPlan.mms.grpShare') }}</th>
                  <th rowspan="2">{{ t('otbPlan.mms.hAnnualSales') }}</th>
                  <th v-for="q in qlist" :key="q" :colspan="4" class="q">Q{{ q + 1 }}</th>
                </tr>
                <tr>
                  <th v-for="q in qlist" :key="q" class="g2">Q{{ q + 1 }}</th>
                  <th v-for="q in qlist" :key="q" class="q">{{ t('otbPlan.mms.hSummary') }}</th>
                  <template v-for="q in qlist" :key="`m${q}`"><th v-for="j in 3" :key="j">{{ MONTHS[q * 3 + j] }}</th></template>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(r, i) in sales.rows" :key="r.n">
                  <td class="lbl">{{ r.n }}</td>
                  <td v-for="q in qlist" :key="q" class="yin">
                    <input :value="r.shareQ?.[q]" @input="editCell('chain2', `${i}-${q}`, val($event))" />
                  </td>
                  <td class="num">{{ fmt1(r.annual) }}</td>
                  <template v-for="q in qlist" :key="`v${q}`">
                    <td class="sum">{{ fmt1(r.q[q]) }}</td>
                    <td v-for="j in 3" :key="j" class="sum">{{ fmt1(r.m[q * 3 + j]) }}</td>
                  </template>
                </tr>
                <tr class="total">
                  <td>{{ t('otbPlan.mms.catTotal') }}</td>
                  <td v-for="q in qlist" :key="q" class="qshare">100.00%</td>
                  <td class="sum">{{ fmt1(sales.sumTtl) }}</td>
                  <template v-for="q in qlist" :key="q"><td class="sum">{{ fmt1(sales.sumQ[q]) }}</td><td colspan="3" class="sum"></td></template>
                </tr>
              </tbody>
            </table>
          </div>

          <div class="mms-subtitle">{{ t('otbPlan.mms.step35') }}</div>
          <div class="mms-switch chain3bar">
            <button v-for="q in 5" :key="q" :class="{ act: chain3Q === q - 1 }" @click="setChain3Q(q - 1)">
              {{ q === 1 ? t('otbPlan.mms.fullYear') : `Q${q - 1} · ${['JAN–MAR','APR–JUN','JUL–SEP','OCT–DEC'][q - 2]}` }}
            </button>
          </div>

          <div class="mms-subtitle">{{ t('otbPlan.mms.tableATitle') }}<span class="mms-tag new">{{ t('otbPlan.mms.tagNewEdit') }}</span></div>
          <div class="mms-scroll">
            <table class="mms-grid">
              <thead>
                <tr><th rowspan="2">{{ t('otbPlan.mms.hCategory') }}</th><th :colspan="q3list.length">{{ t('otbPlan.mms.hNewRatio') }}</th><th rowspan="2">{{ t('otbPlan.mms.hAnnualNewBuy') }}</th><th rowspan="2">{{ t('otbPlan.mms.hDiffTotal') }}</th><th v-for="q in q3list" :key="q" :colspan="6">{{ t('otbPlan.mms.qAlloc', { q: q + 1 }) }}</th></tr>
                <tr>
                  <th v-for="q in q3list" :key="q">Q{{ q + 1 }}</th>
                  <template v-for="q in q3list" :key="`a${q}`"><th>{{ t('otbPlan.mms.hPurchaseTotal') }}</th><th>{{ t('otbPlan.mms.hMonthSum') }}</th><th v-for="j in 3" :key="j">{{ MONTHS[q * 3 + j] }}</th><th>{{ t('otbPlan.mms.hDiff') }}</th></template>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(r, i) in buy.rows" :key="r.n">
                  <td class="lbl">{{ r.n }}</td>
                  <td v-for="q in q3list" :key="q" class="yin"><input :value="r.ratioQ[q]" @input="editCell('chain3RatioQ', `${i}-${q}`, val($event))" /></td>
                  <td class="sum">{{ fmt1(r.newBuy) }}</td>
                  <td class="num">{{ fmt1(num1(r.newBuy) - sumOf(r.qNewBuy)) }}</td>
                  <template v-for="q in q3list" :key="`b${q}`">
                    <td class="yin"><input :value="r.qNewBuy[q]" @input="editCell('newBuy', `q-${i}-${q}`, val($event))" /></td>
                    <td class="sum">{{ fmt1(r.qNewBuy[q]) }}</td>
                    <td v-for="j in 3" :key="j" class="yin"><input :value="r.mNewBuy[q * 3 + j]" @input="editCell('newBuy', `m-${i}-${q * 3 + j}`, val($event))" /></td>
                    <td class="num">{{ fmt1(r.qDiffNewBuy[q]) }}</td>
                  </template>
                </tr>
                <tr class="total">
                  <td>{{ t('otbPlan.mms.total') }}</td>
                  <td v-for="q in q3list" :key="q">{{ sumOf(buy.rows.map(r => r.ratioQ[q])).toFixed(2) }}%</td>
                  <td class="sum">{{ fmt1(buy.newBuy) }}</td><td></td>
                  <template v-for="q in q3list" :key="q"><td class="sum">{{ fmt1(buy.sumQNewBuy[q]) }}</td><td class="sum">{{ fmt1(buy.sumQNewBuy[q]) }}</td><td v-for="j in 3" :key="j" class="sum">{{ fmt1(buy.sumMNewBuy[q * 3 + j]) }}</td><td></td></template>
                </tr>
              </tbody>
            </table>
          </div>

          <div class="mms-subtitle">{{ t('otbPlan.mms.tableBTitle') }}<span class="mms-tag new">{{ t('otbPlan.mms.tagMonthlyEdit') }}</span></div>
          <div class="mms-switch chain3bar">
            <button v-for="q in 5" :key="q" :class="{ act: chain3Q === q - 1 }" @click="setChain3Q(q - 1)">
              {{ q === 1 ? t('otbPlan.mms.fullYear') : `Q${q - 1}` }}
            </button>
          </div>
          <div class="mms-scroll">
            <table class="mms-grid">
              <thead>
                <tr><th rowspan="2">{{ t('otbPlan.mms.hCategory') }}</th><th :colspan="q3list.length">{{ t('otbPlan.mms.hOldRatio') }}</th><th rowspan="2">{{ t('otbPlan.mms.hAnnualOldBuy') }}</th><th v-for="q in q3list" :key="q" :colspan="5">{{ t('otbPlan.mms.qAlloc', { q: q + 1 }) }}</th></tr>
                <tr>
                  <th v-for="q in q3list" :key="q" class="g2">Q{{ q + 1 }}</th>
                  <template v-for="q in q3list" :key="`b${q}`"><th>{{ t('otbPlan.mms.hPurchaseTotal') }}</th><th>{{ t('otbPlan.mms.hMonthSum') }}</th><th v-for="j in 3" :key="j">{{ MONTHS[q * 3 + j] }}</th></template>
                </tr>
              </thead>
              <tbody>
                <tr v-for="r in buy.rows" :key="r.n">
                  <td class="lbl">{{ r.n }}</td>
                  <td v-for="q in q3list" :key="q" class="num derived">{{ (100 - r.ratioQ[q]).toFixed(2) }}%</td>
                  <td class="sum">{{ fmt1(r.oldBuy) }}</td>
                  <template v-for="q in q3list" :key="`c${q}`">
                    <td class="yin"><input :value="r.qOldBuy[q]" @input="editCell('oldBuy', `q-${buy.rows.indexOf(r)}-${q}`, val($event))" /></td>
                    <td class="sum">{{ fmt1(r.qmOldBuy[q]) }}</td>
                    <td v-for="j in 3" :key="j" class="yin"><input :value="r.mOldBuy[q * 3 + j]" @input="editCell('oldBuy', `m-${buy.rows.indexOf(r)}-${q * 3 + j}`, val($event))" /></td>
                  </template>
                </tr>
                <tr class="total"><td>{{ t('otbPlan.mms.total') }}</td><td v-for="q in q3list" :key="q"></td><td class="sum">{{ fmt1(buy.oldBuy) }}</td><template v-for="q in q3list" :key="q"><td class="sum">{{ fmt1(buy.sumQOldBuy[q]) }}</td><td class="sum">{{ fmt1(buy.sumQOldBuy[q]) }}</td><td v-for="j in 3" :key="j" class="sum">{{ fmt1(buy.sumMOldBuy[q * 3 + j]) }}</td></template></tr>
              </tbody>
            </table>
          </div>

          <div class="mms-bar ownerbar">
            <div>
              <div class="mms-bartitle">{{ t('otbPlan.mms.ownerTitle') }}</div>
              <div class="mms-bardesc">{{ t('otbPlan.mms.ownerDesc') }}</div>
            </div>
            <div class="owner-actions">
              <span>{{ t('otbPlan.mms.currentOwner') }}</span>
              <el-select v-model="currentOwner" size="small" style="width:170px">
                <el-option v-for="o in ownerOptions" :key="o.usercode" :label="o.userName || o.user_name || o.usercode" :value="o.userName || o.user_name || o.usercode" />
              </el-select>
              <span class="mms-muted">{{ ownerCategories.join('、') || t('otbPlan.mms.noOwnerCats') }}</span>
            </div>
          </div>

          <div class="mms-subtitle">{{ t('otbPlan.mms.tableCTitle') }}<span class="mms-tag ok">{{ t('otbPlan.mms.tagDerived') }}</span></div>
          <div class="mms-switch chain3bar">
            <button v-for="q in 5" :key="q" :class="{ act: chain3Q === q - 1 }" @click="setChain3Q(q - 1)">
              {{ q === 1 ? t('otbPlan.mms.fullYear') : `Q${q - 1}` }}
            </button>
          </div>
          <div class="mms-scroll">
            <table class="mms-grid">
              <thead>
                <tr><th rowspan="2">{{ t('otbPlan.mms.hCategory') }}</th><th rowspan="2">{{ t('otbPlan.mms.hAnnualTotal') }}</th><th v-for="q in q3list" :key="q" :colspan="chain3Q === 0 ? 4 : 5">{{ t('otbPlan.mms.qAlloc', { q: q + 1 }) }}</th></tr>
                <tr><template v-for="q in q3list" :key="q"><th>{{ t('otbPlan.mms.hPurchaseTotal') }}</th><th v-for="j in 3" :key="j">{{ MONTHS[q * 3 + j] }}</th><th v-if="chain3Q !== 0">{{ t('otbPlan.mms.allocate') }}</th></template></tr>
              </thead>
              <tbody>
                <tr v-for="r in buy.rows" :key="r.n">
                  <td class="lbl">{{ r.n }}</td><td class="sum">{{ fmt1(r.total) }}</td>
                  <template v-for="q in q3list" :key="q">
                    <td class="sum">{{ fmt1(r.qTotal[q]) }}</td>
                    <td v-for="j in 3" :key="j" class="sum">{{ fmt1(r.mTotal[q * 3 + j]) }}</td>
                    <td v-if="chain3Q !== 0" class="alloc">
                      <el-button size="small" type="primary" :disabled="!canAllocate(r.n)" @click="doAllocate(r.n)">{{ t('otbPlan.mms.allocate') }}</el-button>
                    </td>
                  </template>
                </tr>
                <tr class="total"><td>{{ t('otbPlan.mms.total') }}</td><td class="sum">{{ fmt1(buy.total) }}</td><template v-for="q in q3list" :key="q"><td class="sum">{{ fmt1(buy.sumQTotal[q]) }}</td><td v-for="j in 3" :key="j" class="sum">{{ fmt1(buy.sumMTotal[q * 3 + j]) }}</td><td v-if="chain3Q !== 0"></td></template></tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <!-- ============ 页签③ 品类规划 ============ -->
      <section v-show="activeTab === 'p3'" class="mms-pane">
        <div class="mms-card">
          <div class="mms-bar">
            <div>
              <div class="mms-bartitle">{{ t('otbPlan.mms.p3Title') }}</div>
              <div class="mms-bardesc">{{ t('otbPlan.mms.p3Desc') }}</div>
            </div>
            <span class="mms-tag ok">{{ t('otbPlan.mms.tagCategory') }}</span>
          </div>
          <div class="mms-scroll">
            <table class="mms-grid">
              <thead><tr><th colspan="4" class="g3">{{ t('otbPlan.mms.h3c') }}</th></tr><tr><th>{{ t('otbPlan.mms.hKeySub') }}</th><th>{{ t('otbPlan.mms.hStrategy') }}</th><th>{{ t('otbPlan.mms.hMustDev') }}</th><th>{{ t('otbPlan.mms.hAddSub') }}</th></tr></thead>
              <tbody>
                <tr v-for="(r, i) in doc.model2?.strategy3 || []" :key="i">
                  <td class="yin"><input :value="r[0]" @input="editCell('model2', `strategy3-${i}-0`, val($event))" /></td>
                  <td class="sum">{{ t('otbPlan.mms.keyPoint') }}</td>
                  <td class="yin"><input :value="r[2]" @input="editCell('model2', `strategy3-${i}-2`, val($event))" /></td>
                  <td class="yin"><input :value="r[3]" @input="editCell('model2', `strategy3-${i}-3`, val($event))" /></td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div class="mms-card info">{{ t('otbPlan.mms.infoCat') }}<b>{{ doc.carry?.cat }}</b> · {{ t('otbPlan.mms.infoCatDesc') }}</div>

        <div class="mms-card" id="catRuleCard">
          <div class="mms-bar">
            <div>
              <div class="mms-bartitle">{{ t('otbPlan.mms.ruleTitle') }}</div>
              <div class="mms-bardesc">{{ t('otbPlan.mms.ruleDesc') }}</div>
            </div>
            <span class="mms-tag new">{{ t('otbPlan.mms.tagShot') }}</span>
          </div>

          <div class="mms-otbkpis" @click="toggleUnit">
            <div class="mms-otbkpi carry">
              <span class="no">C</span>
              <span class="k">{{ derived.carry?.text }}</span>
              <b>{{ kv(derived.carry?.amt) }}</b><span class="u">{{ unitLabel }}</span>
            </div>
            <div class="mms-otbkpi">
              <span class="no">1</span><span class="k">{{ t('otbPlan.mms.mk1') }}</span>
              <b>{{ kv(m2.kpis?.ttl) }}</b><span class="u">{{ unitLabel }}</span>
            </div>
            <div class="mms-otbkpi">
              <span class="no">2</span><span class="k">{{ t('otbPlan.mms.mk2') }}</span>
              <b>{{ kv(m2.kpis?.allocated) }}</b><span class="u">{{ unitLabel }}</span>
            </div>
            <div class="mms-otbkpi rest">
              <span class="no">3</span><span class="k">{{ t('otbPlan.mms.mk3') }}</span>
              <b>{{ kv(m2.kpis?.rest) }}</b><span class="u">{{ unitLabel }}</span>
            </div>
          </div>

          <div class="mms-filters">
            <el-button size="small" @click="doCarry">{{ t('otbPlan.mms.btnCarry') }}</el-button>
            <span>{{ t('otbPlan.mms.fCategory') }}</span><b>{{ doc.carry?.cat }}</b>
            <span>{{ t('otbPlan.mms.fQuarter') }}</span><b>Q{{ doc.carry?.q }}</b>
            <span>{{ t('otbPlan.mms.fMonth') }}</span><b>{{ m2.quarterMonths?.join('/') }}</b>
            <span>{{ t('otbPlan.mms.fGroup') }}</span><el-select v-model="filters.group" size="small" clearable style="width:150px"><el-option v-for="v in uniq('group')" :key="v" :label="v" :value="v" /></el-select>
            <span>{{ t('otbPlan.mms.fSubsub') }}</span><el-select v-model="filters.subsub" size="small" clearable style="width:160px"><el-option v-for="v in uniq('subsub')" :key="v" :label="v" :value="v" /></el-select>
            <el-checkbox v-model="onlyTTL" size="small">{{ t('otbPlan.mms.onlyTtl') }}</el-checkbox>
            <el-checkbox v-model="enVisible" size="small">{{ t('otbPlan.mms.enCats') }}</el-checkbox>
          </div>

          <div class="mms-scroll mms-m2scroll">
            <table class="mms-grid m2">
              <colgroup><col style="width:120px"><col v-for="c in cols" :key="c.i" :style="{ width: colWidth(c.i) }"></colgroup>
              <thead>
                <tr><th v-for="g in headerGroups" :key="g.name" :colspan="g.n" class="g3">{{ g.name }}</th></tr>
                <tr><th v-for="c in cols" :key="c.i">{{ c.label }}</th></tr>
              </thead>
              <tbody>
                <tr v-for="r in visibleM2Rows" :key="r.index" :class="r.type">
                  <template v-for="c in cols" :key="c.i">
                    <td v-if="typeof c.i === 'string' && c.i.startsWith('en')" class="en">{{ r.en?.[Number(c.i.slice(2))] }}</td>
                    <td v-else-if="cellKeyOf(r, c.i)" class="yin">
                      <input :value="cellValueOf(r, c.i)" :style="{ width: inputWidth(c.i) }" @input="editCell('model2', String(cellKeyOf(r, c.i)), val($event))" />
                    </td>
                    <td v-else :class="cellClass(r, c.i)">{{ cellValueOf(r, c.i) }}</td>
                  </template>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="mms-note">{{ t('otbPlan.mms.m2Note') }}</div>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useI18n } from 'vue-i18n'
import mmsOtbApi from '../../api/mmsOtbTarget'

const { t } = useI18n()

const MONTHS = ['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC']
const SEED_STORES = [
  { id: 'CA66001', nm: 'LiBo 1', ctry: 'UAE', reg: '大区1' },
  { id: 'CA66002', nm: 'LiBo 2', ctry: 'UAE', reg: '大区2' },
  { id: 'CA66003', nm: 'LiBo 3', ctry: 'UAE', reg: '大区3' },
  { id: 'CA66004', nm: 'LiBo 4', ctry: 'UAE', reg: '大区4' },
  { id: 'CA66005', nm: 'LiBo 5', ctry: 'UAE', reg: '大区5' },
  { id: 'CA66006', nm: 'LiBo 1 巴林', ctry: '巴林', reg: '全国' },
  { id: 'CA66007', nm: 'LiBo 1 阿联酋', ctry: '阿联酋', reg: '全国' },
  { id: 'CA66008', nm: 'LiBo 1 阿曼', ctry: '阿曼', reg: '全国' },
]

const state = ref<any>(null)
const loading = ref(false)
const activeTab = ref('p1')
const chainQ = ref(0)
const chain3Q = ref(0)
const unit = ref<'AED' | 'wan'>('AED')
const enVisible = ref(false)
const onlyTTL = ref(false)
const filters = ref({ group: '', subsub: '' })
const currentOwner = ref('')
const owners = ref<any[]>([])
const seedStores = SEED_STORES

const doc = computed<any>(() => state.value?.doc || {})
const derived = computed<any>(() => state.value?.derived || {})
const fx = computed<any>(() => derived.value.fx || { rows: [], m: [] })
const sales = computed<any>(() => derived.value.chainSales || { rows: [], sumQ: [], sumTtl: 0 })
const buy = computed<any>(() => derived.value.chainBuy || { rows: [], sumQNewBuy: [], sumQOldBuy: [], sumMNewBuy: [], sumMOldBuy: [], sumQTotal: [], sumMTotal: [] })
const m2 = computed<any>(() => derived.value.model2 || { rows: [], kpis: {}, quarterMonths: [] })
const kpis = computed<any>(() => state.value?.kpis || {})

const qlist = computed(() => chainQ.value === 0 ? [0, 1, 2, 3] : [chainQ.value - 1])
const q3list = computed(() => chain3Q.value === 0 ? [0, 1, 2, 3] : [chain3Q.value - 1])
const unitLabel = computed(() => unit.value === 'AED' ? 'AED' : t('otbPlan.mms.wan'))

const ownerOptions = computed(() => {
  const map = new Map<string, any>()
  owners.value.forEach(o => map.set(o.usercode, o))
  return Array.from(map.values())
})
const ownerCategories = computed(() => {
  const name = currentOwner.value
  return owners.value.filter(o => (o.user_name || o.usercode) === name).map(o => o.category)
})
const canAllocate = (cat: string) => ownerCategories.value.includes(cat) || !!state.value?.permissions?.isAdmin

const step2GridCols = computed(() => {
  const out = [{ k: 'label', w: '168px' }]
  qlist.value.forEach(q => out.push({ k: `s${q}`, w: '120px' }))
  out.push({ k: 'annual', w: '120px' })
  qlist.value.forEach(q => {
    out.push({ k: `q${q}`, w: '104px' })
    ;[0, 1, 2].forEach(j => out.push({ k: `m${q}-${j}`, w: '82px' }))
  })
  return out
})

const baseCols = computed(() => {
  const mn = m2.value.quarterMonths || ['JAN', 'FEB', 'MAR']
  return [
    { i: 0, label: t('otbPlan.mms.colCategory') }, { i: 1, label: t('otbPlan.mms.colGroup') }, { i: 2, label: t('otbPlan.mms.colSubgroup') }, { i: 3, label: t('otbPlan.mms.colSubsub') },
    { i: 4, label: 'Strategy' }, { i: 5, label: 'Planned Price' }, { i: 6, label: t('otbPlan.mms.colBand') },
    { i: 7, label: '26YTD Sales Mix%' }, { i: 8, label: 'OTB Mix' }, { i: 9, label: t('otbPlan.mms.colPurchaseAmount') },
    { i: 10, label: 'Planned Buy Qty' }, { i: 11, label: 'Depth SKU' },
    { i: 12, label: t('otbPlan.mms.colRatioAmount') }, { i: 13, label: t('otbPlan.mms.colAllocTotal') },
    { i: 14, label: mn[0] }, { i: 15, label: mn[1] }, { i: 16, label: mn[2] },
    { i: 17, label: mn[0] }, { i: 18, label: mn[1] }, { i: 19, label: mn[2] },
    { i: 20, label: mn[0] }, { i: 21, label: mn[1] }, { i: 22, label: mn[2] },
    { i: 23, label: 'Full Plan SPU' }, { i: 24, label: 'Full Plan SKC' }, { i: 25, label: 'Full Plan SKU' },
    { i: 26, label: t('otbPlan.mms.colDevReq') },
  ]
})
const cols = computed(() => {
  if (!enVisible.value) return baseCols.value
  return [
    ...baseCols.value.slice(0, 4),
    { i: 'en0', label: t('otbPlan.mms.enCat') }, { i: 'en1', label: t('otbPlan.mms.enGroup') },
    { i: 'en2', label: t('otbPlan.mms.enSubgroup') }, { i: 'en3', label: t('otbPlan.mms.enSubsub') },
    ...baseCols.value.slice(4),
  ]
})
const headerGroups = computed(() => {
  const g = [
    { name: t('otbPlan.mms.grpStructure'), n: 4 }, { name: t('otbPlan.mms.grpStrategyPrice'), n: 3 }, { name: t('otbPlan.mms.grpBuyShare'), n: 4 },
    { name: t('otbPlan.mms.grpDepth'), n: 1 }, { name: t('otbPlan.mms.grpNewAlloc'), n: 2 }, { name: t('otbPlan.mms.grpMonthCoef'), n: 3 },
    { name: t('otbPlan.mms.grpMonthAmt'), n: 3 }, { name: t('otbPlan.mms.grpNewQty'), n: 3 }, { name: t('otbPlan.mms.grpFullPlan'), n: 3 },
    { name: t('otbPlan.mms.grpDevReq'), n: 1 },
  ]
  if (!enVisible.value) return g
  return [g[0], { name: t('otbPlan.mms.grpEnCats'), n: 4 }, ...g.slice(1)]
})

const visibleM2Rows = computed(() => {
  const rows = m2.value.rows || []
  return rows.filter((r: any) => {
    if (r.index === 0) return true
    if (onlyTTL.value && r.type !== 'ttl') return false
    if (filters.value.group && r.meta?.group !== filters.value.group) return false
    if (filters.value.subsub && r.meta?.subsub !== filters.value.subsub) return false
    return true
  })
})

function uniq(key: string) {
  const set = new Set<string>()
  ;(m2.value.rows || []).forEach((r: any) => {
    const v = r.meta?.[key]
    if (v) set.add(v)
  })
  return Array.from(set)
}

function colWidth(i: any) {
  if (typeof i === 'string') return '120px'
  if (i === 26) return '260px'
  if (i >= 0 && i <= 3) return '100px'
  return '86px'
}
function inputWidth(i: any) {
  if (i === 8 || i === 4) return '64px'
  if (i === 26) return '240px'
  return '58px'
}
function val(e: Event): string {
  return (e.target as HTMLInputElement)?.value ?? ''
}
function cellKeyOf(row: any, i: any): string | null {
  return typeof i === 'number' ? (row.cellKeys?.[i] || null) : null
}
function cellValueOf(row: any, i: any): string {
  if (typeof i !== 'number') return ''
  // 派生计算列（26YTD Sales Mix%/OTB Mix/采买金额/Planned Buy Qty/Depth SKU/
  // 金额比例/分配总金额/月份系数/Full Plan/开发需求）暂不计算，按原型留空占位
  if (i >= 7) return ''
  return String(row.cells?.[i] ?? '')
}
function cellClass(row: any, i: number) {
  if (i === 9 && row.index === 0) return 'num otb-total'
  if (i === 26) return 'dev'
  if (i === 5 || i === 6) return 'txt'
  if (i >= 7 && i <= 26) return 'num derived'
  return row.type === 'ttl' || row.type === 'sub' ? 'sum' : 'txt'
}

const timers = new Map<string, any>()
function editCell(sheet: string, key: string, value: any) {
  const k = `${sheet}/${key}`
  if (timers.has(k)) clearTimeout(timers.get(k))
  timers.set(k, setTimeout(async () => {
    try {
      state.value = await mmsOtbApi.cell(sheet, key, value)
    } catch { /* 拦截器已提示 */ }
    timers.delete(k)
  }, 200))
}

async function load() {
  loading.value = true
  try {
    state.value = await mmsOtbApi.state()
    const os = await mmsOtbApi.owners()
    owners.value = os.items || []
    if (!currentOwner.value && ownerOptions.value.length) {
      currentOwner.value = ownerOptions.value[0].userName || ownerOptions.value[0].user_name || ownerOptions.value[0].usercode
    }
  } finally {
    loading.value = false
  }
}

function setChain3Q(q: number) {
  chain3Q.value = q
  const cat = doc.value.carry?.cat || '3C Electronics'
  mmsOtbApi.carry(cat, q || 1).then(res => { state.value = res }).catch(() => {})
}
async function doAllocate(cat: string) {
  try {
    state.value = await mmsOtbApi.allocate(cat, chain3Q.value || 1)
    activeTab.value = 'p3'
    ElMessage.success(t('otbPlan.mms.allocOk', { cat, q: chain3Q.value }))
  } catch { /* 拦截器已提示 */ }
}
async function doCarry() {
  try {
    state.value = await mmsOtbApi.carry(doc.value.carry?.cat || '3C Electronics', doc.value.carry?.q || 1)
    ElMessage.success(t('otbPlan.mms.carryOk'))
  } catch { /* 拦截器已提示 */ }
}
async function doReset() {
  state.value = await mmsOtbApi.reset()
  ElMessage.success(t('otbPlan.mms.resetOk'))
}
async function doPublish() {
  await mmsOtbApi.publish()
  ElMessage.success(t('otbPlan.mms.publishOk'))
}
async function doStoreDemo() { state.value = await mmsOtbApi.storeDemo() }
async function doStoreScreenshot() { state.value = await mmsOtbApi.storeScreenshot() }
function toggleUnit() { unit.value = unit.value === 'AED' ? 'wan' : 'AED' }

function num1(v: any) { return Number(v) || 0 }
function fmt1(v: any) { return (Math.round((Number(v) || 0) * 10) / 10).toFixed(1) }
function sumOf(arr: any[]) { return (arr || []).reduce((a, b) => a + (Number(b) || 0), 0) }
function kv(v: any) {
  const n = Number(v) || 0
  return unit.value === 'AED' ? Math.round(n).toLocaleString('en-US') : (n / 10000).toFixed(1)
}

onMounted(load)
</script>

<style scoped>
.mms-otb-page { padding: 14px; background: #f5f7fa; min-height: calc(100vh - 60px); color: #1f2d3d; }
.mms-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.mms-title { font-size: 20px; font-weight: 700; }
.mms-sub { font-size: 12px; color: #7b8794; margin-top: 4px; }
.mms-head-actions { display: flex; gap: 8px; align-items: center; }
.mms-version { font-size: 12px; color: #7b8794; }
.mms-tabs { display: flex; gap: 6px; margin-bottom: 12px; }
.mms-tabs button { border: 1px solid #d8dee7; background: #fff; border-radius: 6px; padding: 8px 16px; cursor: pointer; font-size: 13px; color: #425466; }
.mms-tabs button.act { background: #1d4ed8; border-color: #1d4ed8; color: #fff; }
.mms-loading { padding: 40px; text-align: center; color: #7b8794; }
.mms-card { background: #fff; border: 1px solid #e3e8ef; border-radius: 8px; padding: 14px; margin-bottom: 14px; }
.mms-card.hl { border-color: #b9c9e8; }
.mms-card.info { font-size: 13px; color: #425466; }
.mms-bar { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap; }
.mms-bartitle { font-size: 15px; font-weight: 700; margin-bottom: 4px; }
.mms-bardesc { font-size: 12px; color: #7b8794; line-height: 1.5; max-width: 1000px; }
.mms-subtitle { font-size: 14px; font-weight: 700; margin: 16px 0 8px; display: flex; gap: 8px; align-items: center; }
.mms-tag { font-size: 11px; padding: 2px 8px; border-radius: 10px; white-space: nowrap; }
.mms-tag.ok { background: #e7f4ef; color: #1d7a4d; }
.mms-tag.new { background: #eaf2fb; color: #1d4ed8; }
.mms-kpis { display: flex; gap: 10px; flex-wrap: wrap; margin: 10px 0; }
.mms-kpis.chips { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); }
.mms-kpi { background: #f8fafc; border: 1px solid #e3e8ef; border-radius: 8px; padding: 8px 12px; min-width: 150px; }
.mms-kpi span { display: block; font-size: 11px; color: #7b8794; }
.mms-kpi b { display: block; font-size: 17px; margin-top: 4px; font-variant-numeric: tabular-nums; }
.mms-kpi.main { border-color: #1d4ed8; }
.mms-switch { display: flex; gap: 4px; margin: 8px 0; flex-wrap: wrap; }
.mms-switch button { border: 1px solid #d8dee7; background: #fff; border-radius: 5px; padding: 5px 12px; cursor: pointer; font-size: 12px; }
.mms-switch button.act { background: #eaf2fb; border-color: #1d4ed8; color: #1d4ed8; }
.mms-scroll { overflow: auto; max-height: 420px; border: 1px solid #e3e8ef; border-radius: 6px; }
.mms-m2scroll { max-height: 560px; }
.mms-grid { border-collapse: separate; border-spacing: 0; width: max-content; min-width: 100%; font-size: 11px; }
.mms-grid th { position: sticky; top: 0; z-index: 2; background: #f1f5f9; border-bottom: 1px solid #d8dee7; border-right: 1px solid #e3e8ef; padding: 6px 8px; text-align: center; white-space: nowrap; font-weight: 600; }
.mms-grid thead tr:first-child th { top: 0; }
.mms-grid thead tr:nth-child(2) th { top: 31px; }
.mms-grid th.g2, .mms-grid th.g3 { background: #e7edf7; }
.mms-grid th.q { background: #eef4fb; }
.mms-grid td { border-bottom: 1px solid #eef1f5; border-right: 1px solid #f1f3f6; padding: 4px 6px; white-space: nowrap; }
.mms-grid tr.total td, .mms-grid tr ttl td { background: #f8fafc; }
.mms-grid td.lbl { font-weight: 600; position: sticky; left: 0; background: #fff; z-index: 1; }
.mms-grid .yin { background: #fff8d6; }
.mms-grid .yin input { border: none; background: transparent; font-size: 11px; width: 100%; outline: none; color: #7a4b00; }
.mms-grid .derived, .mms-grid .sum { background: #eef4f1; color: #334e3f; }
.mms-grid .num { text-align: right; font-variant-numeric: tabular-nums; }
.mms-grid .otb-total { color: #c0392b; font-weight: 700; }
.mms-grid .dev { background: #e7f4ef; max-width: 260px; white-space: pre-wrap; }
.mms-grid tr.sub td { background: #f2f6fb; }
.mms-grid .en { color: #5b6b7c; }
.mms-grid td.alloc { text-align: center; }
.ownerbar { background: #f8fafc; border: 1px solid #e3e8ef; border-radius: 8px; padding: 10px; margin-top: 12px; }
.owner-actions { display: flex; gap: 8px; align-items: center; font-size: 12px; }
.mms-muted { color: #7b8794; }
.mms-otbkpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; margin: 10px 0; cursor: pointer; }
.mms-otbkpi { border: 1px solid #d8dee7; border-radius: 8px; padding: 8px 10px; background: #f8fafc; display: grid; grid-template-columns: 20px 1fr auto auto; gap: 6px; align-items: center; }
.mms-otbkpi .no { width: 18px; height: 18px; border-radius: 50%; background: #1d4ed8; color: #fff; font-size: 10px; text-align: center; line-height: 18px; }
.mms-otbkpi .k { font-size: 11px; color: #5b6b7c; }
.mms-otbkpi b { font-size: 15px; font-variant-numeric: tabular-nums; }
.mms-otbkpi .u { font-size: 10px; color: #7b8794; }
.mms-otbkpi.carry { border-color: #1d4ed8; background: #eaf2fb; }
.mms-otbkpi.rest { border-color: #f0a; }
.mms-filters { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; font-size: 12px; margin-bottom: 8px; }
.mms-filters b { color: #1d4ed8; }
.mms-note { font-size: 11px; color: #7b8794; margin-top: 8px; }

/* ===== 品类规划（原型风格）：深藏青两级表头 + 白字 ===== */
.mms-grid.m2 thead th {
  background: #12365c !important;
  color: #ffffff !important;
  border-right: 1px solid rgba(255, 255, 255, 0.18) !important;
  border-bottom: 1px solid rgba(255, 255, 255, 0.18) !important;
  font-weight: 600;
  white-space: normal;
  line-height: 1.25;
  vertical-align: middle;
}
.mms-grid.m2 thead tr:first-child th.g3 {
  background: #0f2b46 !important;
}
.mms-grid.m2 thead tr:nth-child(2) th {
  background: #12365c !important;
}
.mms-grid.m2 td.lbl { color: #1f2d3d; }
</style>
