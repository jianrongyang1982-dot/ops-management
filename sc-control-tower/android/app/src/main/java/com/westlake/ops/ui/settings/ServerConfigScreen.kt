@file:OptIn(androidx.compose.material3.ExperimentalMaterial3Api::class)

package com.westlake.ops.ui.settings

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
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
fun ServerConfigScreen(
    onBack: () -> Unit,
    onSaved: (requiresLogin: Boolean) -> Unit,
    vm: ServerConfigViewModel = viewModel(),
) {
    val state by vm.state.collectAsState()

    LaunchedEffect(state.saved) {
        if (state.saved) onSaved(state.requiresLogin)
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("配置中心", fontSize = 18.sp, fontWeight = FontWeight.Bold) },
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
                .padding(16.dp),
        ) {
            SectionCard {
                Text("服务地址", fontSize = 17.sp, fontWeight = FontWeight.Bold)
                Spacer(Modifier.height(4.dp))
                Text("修改后立即生效，App 无需重启", color = OpsMuted, fontSize = 12.sp)
                Spacer(Modifier.height(14.dp))

                Text("协议", color = OpsMuted, fontSize = 12.sp)
                Spacer(Modifier.height(6.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    ProtocolChip("HTTP", state.protocol == "http") { vm.onProtocolChange("http") }
                    ProtocolChip("HTTPS", state.protocol == "https") { vm.onProtocolChange("https") }
                }
                Spacer(Modifier.height(12.dp))

                OutlinedTextField(
                    value = state.host,
                    onValueChange = vm::onHostChange,
                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("服务地址") },
                    placeholder = { Text("192.168.3.59 或 api.example.com") },
                    singleLine = true,
                    shape = RoundedCornerShape(14.dp),
                )
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(
                    value = state.port,
                    onValueChange = vm::onPortChange,
                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("端口号") },
                    placeholder = { Text("8001") },
                    singleLine = true,
                    shape = RoundedCornerShape(14.dp),
                )
                // 接口前缀沿用已保存值（默认 /api），不向用户展示
                Spacer(Modifier.height(10.dp))

                if (!state.message.isNullOrBlank()) {
                    Spacer(Modifier.height(10.dp))
                    Text(state.message!!, color = OpsRed, fontSize = 12.sp)
                }
            }

            Spacer(Modifier.height(16.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedButton(
                    onClick = vm::testConnection,
                    enabled = !state.testing,
                    modifier = Modifier
                        .weight(1f)
                        .height(50.dp),
                    shape = RoundedCornerShape(14.dp),
                ) {
                    Text(if (state.testing) "测试中…" else "测试连接", fontSize = 14.sp)
                }
                Column(modifier = Modifier.weight(1f)) {
                    PrimaryButton(text = "保存配置", onClick = vm::save)
                }
            }

            Spacer(Modifier.height(24.dp))
        }
    }
}

@Composable
private fun ProtocolChip(text: String, active: Boolean, onClick: () -> Unit) {
    Surface(
        color = if (active) OpsPurple else MaterialTheme.colorScheme.surfaceVariant,
        shape = RoundedCornerShape(12.dp),
        modifier = Modifier.clickable { onClick() },
    ) {
        Text(
            text = text,
            modifier = Modifier.padding(horizontal = 20.dp, vertical = 8.dp),
            color = if (active) Color.White else OpsMuted,
            fontSize = 12.sp,
            fontWeight = if (active) FontWeight.Bold else FontWeight.Normal,
        )
    }
}
