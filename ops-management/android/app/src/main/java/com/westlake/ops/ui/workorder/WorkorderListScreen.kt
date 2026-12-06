@file:OptIn(androidx.compose.material3.ExperimentalMaterial3Api::class)

package com.westlake.ops.ui.workorder

import android.widget.Toast
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.westlake.ops.data.model.IssueItem
import com.westlake.ops.ui.components.EmptyState
import com.westlake.ops.ui.theme.OpsMuted
import com.westlake.ops.ui.theme.OpsPurple
import com.westlake.ops.ui.theme.OpsRed

@Composable
fun WorkorderListScreen(
    onBack: () -> Unit,
    initialStatus: Int? = null,
    onOpenCreate: () -> Unit = {},
    onOpenDetail: (Long) -> Unit = {},
    vm: WorkorderListViewModel = viewModel(),
) {
    val state by vm.state.collectAsState()

    androidx.compose.runtime.LaunchedEffect(initialStatus) {
        vm.load(initialStatus)
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("工单管理", fontSize = 18.sp, fontWeight = FontWeight.Bold) },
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
                actions = {
                    androidx.compose.material3.TextButton(onClick = onOpenCreate) {
                        Text("新建", color = Color.White, fontSize = 13.sp)
                    }
                },
            )
        },
    ) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding),
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(MaterialTheme.colorScheme.surface)
                    .padding(horizontal = 12.dp, vertical = 8.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                StatusChip("全部", state.status == null) { vm.setStatus(null) }
                StatusChip("待处理", state.status == 1) { vm.setStatus(1) }
                StatusChip("处理中", state.status == 3) { vm.setStatus(3) }
                StatusChip("待验证", state.status == 4) { vm.setStatus(4) }
            }

            when {
                state.loading -> {
                    CircularProgressIndicator(
                        modifier = Modifier
                            .padding(top = 40.dp)
                            .align(androidx.compose.ui.Alignment.CenterHorizontally),
                        color = OpsPurple,
                    )
                }
                !state.error.isNullOrBlank() -> {
                    Text(
                        text = state.error!!,
                        color = OpsRed,
                        fontSize = 12.sp,
                        modifier = Modifier.padding(20.dp),
                    )
                }
                state.items.isEmpty() -> EmptyState("暂无工单")
                else -> {
                    LazyColumn(
                        contentPadding = androidx.compose.foundation.layout.PaddingValues(12.dp),
                        verticalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        items(state.items) { item ->
                            WorkorderCard(item) {
                                item.id?.let(onOpenDetail)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun StatusChip(text: String, selected: Boolean, onClick: () -> Unit) {
    FilterChip(
        selected = selected,
        onClick = onClick,
        label = { Text(text, fontSize = 12.sp) },
    )
}

@Composable
private fun WorkorderCard(item: IssueItem, onClick: () -> Unit) {
    Surface(
        onClick = onClick,
        modifier = Modifier.fillMaxWidth(),
        color = MaterialTheme.colorScheme.surface,
        shape = RoundedCornerShape(16.dp),
        shadowElevation = 1.dp,
    ) {
        Column(modifier = Modifier.padding(14.dp)) {
            Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                Text(
                    text = item.issueNo.orEmpty(),
                    color = OpsMuted,
                    fontSize = 11.sp,
                    modifier = Modifier.weight(1f),
                )
                Text(
                    text = item.statusName.orEmpty(),
                    color = OpsPurple,
                    fontSize = 11.sp,
                    fontWeight = FontWeight.Bold,
                )
            }
            Spacer(Modifier.height(6.dp))
            Text(
                text = item.title.orEmpty(),
                color = MaterialTheme.colorScheme.onSurface,
                fontSize = 14.sp,
                fontWeight = FontWeight.Bold,
                maxLines = 2,
            )
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(item.issueTypeName.orEmpty(), color = OpsMuted, fontSize = 11.sp)
                Text(item.priorityName.orEmpty(), color = OpsRed, fontSize = 11.sp)
                Text(item.createdTime.orEmpty(), color = OpsMuted, fontSize = 11.sp)
            }
        }
    }
}
