@file:OptIn(androidx.compose.material3.ExperimentalMaterial3Api::class)

package com.westlake.ops.ui.notice

import android.widget.Toast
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
import com.westlake.ops.data.model.NoticeItem
import com.westlake.ops.ui.components.EmptyState
import com.westlake.ops.ui.theme.OpsMuted
import com.westlake.ops.ui.theme.OpsPurple
import com.westlake.ops.ui.theme.OpsRed

@Composable
fun NoticeListScreen(
    onBack: () -> Unit,
    onOpenDetail: (Long) -> Unit = {},
    vm: NoticeListViewModel = viewModel(),
) {
    val state by vm.state.collectAsState()

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("通知公告", fontSize = 18.sp, fontWeight = FontWeight.Bold) },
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
                .padding(padding),
        ) {
            when {
                state.loading -> CircularProgressIndicator(
                    modifier = Modifier
                        .padding(top = 40.dp)
                        .align(androidx.compose.ui.Alignment.CenterHorizontally),
                    color = OpsPurple,
                )
                !state.error.isNullOrBlank() -> Text(
                    text = state.error!!,
                    color = OpsRed,
                    fontSize = 12.sp,
                    modifier = Modifier.padding(20.dp),
                )
                state.items.isEmpty() -> EmptyState("暂无通知公告")
                else -> LazyColumn(
                    contentPadding = androidx.compose.foundation.layout.PaddingValues(12.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    items(state.items) { item ->
                        NoticeCard(item) {
                            item.id?.let(onOpenDetail)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun NoticeCard(item: NoticeItem, onClick: () -> Unit) {
    Surface(
        onClick = onClick,
        modifier = Modifier.fillMaxWidth(),
        color = MaterialTheme.colorScheme.surface,
        shape = RoundedCornerShape(16.dp),
        shadowElevation = 1.dp,
    ) {
        Column(modifier = Modifier.padding(14.dp)) {
            Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                if (item.isRead == 0) {
                    Text("未读", color = OpsRed, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.padding(horizontal = 4.dp))
                }
                Text(
                    text = item.title.orEmpty(),
                    modifier = Modifier.weight(1f),
                    color = MaterialTheme.colorScheme.onSurface,
                    fontSize = 14.sp,
                    fontWeight = FontWeight.Bold,
                    maxLines = 2,
                )
            }
            if (!item.summary.isNullOrBlank()) {
                Spacer(Modifier.height(6.dp))
                Text(
                    text = item.summary.orEmpty(),
                    color = OpsMuted,
                    fontSize = 12.sp,
                    maxLines = 2,
                )
            }
            Spacer(Modifier.height(8.dp))
            Text(
                text = listOfNotNull(item.publisherName, item.publishedTime).joinToString(" · "),
                color = OpsMuted,
                fontSize = 10.sp,
            )
        }
    }
}
