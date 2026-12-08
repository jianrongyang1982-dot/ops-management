@file:OptIn(androidx.compose.material3.ExperimentalMaterial3Api::class)

package com.westlake.ops.ui.notice

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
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
import com.westlake.ops.ui.components.EmptyState
import com.westlake.ops.ui.components.SectionCard
import com.westlake.ops.ui.theme.OpsMuted
import com.westlake.ops.ui.theme.OpsPurple
import com.westlake.ops.ui.theme.OpsRed

@Composable
fun NoticeDetailScreen(
    noticeId: Long,
    onBack: () -> Unit,
    vm: NoticeDetailViewModel = viewModel(),
) {
    val state by vm.state.collectAsState()
    LaunchedEffect(noticeId) { vm.load(noticeId) }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("通知详情", fontSize = 18.sp, fontWeight = FontWeight.Bold) },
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
                CircularProgressIndicator(modifier = Modifier.padding(top = 30.dp), color = OpsPurple)
            } else if (!state.error.isNullOrBlank()) {
                Text(state.error!!, color = OpsRed, fontSize = 13.sp)
            } else if (detail == null) {
                EmptyState("通知不存在")
            } else {
                SectionCard {
                    Text(detail.title.orEmpty(), fontSize = 18.sp, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(8.dp))
                    Text(
                        listOfNotNull(detail.publisherName, detail.publishedTime).joinToString(" · "),
                        color = OpsMuted,
                        fontSize = 11.sp,
                    )
                    if (!detail.summary.isNullOrBlank()) {
                        Spacer(Modifier.height(10.dp))
                        Text(detail.summary.orEmpty(), color = OpsMuted, fontSize = 13.sp)
                    }
                    Spacer(Modifier.height(14.dp))
                    Text(detail.content.orEmpty(), fontSize = 13.sp, lineHeight = 22.sp)
                }
                if (!state.message.isNullOrBlank()) {
                    Spacer(Modifier.height(8.dp))
                    Text(state.message!!, color = OpsPurple, fontSize = 12.sp)
                }
            }
            Spacer(Modifier.height(24.dp))
        }
    }
}
