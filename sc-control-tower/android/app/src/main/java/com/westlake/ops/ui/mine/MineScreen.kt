package com.westlake.ops.ui.mine

import android.widget.Toast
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
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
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
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.westlake.ops.BuildConfig
import com.westlake.ops.OpsApp
import com.westlake.ops.ui.components.SectionCard
import com.westlake.ops.ui.components.SectionTitle
import com.westlake.ops.ui.components.SettingRow
import com.westlake.ops.ui.components.StatCard
import com.westlake.ops.ui.theme.OpsBlue
import com.westlake.ops.ui.theme.OpsGreen
import com.westlake.ops.ui.theme.OpsMuted
import com.westlake.ops.ui.theme.OpsOrange
import com.westlake.ops.ui.theme.OpsPurple
import com.westlake.ops.ui.theme.OpsPurpleDark
import com.westlake.ops.ui.theme.OpsRed
import com.westlake.ops.util.AppExit

@Composable
fun MineScreen(
    onOpenServerConfig: () -> Unit,
    onOpenProfile: () -> Unit,
    onChangePassword: () -> Unit,
    onLoggedOut: () -> Unit,
    onOpenWorkorders: (Int?) -> Unit,
    modifier: Modifier = Modifier,
    vm: MineViewModel = viewModel(),
) {
    val state by vm.state.collectAsState()
    val context = LocalContext.current
    // 版本号取自构建配置（build.gradle.kts 的 versionName / versionCode），避免硬编码与实际 APK 不一致。
    val appVersion = "v${BuildConfig.VERSION_NAME} (${BuildConfig.VERSION_CODE})"
    val roleText = listOfNotNull(state.role?.deptname, state.role?.postname)
        .joinToString(" · ")
        .ifBlank { "供应链控制塔" }

    Column(
        modifier = modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .verticalScroll(rememberScrollState()),
    ) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .background(Brush.linearGradient(listOf(Color(0xFF7B6CF0), OpsPurple, OpsPurpleDark)))
                .statusBarsPadding()
                .padding(horizontal = 20.dp, vertical = 18.dp),
        ) {
            Column {
                Text("我的", color = Color.White, fontSize = 24.sp, fontWeight = FontWeight.Bold)
                Spacer(Modifier.height(16.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(
                        modifier = Modifier
                            .size(56.dp)
                            .background(Color.White.copy(alpha = 0.22f), CircleShape),
                        contentAlignment = Alignment.Center,
                    ) {
                        Text(
                            text = state.displayName.take(1).ifBlank { "U" },
                            color = Color.White,
                            fontSize = 22.sp,
                            fontWeight = FontWeight.Bold,
                        )
                    }
                    Spacer(Modifier.size(12.dp))
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            text = state.displayName.ifBlank { OpsApp.prefs.usercode },
                            color = Color.White,
                            fontSize = 18.sp,
                            fontWeight = FontWeight.Bold,
                        )
                        Spacer(Modifier.height(4.dp))
                        Text(roleText, color = Color.White.copy(alpha = 0.78f), fontSize = 12.sp)
                    }
                }
                Spacer(Modifier.height(18.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    StatCard(
                        state.pending.toString(),
                        "待处理",
                        OpsOrange,
                        modifier = Modifier
                            .weight(1f)
                            .clickable { onOpenWorkorders(1) },
                    )
                    StatCard(
                        state.processing.toString(),
                        "服务中",
                        OpsBlue,
                        modifier = Modifier
                            .weight(1f)
                            .clickable { onOpenWorkorders(3) },
                    )
                    StatCard(
                        state.verify.toString(),
                        "待验证",
                        OpsGreen,
                        modifier = Modifier
                            .weight(1f)
                            .clickable { onOpenWorkorders(4) },
                    )
                }
            }
        }

        Column(modifier = Modifier.padding(horizontal = 16.dp, vertical = 14.dp)) {
            SectionCard {
                SectionTitle("设置")
                Spacer(Modifier.height(4.dp))
                SettingRow("个人资料", onClick = onOpenProfile)
                SettingRow("修改密码", onClick = onChangePassword)
                SettingRow("配置中心", value = state.serverBase, onClick = onOpenServerConfig)
                SettingRow(
                    "关于我们",
                    value = appVersion,
                    onClick = {
                        Toast.makeText(
                            context,
                            "供应链控制塔 · Android 原生版 $appVersion",
                            Toast.LENGTH_SHORT,
                        ).show()
                    },
                )
                SettingRow(
                    title = "退出APP",
                    onClick = { AppExit.now(context) },
                    showArrow = false,
                    showDivider = false,
                    titleColor = OpsRed,
                )
            }

            Spacer(Modifier.height(16.dp))
            Button(
                onClick = {
                    vm.logout()
                    onLoggedOut()
                },
                modifier = Modifier
                    .fillMaxWidth()
                    .height(50.dp),
                shape = RoundedCornerShape(14.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = MaterialTheme.colorScheme.surface,
                    contentColor = OpsRed,
                ),
            ) {
                Text("退出登录", fontSize = 15.sp, fontWeight = FontWeight.Bold)
            }

            Spacer(Modifier.height(20.dp))
            Text(
                "供应链控制塔 · Android 原生版 $appVersion",
                modifier = Modifier.fillMaxWidth(),
                color = OpsMuted,
                fontSize = 10.sp,
                textAlign = androidx.compose.ui.text.style.TextAlign.Center,
            )
            Spacer(Modifier.height(20.dp))
        }
    }
}
