@file:OptIn(androidx.compose.material3.ExperimentalMaterial3Api::class)

package com.westlake.ops.ui.report

import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.westlake.ops.ui.components.EmptyState
import com.westlake.ops.ui.components.PrimaryButton
import com.westlake.ops.ui.components.SectionCard
import com.westlake.ops.ui.theme.OpsGreen
import com.westlake.ops.ui.theme.OpsMuted
import com.westlake.ops.ui.theme.OpsPurple
import com.westlake.ops.ui.theme.OpsRed

@Composable
fun ReportQueryScreen(
    code: String,
    onBack: () -> Unit,
    vm: ReportQueryViewModel = viewModel(),
) {
    val state by vm.state.collectAsState()
    LaunchedEffect(code) { vm.loadConfig(code) }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = {
                    Text(
                        text = state.config?.name ?: "报表查询",
                        fontSize = 18.sp,
                        fontWeight = FontWeight.Bold,
                        maxLines = 1,
                    )
                },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "返回")
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = OpsPurple,
                    titleContentColor = Color.White,
                    navigationIconContentColor = Color.White,
                ),
            )
        },
    ) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .verticalScroll(rememberScrollState())
                .padding(14.dp),
        ) {
            if (state.loading) {
                CircularProgressIndicator(modifier = Modifier.padding(top = 30.dp), color = OpsPurple)
            } else if (!state.error.isNullOrBlank()) {
                Text(state.error!!, color = OpsRed, fontSize = 13.sp)
            } else {
                SectionCard {
                    Text("查询条件", fontSize = 15.sp, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(10.dp))
                    val filters = state.config?.filters.orEmpty()
                    if (filters.isEmpty()) {
                        Text("该报表暂无查询条件", color = OpsMuted, fontSize = 12.sp)
                    } else {
                        filters.forEach { f ->
                            val key = f.key.orEmpty()
                            if (key.isBlank()) return@forEach
                            if (f.type == "daterange") {
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    OutlinedTextField(
                                        value = state.filters["${key}__start"].orEmpty(),
                                        onValueChange = { vm.onFilterChange("${key}__start", it) },
                                        modifier = Modifier.weight(1f),
                                        label = { Text("${f.label.orEmpty()} 开始") },
                                        singleLine = true,
                                        shape = RoundedCornerShape(12.dp),
                                    )
                                    OutlinedTextField(
                                        value = state.filters["${key}__end"].orEmpty(),
                                        onValueChange = { vm.onFilterChange("${key}__end", it) },
                                        modifier = Modifier.weight(1f),
                                        label = { Text("${f.label.orEmpty()} 结束") },
                                        singleLine = true,
                                        shape = RoundedCornerShape(12.dp),
                                    )
                                }
                            } else {
                                OutlinedTextField(
                                    value = state.filters[key].orEmpty(),
                                    onValueChange = { vm.onFilterChange(key, it) },
                                    modifier = Modifier.fillMaxWidth(),
                                    label = { Text(f.label.orEmpty()) },
                                    singleLine = true,
                                    shape = RoundedCornerShape(12.dp),
                                )
                            }
                            Spacer(Modifier.height(10.dp))
                        }
                    }
                    PrimaryButton(
                        text = "查询",
                        loading = state.querying,
                        onClick = { vm.query(1) },
                    )
                }

                Spacer(Modifier.height(12.dp))
                SectionCard {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text("查询结果", fontSize = 15.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                        Text("共 ${state.total} 条", color = OpsMuted, fontSize = 11.sp)
                    }
                    Spacer(Modifier.height(8.dp))
                    if (!state.loaded) {
                        EmptyState("请点击「查询」加载数据")
                    } else if (state.items.isEmpty()) {
                        EmptyState("暂无数据")
                    } else {
                        val columns = state.columns
                        Column(
                            modifier = Modifier
                                .fillMaxWidth()
                                .horizontalScroll(rememberScrollState()),
                        ) {
                            Row {
                                columns.forEach { col ->
                                    Text(
                                        text = col.label.orEmpty(),
                                        modifier = Modifier.padding(end = 18.dp),
                                        color = OpsPurple,
                                        fontSize = 11.sp,
                                        fontWeight = FontWeight.Bold,
                                    )
                                }
                            }
                            Spacer(Modifier.height(8.dp))
                            state.items.forEach { row ->
                                Column(modifier = Modifier.padding(vertical = 6.dp)) {
                                    columns.forEach { col ->
                                        Text(
                                            text = "${col.label.orEmpty()}: ${formatValue(row[col.prop.orEmpty()])}",
                                            fontSize = 12.sp,
                                            lineHeight = 18.sp,
                                        )
                                    }
                                }
                            }
                        }
                        Spacer(Modifier.height(10.dp))
                        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                            OutlinedButton(
                                onClick = { vm.query((state.page - 1).coerceAtLeast(1)) },
                                enabled = state.page > 1 && !state.querying,
                                modifier = Modifier.weight(1f),
                            ) { Text("上一页", fontSize = 12.sp) }
                            OutlinedButton(
                                onClick = { vm.query(state.page + 1) },
                                enabled = state.page * state.pageSize < state.total && !state.querying,
                                modifier = Modifier.weight(1f),
                            ) { Text("下一页", fontSize = 12.sp) }
                        }
                    }
                }
            }
            Spacer(Modifier.height(24.dp))
        }
    }
}

private fun formatValue(value: Any?): String = when (value) {
    null -> "-"
    else -> value.toString()
}
