@file:OptIn(androidx.compose.material3.ExperimentalMaterial3Api::class)

package com.westlake.ops.ui.workorder

import androidx.compose.foundation.background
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
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.westlake.ops.ui.components.EmptyState
import com.westlake.ops.ui.components.SectionCard
import com.westlake.ops.ui.components.SectionTitle
import com.westlake.ops.ui.theme.OpsGreen
import com.westlake.ops.ui.theme.OpsMuted
import com.westlake.ops.ui.theme.OpsPurple
import com.westlake.ops.ui.theme.OpsRed

@Composable
fun WorkorderDetailScreen(
    issueId: Long,
    onBack: () -> Unit,
    vm: WorkorderDetailViewModel = viewModel(),
) {
    val state by vm.state.collectAsState()
    var dialogAction by remember { mutableStateOf<String?>(null) }
    var dialogText by remember { mutableStateOf("") }

    LaunchedEffect(issueId) { vm.load(issueId) }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("工单详情", fontSize = 18.sp, fontWeight = FontWeight.Bold) },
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
        val detail = state.detail
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .verticalScroll(rememberScrollState())
                .padding(14.dp),
        ) {
            if (state.loading) {
                CircularProgressIndicator(
                    modifier = Modifier.padding(top = 30.dp),
                    color = OpsPurple,
                )
            } else if (!state.error.isNullOrBlank()) {
                Text(state.error!!, color = OpsRed, fontSize = 13.sp)
            } else if (detail == null) {
                EmptyState("工单不存在")
            } else {
                SectionCard {
                    Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                        Text(detail.issueNo.orEmpty(), color = OpsMuted, fontSize = 12.sp, modifier = Modifier.weight(1f))
                        Text(detail.statusName.orEmpty(), color = OpsPurple, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                    }
                    Spacer(Modifier.height(8.dp))
                    Text(detail.title.orEmpty(), fontSize = 17.sp, fontWeight = FontWeight.Bold)
                    if (!detail.description.isNullOrBlank()) {
                        Spacer(Modifier.height(8.dp))
                        Text(detail.description.orEmpty(), fontSize = 13.sp, lineHeight = 20.sp)
                    }
                    Spacer(Modifier.height(10.dp))
                    KeyValue("类型", detail.issueTypeName.orEmpty())
                    KeyValue("优先级", detail.priorityName.orEmpty())
                    KeyValue("模块", detail.module.orEmpty())
                    KeyValue("提交人", detail.reporterName.orEmpty())
                    KeyValue("处理人", detail.assigneeName.orEmpty())
                    KeyValue("创建时间", detail.createdTime.orEmpty())
                }

                Spacer(Modifier.height(12.dp))
                ActionButtons(
                    status = detail.status,
                    loading = state.acting,
                    onStart = { vm.start(detail.id ?: 0) },
                    onProcess = { dialogAction = "process"; dialogText = "" },
                    onVerifyPass = { vm.verify(detail.id ?: 0, true, "") },
                    onVerifyReject = { dialogAction = "reject"; dialogText = "" },
                    onCancel = { dialogAction = "cancel"; dialogText = "" },
                )

                if (!state.message.isNullOrBlank()) {
                    Spacer(Modifier.height(8.dp))
                    Text(state.message!!, color = OpsGreen, fontSize = 12.sp)
                }
                if (!state.error.isNullOrBlank()) {
                    Spacer(Modifier.height(8.dp))
                    Text(state.error!!, color = OpsRed, fontSize = 12.sp)
                }

                Spacer(Modifier.height(12.dp))
                SectionCard {
                    SectionTitle("处理记录")
                    Spacer(Modifier.height(8.dp))
                    val logs = detail.logs.orEmpty()
                    if (logs.isEmpty()) EmptyState("暂无处理记录") else {
                        logs.forEach { log ->
                            Column(modifier = Modifier.padding(vertical = 8.dp)) {
                                Row {
                                    Text(
                                        text = listOfNotNull(log.actionName, log.operatorName).joinToString(" · "),
                                        color = OpsPurple,
                                        fontSize = 12.sp,
                                        fontWeight = FontWeight.Bold,
                                        modifier = Modifier.weight(1f),
                                    )
                                    Text(log.createdTime.orEmpty(), color = OpsMuted, fontSize = 10.sp)
                                }
                                if (!log.content.isNullOrBlank()) {
                                    Spacer(Modifier.height(4.dp))
                                    Text(log.content.orEmpty(), fontSize = 12.sp)
                                }
                            }
                        }
                    }
                }

                Spacer(Modifier.height(12.dp))
                SectionCard {
                    SectionTitle("附件")
                    Spacer(Modifier.height(8.dp))
                    val atts = detail.attachments.orEmpty()
                    if (atts.isEmpty()) EmptyState("暂无附件") else {
                        atts.forEach { att ->
                            Row(modifier = Modifier.padding(vertical = 6.dp)) {
                                Text(att.fileName.orEmpty(), modifier = Modifier.weight(1f), fontSize = 12.sp)
                                Text("${att.fileSize ?: 0}B", color = OpsMuted, fontSize = 10.sp)
                            }
                        }
                    }
                }
            }
            Spacer(Modifier.height(24.dp))
        }
    }

    if (dialogAction != null) {
        val title = when (dialogAction) {
            "process" -> "提交处理结果"
            "reject" -> "验收不通过"
            else -> "撤回工单"
        }
        AlertDialog(
            onDismissRequest = { dialogAction = null },
            title = { Text(title) },
            text = {
                OutlinedTextField(
                    value = dialogText,
                    onValueChange = { dialogText = it },
                    modifier = Modifier.fillMaxWidth(),
                    label = { Text(if (dialogAction == "process") "处理内容" else "备注") },
                    minLines = 3,
                )
            },
            confirmButton = {
                Button(onClick = {
                    val id = state.detail?.id ?: 0L
                    when (dialogAction) {
                        "process" -> vm.process(id, dialogText)
                        "reject" -> vm.verify(id, false, dialogText)
                        else -> vm.cancel(id, dialogText)
                    }
                    dialogAction = null
                }) { Text("确定") }
            },
            dismissButton = {
                TextButton(onClick = { dialogAction = null }) { Text("取消") }
            },
        )
    }
}

