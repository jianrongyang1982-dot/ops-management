package com.westlake.ops.ui.workbench

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Assignment
import androidx.compose.material.icons.outlined.BarChart
import androidx.compose.material.icons.outlined.LocationOn
import androidx.compose.material.icons.outlined.PhotoCamera
import androidx.compose.material.icons.outlined.Refresh
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.westlake.ops.BuildConfig
import com.westlake.ops.ui.components.EmptyState
import com.westlake.ops.ui.components.SectionCard
import com.westlake.ops.ui.components.SectionTitle
import com.westlake.ops.ui.components.StatCard
import com.westlake.ops.ui.theme.OpsBlue
import com.westlake.ops.ui.theme.OpsGreen
import com.westlake.ops.ui.theme.OpsMuted
import com.westlake.ops.ui.theme.OpsOrange
import com.westlake.ops.ui.theme.OpsPurple
import com.westlake.ops.ui.theme.OpsPurpleDark
import com.westlake.ops.ui.theme.OpsPurpleLight
import com.westlake.ops.ui.theme.OpsRed

@Composable
fun WorkbenchScreen(
    onOpenWorkorders: () -> Unit,
    onOpenReports: () -> Unit,
    onOpenNotices: () -> Unit,
    onOpenMessages: () -> Unit,
    onOpenCheckin: () -> Unit,
    onOpenPhoto: () -> Unit,
    modifier: Modifier = Modifier,
    vm: WorkbenchViewModel = viewModel(),
) {
    val state by vm.state.collectAsState()

    LazyColumn(
        modifier = modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background),
    ) {
        item {
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(
                        Brush.linearGradient(listOf(Color(0xFF7B6CF0), OpsPurple, OpsPurpleDark)),
                    )
                    .statusBarsPadding()
                    .padding(horizontal = 20.dp, vertical = 18.dp),
            ) {
                Column {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text("工作台", color = Color.White, fontSize = 24.sp, fontWeight = FontWeight.Bold)
                            Spacer(Modifier.height(4.dp))
                            Text(
                                text = state.role?.let { listOfNotNull(it.deptname, it.postname).joinToString(" · ") }
                                    ?: "按角色展示任务入口",
                                color = Color.White.copy(alpha = 0.78f),
                                fontSize = 12.sp,
                            )
                        }
                        Icon(
                            imageVector = Icons.Outlined.Refresh,
                            contentDescription = "刷新",
                            tint = Color.White,
                            modifier = Modifier
                                .size(36.dp)
                                .clickable { vm.load() }
                                .padding(6.dp),
                        )
                    }
                    Spacer(Modifier.height(18.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        StatCard(
                            value = state.pending.toString(),
                            label = "待处理",
                            color = OpsOrange,
                            modifier = Modifier.weight(1f),
                        )
                        StatCard(
                            value = state.processing.toString(),
                            label = "处理中",
                            color = OpsBlue,
                            modifier = Modifier.weight(1f),
                        )
                        StatCard(
                            value = state.verify.toString(),
                            label = "待验证",
                            color = OpsGreen,
                            modifier = Modifier.weight(1f),
                        )
                    }
                }
            }
        }

        item {
            Column(modifier = Modifier.padding(horizontal = 16.dp, vertical = 14.dp)) {
                SectionCard {
                    SectionTitle("快捷入口")
                    Spacer(Modifier.height(14.dp))
                    Row(horizontalArrangement = Arrangement.SpaceEvenly, modifier = Modifier.fillMaxWidth()) {
                        QuickEntry("我的工单", Icons.Outlined.Assignment, OpsPurpleLight, OpsPurple, onOpenWorkorders)
                        QuickEntry("到场打卡", Icons.Outlined.LocationOn, Color(0xFFE8F2FF), OpsBlue, onOpenCheckin)
                        QuickEntry("成果拍照", Icons.Outlined.PhotoCamera, Color(0xFFFFF3E6), OpsOrange, onOpenPhoto)
                        QuickEntry("我的报表", Icons.Outlined.BarChart, Color(0xFFE8F7F1), OpsGreen, onOpenReports)
                    }
                }
                Spacer(Modifier.height(12.dp))
                SectionCard {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        SectionTitle("通知公告", modifier = Modifier.weight(1f))
                        Text(
                            "更多 ›",
                            color = OpsPurple,
                            fontSize = 12.sp,
                            modifier = Modifier.clickable { onOpenNotices() },
                        )
                    }
                    Spacer(Modifier.height(8.dp))
                    if (state.notices.isEmpty()) {
                        EmptyState(if (state.loading) "加载中…" else "暂无通知公告")
                    } else {
                        state.notices.forEach { notice ->
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clickable { onOpenNotices() }
                                    .padding(vertical = 11.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                if (notice.isRead == 0) {
                                    Box(
                                        modifier = Modifier
                                            .size(6.dp)
                                            .background(OpsRed, RoundedCornerShape(3.dp)),
                                    )
                                    Spacer(Modifier.size(8.dp))
                                }
                                Text(
                                    text = notice.title.orEmpty(),
                                    modifier = Modifier.weight(1f),
                                    color = MaterialTheme.colorScheme.onSurface,
                                    fontSize = 13.sp,
                                    maxLines = 1,
                                )
                                Text("›", color = OpsMuted, fontSize = 16.sp)
                            }
                        }
                    }
                }
                Spacer(Modifier.height(12.dp))
                SectionCard {
                    SectionTitle("快捷入口")
                    Spacer(Modifier.height(6.dp))
                    WorkRow("站内消息", onOpenMessages)
                    WorkRow("报表中心", onOpenReports)
                }
                if (!state.error.isNullOrBlank()) {
                    Spacer(Modifier.height(10.dp))
                    Text(state.error!!, color = OpsRed, fontSize = 12.sp)
                }
                if (state.loading) {
                    Spacer(Modifier.height(12.dp))
                    CircularProgressIndicator(
                        modifier = Modifier
                            .size(22.dp)
                            .align(Alignment.CenterHorizontally),
                        color = OpsPurple,
                        strokeWidth = 2.dp,
                    )
                }
                Spacer(Modifier.height(20.dp))
                Text(
                    text = "供应链控制塔 · Android 原生版 v${BuildConfig.VERSION_NAME} (${BuildConfig.VERSION_CODE})",
                    modifier = Modifier.fillMaxWidth(),
                    color = OpsMuted,
                    fontSize = 10.sp,
                    textAlign = androidx.compose.ui.text.style.TextAlign.Center,
                )
                Spacer(Modifier.height(16.dp))
            }
        }
    }
}

@Composable
private fun QuickEntry(
    label: String,
    icon: ImageVector,
    bg: Color,
    tint: Color,
    onClick: () -> Unit,
) {
    Column(
        horizontalAlignment = Alignment.CenterHorizontally,
        modifier = Modifier
            .clickable { onClick() }
            .padding(horizontal = 6.dp, vertical = 4.dp),
    ) {
        Surface(color = bg, shape = RoundedCornerShape(16.dp)) {
            Box(modifier = Modifier.size(48.dp), contentAlignment = Alignment.Center) {
                Icon(icon, contentDescription = label, tint = tint, modifier = Modifier.size(24.dp))
            }
        }
        Spacer(Modifier.height(8.dp))
        Text(label, color = MaterialTheme.colorScheme.onSurface, fontSize = 11.sp)
    }
}

@Composable
private fun WorkRow(title: String, onClick: () -> Unit) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clickable { onClick() }
            .padding(vertical = 13.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(title, modifier = Modifier.weight(1f), fontSize = 14.sp)
        Text("›", color = OpsMuted, fontSize = 16.sp)
    }
}
