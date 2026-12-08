@file:OptIn(androidx.compose.material3.ExperimentalMaterial3Api::class)

package com.westlake.ops.ui.workorder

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
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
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
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.westlake.ops.ui.components.PrimaryButton
import com.westlake.ops.ui.components.SectionCard
import com.westlake.ops.ui.theme.OpsMuted
import com.westlake.ops.ui.theme.OpsPurple
import com.westlake.ops.ui.theme.OpsRed

@Composable
fun WorkorderCreateScreen(
    onBack: () -> Unit,
    onCreated: () -> Unit,
    vm: WorkorderCreateViewModel = viewModel(),
) {
    val state by vm.state.collectAsState()

    LaunchedEffect(state.success) { if (state.success) onCreated() }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("发起申请", fontSize = 18.sp, fontWeight = FontWeight.Bold) },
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
            SectionCard {
                Text("工单信息", fontSize = 16.sp, fontWeight = FontWeight.Bold)
                Spacer(Modifier.height(12.dp))

                OutlinedTextField(
                    value = state.title,
                    onValueChange = vm::onTitleChange,
                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("标题") },
                    singleLine = true,
                    shape = RoundedCornerShape(14.dp),
                )
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(
                    value = state.module,
                    onValueChange = vm::onModuleChange,
                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("模块") },
                    singleLine = true,
                    shape = RoundedCornerShape(14.dp),
                )
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(
                    value = state.description,
                    onValueChange = vm::onDescriptionChange,
                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("描述") },
                    minLines = 4,
                    shape = RoundedCornerShape(14.dp),
                )

                Spacer(Modifier.height(14.dp))
                Text("类型", color = OpsMuted, fontSize = 12.sp)
                Spacer(Modifier.height(6.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Chip("需求", state.issueType == 1) { vm.onTypeChange(1) }
                    Chip("BUG", state.issueType == 2) { vm.onTypeChange(2) }
                }

                Spacer(Modifier.height(14.dp))
                Text("优先级", color = OpsMuted, fontSize = 12.sp)
                Spacer(Modifier.height(6.dp))
                Row(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                ) {
                    Chip("紧急", state.priority == 1) { vm.onPriorityChange(1) }
                    Chip("高", state.priority == 2) { vm.onPriorityChange(2) }
                    Chip("中", state.priority == 3) { vm.onPriorityChange(3) }
                    Chip("低", state.priority == 4) { vm.onPriorityChange(4) }
                }

                if (!state.error.isNullOrBlank()) {
                    Spacer(Modifier.height(12.dp))
                    Text(state.error!!, color = OpsRed, fontSize = 12.sp)
                }

                Spacer(Modifier.height(18.dp))
                PrimaryButton(text = "提交", loading = state.loading) { vm.create() }
                Spacer(Modifier.height(6.dp))
                Text("提交后默认进入待处理队列", color = OpsMuted, fontSize = 10.sp)
            }
            Spacer(Modifier.height(24.dp))
        }
    }
}

@Composable
private fun Chip(text: String, selected: Boolean, onClick: () -> Unit) {
    Surface(
        color = if (selected) OpsPurple else MaterialTheme.colorScheme.surfaceVariant,
        shape = RoundedCornerShape(12.dp),
        onClick = onClick,
    ) {
        Text(
            text = text,
            modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp),
            color = if (selected) Color.White else OpsMuted,
            fontSize = 12.sp,
            fontWeight = if (selected) FontWeight.Bold else FontWeight.Normal,
        )
    }
}