@Composable
private fun KeyValue(label: String, value: String) {
    Row(modifier = Modifier.padding(vertical = 3.dp)) {
        Text(label, color = OpsMuted, fontSize = 12.sp, modifier = Modifier.padding(end = 10.dp))
        Text(value.ifBlank { "-" }, fontSize = 12.sp)
    }
}

@Composable
private fun ActionButtons(
    status: Int?,
    loading: Boolean,
    onStart: () -> Unit,
    onProcess: () -> Unit,
    onVerifyPass: () -> Unit,
    onVerifyReject: () -> Unit,
    onCancel: () -> Unit,
) {
    SectionCard {
        SectionTitle("操作")
        Spacer(Modifier.height(10.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            when (status) {
                2 -> ActionButton("接手处理", OpsPurple, loading, onStart)
                3 -> ActionButton("提交结果", OpsPurple, loading, onProcess)
                4 -> {
                    ActionButton("验收通过", OpsGreen, loading, onVerifyPass)
                    ActionButton("验收不通过", OpsRed, loading, onVerifyReject)
                }
                1, 2 -> ActionButton("撤回", OpsRed, loading, onCancel)
            }
        }
    }
}

@Composable
private fun ActionButton(text: String, color: Color, loading: Boolean, onClick: () -> Unit) {
    Button(
        onClick = onClick,
        enabled = !loading,
        colors = ButtonDefaults.buttonColors(containerColor = color),
        shape = RoundedCornerShape(12.dp),
    ) {
        Text(text, fontSize = 12.sp)
    }
}
