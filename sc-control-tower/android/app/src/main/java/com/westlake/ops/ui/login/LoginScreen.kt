package com.westlake.ops.ui.login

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
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.westlake.ops.BuildConfig
import com.westlake.ops.OpsApp
import com.westlake.ops.ui.components.PrimaryButton
import com.westlake.ops.ui.theme.OpsInk
import com.westlake.ops.ui.theme.OpsMuted
import com.westlake.ops.ui.theme.OpsPurple
import com.westlake.ops.ui.theme.OpsPurpleDark
import com.westlake.ops.ui.theme.OpsPurpleLight
import com.westlake.ops.ui.theme.OpsRed
import com.westlake.ops.util.AppExit

@Composable
fun LoginScreen(
    onLoginSuccess: () -> Unit,
    onOpenServerConfig: () -> Unit,
    vm: LoginViewModel = viewModel(),
) {
    val state by vm.state.collectAsState()
    val context = LocalContext.current
    val focusManager = LocalFocusManager.current
    val serverLabel = remember { OpsApp.prefs.apiBase() }

    LaunchedEffect(state.success) {
        if (state.success) onLoginSuccess()
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .verticalScroll(rememberScrollState()),
    ) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(300.dp)
                .background(
                    Brush.linearGradient(
                        colors = listOf(Color(0xFF7B6CF0), OpsPurple, OpsPurpleDark),
                    ),
                )
                .statusBarsPadding(),
        ) {
            // 登录页右上角关闭入口，点击直接退出应用
            IconButton(
                onClick = { AppExit.now(context) },
                modifier = Modifier
                    .align(Alignment.TopEnd)
                    .padding(top = 4.dp, end = 10.dp),
            ) {
                Icon(
                    imageVector = Icons.Filled.Close,
                    contentDescription = "关闭APP",
                    tint = Color.White,
                )
            }

            Column(
                modifier = Modifier
                    .align(Alignment.Center)
                    .padding(top = 12.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                Box(
                    modifier = Modifier
                        .size(64.dp)
                        .background(Color.White.copy(alpha = 0.18f), RoundedCornerShape(18.dp)),
                    contentAlignment = Alignment.Center,
                ) {
                    Text("F", color = Color.White, fontSize = 34.sp, fontWeight = FontWeight.ExtraBold)
                }
                Spacer(Modifier.height(14.dp))
                Text("供应链控制塔", color = Color.White, fontSize = 24.sp, fontWeight = FontWeight.Bold)
                Spacer(Modifier.height(4.dp))
                Text("SC Control Tower", color = Color.White.copy(alpha = 0.8f), fontSize = 12.sp)
                Spacer(Modifier.height(6.dp))
                Text("移动工作台 · 随时随地处理业务", color = Color.White.copy(alpha = 0.82f), fontSize = 12.sp)
                Spacer(Modifier.height(8.dp))
                Text(
                    text = "服务：$serverLabel · v${BuildConfig.VERSION_NAME}",
                    color = Color.White.copy(alpha = 0.55f),
                    fontSize = 10.sp,
                )
            }
        }

        Surface(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp)
                .padding(top = 16.dp),
            color = MaterialTheme.colorScheme.surface,
            shape = RoundedCornerShape(22.dp),
            shadowElevation = 2.dp,
        ) {
            Column(modifier = Modifier.padding(20.dp)) {
                Text("账号登录", color = OpsInk, fontSize = 18.sp, fontWeight = FontWeight.Bold)
                Spacer(Modifier.height(18.dp))

                OutlinedTextField(
                    value = state.usercode,
                    onValueChange = vm::onUsercodeChange,
                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("账号") },
                    singleLine = true,
                    shape = RoundedCornerShape(14.dp),
                    colors = fieldColors(),
                    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Next),
                )
                Spacer(Modifier.height(12.dp))
                OutlinedTextField(
                    value = state.password,
                    onValueChange = vm::onPasswordChange,
                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("密码") },
                    singleLine = true,
                    shape = RoundedCornerShape(14.dp),
                    visualTransformation = PasswordVisualTransformation(),
                    colors = fieldColors(),
                    keyboardOptions = KeyboardOptions(
                        keyboardType = KeyboardType.Password,
                        imeAction = ImeAction.Done,
                    ),
                    keyboardActions = KeyboardActions(onDone = {
                        focusManager.clearFocus()
                        vm.login()
                    }),
                )

                if (!state.error.isNullOrBlank()) {
                    Spacer(Modifier.height(10.dp))
                    Text(state.error!!, color = OpsRed, fontSize = 12.sp)
                }

                Spacer(Modifier.height(20.dp))
                PrimaryButton(
                    text = "登录",
                    loading = state.loading,
                    onClick = {
                        focusManager.clearFocus()
                        vm.login()
                    },
                )

                Spacer(Modifier.height(14.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text("默认服务地址可在配置中心修改", color = OpsMuted, fontSize = 11.sp)
                    Text(
                        text = "配置中心 ›",
                        color = OpsPurple,
                        fontSize = 11.sp,
                        modifier = Modifier.clickable { onOpenServerConfig() },
                    )
                }
            }
        }

        Spacer(Modifier.height(30.dp))
        Text(
            text = "© 2026 供应链控制塔 · v${BuildConfig.VERSION_NAME} (${BuildConfig.VERSION_CODE})",
            color = OpsMuted,
            fontSize = 10.sp,
            modifier = Modifier
                .fillMaxWidth()
                .padding(bottom = 24.dp),
            textAlign = androidx.compose.ui.text.style.TextAlign.Center,
        )
    }
}

@Composable
private fun fieldColors() = OutlinedTextFieldDefaults.colors(
    focusedBorderColor = OpsPurple,
    unfocusedBorderColor = OpsPurpleLight,
    focusedLabelColor = OpsPurple,
    cursorColor = OpsPurple,
)
