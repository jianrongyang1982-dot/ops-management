@file:OptIn(androidx.compose.material3.ExperimentalMaterial3Api::class)

package com.westlake.ops.ui.message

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
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.outlined.ArrowForward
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
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.westlake.ops.data.model.MessageItem
import com.westlake.ops.ui.components.EmptyState
import com.westlake.ops.ui.theme.OpsMuted
import com.westlake.ops.ui.theme.OpsPurple
import com.westlake.ops.ui.theme.OpsPurpleLight
import com.westlake.ops.ui.theme.OpsRed

@Composable
fun MessagesScreen(
    onBack: () -> Unit,
    onOpenIssue: (Long) -> Unit,
    vm: MessagesViewModel = viewModel(),
) {
    val state by vm.state.collectAsState()

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("站内消息", fontSize = 18.sp, fontWeight = FontWeight.Bold) },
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
                    TextButton(
                        text = "全部已读",
                        enabled = !state.acting && state.unread > 0,
                        onClick = vm::markAllRead,
                    )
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
                FilterChip(
                    selected = !state.unreadOnly,
                    onClick = { vm.load(false) },
                    label = { Text("全部", fontSize = 12.sp) },
                )
                FilterChip(
                    selected = state.unreadOnly,
                    onClick = { vm.load(true) },
                    label = { Text("未读 ${state.unread}", fontSize = 12.sp) },
                )
            }

            when {
                state.loading -> CircularProgressIndicator(
                    modifier = Modifier
                        .padding(top = 40.dp)
                        .align(Alignment.CenterHorizontally),
                    color = OpsPurple,
                )
                !state.error.isNullOrBlank() -> Text(
                    text = state.error!!,
                    color = OpsRed,
                    fontSize = 12.sp,
                    modifier = Modifier.padding(20.dp),
                )
                state.items.isEmpty() -> EmptyState(if (state.unreadOnly) "暂无未读消息" else "暂无站内消息")
                else -> LazyColumn(
                    contentPadding = androidx.compose.foundation.layout.PaddingValues(12.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    items(state.items) { item ->
                        MessageCard(item) {
                            if (item.isRead == 0) vm.markRead(item)
                            item.issueId?.takeIf { it > 0 }?.let(onOpenIssue)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun TextButton(text: String, enabled: Boolean, onClick: () -> Unit) {
    androidx.compose.material3.TextButton(onClick = onClick, enabled = enabled) {
        Text(text, color = Color.White, fontSize = 12.sp)
    }
}

@Composable
private fun MessageCard(item: MessageItem, onClick: () -> Unit) {
    Surface(
        onClick = onClick,
        modifier = Modifier.fillMaxWidth(),
        color = MaterialTheme.colorScheme.surface,
        shape = RoundedCornerShape(16.dp),
        shadowElevation = 1.dp,
    ) {
        Column(modifier = Modifier.padding(14.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Surface(
                    color = if (item.isRead == 0) OpsPurpleLight else MaterialTheme.colorScheme.surfaceVariant,
                    shape = RoundedCornerShape(10.dp),
                ) {
                    Text(
                        text = item.typeName.orEmpty(),
                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                        color = if (item.isRead == 0) OpsPurple else OpsMuted,
                        fontSize = 10.sp,
                    )
                }
                Spacer(Modifier.weight(1f))
                if (item.isRead == 0) {
                    Box(
                        modifier = Modifier
                            .size(6.dp)
                            .background(OpsRed, CircleShape),
                    )
                    Spacer(Modifier.size(6.dp))
                }
                Text(item.createdTime.orEmpty(), color = OpsMuted, fontSize = 10.sp)
            }

            Spacer(Modifier.height(8.dp))
            Text(
                text = item.title.orEmpty(),
                color = MaterialTheme.colorScheme.onSurface,
                fontSize = 14.sp,
                fontWeight = FontWeight.Bold,
                maxLines = 2,
            )
            if (!item.content.isNullOrBlank()) {
                Spacer(Modifier.height(6.dp))
                Text(
                    text = item.content.orEmpty(),
                    color = OpsMuted,
                    fontSize = 12.sp,
                    maxLines = 2,
                )
            }
            if (!item.issueTitle.isNullOrBlank()) {
                Spacer(Modifier.height(8.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(
                        text = "关联工单：${item.issueTitle.orEmpty()}",
                        color = OpsMuted,
                        fontSize = 11.sp,
                        modifier = Modifier.weight(1f),
                        maxLines = 1,
                    )
                    Icon(
                        imageVector = Icons.AutoMirrored.Outlined.ArrowForward,
                        contentDescription = null,
                        tint = OpsMuted,
                        modifier = Modifier.size(14.dp),
                    )
                }
            }
        }
    }
}
