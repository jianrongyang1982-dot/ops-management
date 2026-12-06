package com.westlake.ops.ui.update

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.westlake.ops.util.ApkInstaller
import com.westlake.ops.ui.theme.OpsMuted
import com.westlake.ops.ui.theme.OpsPurple
import com.westlake.ops.ui.theme.OpsRed

@Composable
fun UpdateHost(vm: UpdateViewModel = viewModel()) {
    val state by vm.state.collectAsState()
    val context = LocalContext.current
    val info = state.info ?: return

    AlertDialog(
        onDismissRequest = { vm.dismiss() },
        title = {
            Text(
                text = "发现新版本 ${info.latest.orEmpty()}",
                fontSize = 17.sp,
                fontWeight = FontWeight.Bold,
            )
        },
        text = {
            Column {
                if (!info.note.isNullOrBlank()) {
                    Text(info.note.orEmpty(), fontSize = 13.sp, lineHeight = 20.sp)
                } else {
                    Text("建议更新到最新版本以获得更好的体验", fontSize = 13.sp)
                }
                Spacer(Modifier.height(12.dp))
                if (state.downloading) {
                    LinearProgressIndicator(
                        progress = { state.progress / 100f },
                        modifier = Modifier.fillMaxWidth(),
                        color = OpsPurple,
                    )
                    Spacer(Modifier.height(6.dp))
                    Text("下载中 ${state.progress}%", color = OpsMuted, fontSize = 11.sp)
                }
                if (state.downloadedFile != null) {
                    Text("下载完成，可以安装", color = OpsPurple, fontSize = 12.sp)
                }
                if (!state.error.isNullOrBlank()) {
                    Spacer(Modifier.height(8.dp))
                    Text(state.error!!, color = OpsRed, fontSize = 12.sp)
                }
            }
        },
        confirmButton = {
            TextButton(
                onClick = {
                    val file = state.downloadedFile
                    when {
                        state.downloading -> Unit
                        file != null -> {
                            val ok = ApkInstaller.install(context, file)
                            if (ok) {
                                vm.consumeDownloaded()
                                if (info.force != true) vm.dismiss()
                            }
                        }
                        else -> vm.download()
                    }
                },
                enabled = !state.downloading,
            ) {
                Text(
                    text = when {
                        state.downloading -> "下载中 ${state.progress}%"
                        state.downloadedFile != null -> "安装"
                        else -> "立即更新"
                    },
                    color = OpsPurple,
                    fontWeight = FontWeight.Bold,
                )
            }
        },
        dismissButton = {
            if (info.force != true) {
                TextButton(onClick = { vm.dismiss() }) {
                    Text("稍后", color = OpsMuted)
                }
            }
        },
    )
}
