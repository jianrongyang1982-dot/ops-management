package com.westlake.ops.ui.update

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.westlake.ops.BuildConfig
import com.westlake.ops.OpsApp
import com.westlake.ops.data.api.ApiClient
import com.westlake.ops.data.model.AppVersionInfo
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import okhttp3.OkHttpClient
import okhttp3.Request
import java.io.File
import java.io.FileOutputStream
import java.security.MessageDigest
import java.util.concurrent.TimeUnit

data class UpdateUiState(
    val visible: Boolean = false,
    val info: AppVersionInfo? = null,
    val downloading: Boolean = false,
    val progress: Int = 0,
    val downloadedFile: File? = null,
    val error: String? = null,
)

class UpdateViewModel(
    application: Application,
) : AndroidViewModel(application) {

    private val _state = MutableStateFlow(UpdateUiState())
    val state: StateFlow<UpdateUiState> = _state.asStateFlow()

    private var checked = false

    init {
        checkForUpdate()
    }

    fun checkForUpdate(force: Boolean = false) {
        if (checked && !force) return
        checked = true
        viewModelScope.launch {
            try {
                val info = ApiClient.service.appVersion(
                    platform = "android",
                    version = BuildConfig.VERSION_NAME,
                    code = BuildConfig.VERSION_CODE,
                    wgt = BuildConfig.VERSION_NAME,
                )
                val url = info.url.orEmpty()
                val isApk = info.type.equals("full", true)
                    || info.type.equals("apk", true)
                    || url.endsWith(".apk", true)
                if (info.update == true && isApk) {
                    _state.update { it.copy(visible = true, info = info, error = null) }
                }
            } catch (_: Exception) {
                // 启动时版本检查失败不打扰用户，用户可以下次启动再检查
            }
        }
    }

    fun dismiss() {
        if (_state.value.info?.force == true) return
        _state.update { it.copy(visible = false) }
    }

    fun download() {
        val info = _state.value.info ?: return
        if (_state.value.downloading) return
        val url = resolveUrl(info.url.orEmpty())
        if (url.isBlank()) {
            _state.update { it.copy(error = "下载地址无效") }
            return
        }

        _state.update { it.copy(downloading = true, progress = 0, error = null, downloadedFile = null) }
        viewModelScope.launch(Dispatchers.IO) {
            try {
                val client = OkHttpClient.Builder()
                    .connectTimeout(15, TimeUnit.SECONDS)
                    .readTimeout(60, TimeUnit.SECONDS)
                    .build()
                val request = Request.Builder().url(url).get().build()
                client.newCall(request).execute().use { response ->
                    if (!response.isSuccessful) {
                        throw IllegalStateException("下载失败（HTTP ${response.code}）")
                    }
                    // 地址若被 SPA 兜底命中会返回 index.html，提前拦截，避免误报成校验失败
                    val contentType = response.header("Content-Type").orEmpty()
                    if (contentType.contains("text/html", true)) {
                        throw IllegalStateException("更新地址返回了网页，请检查服务器更新包配置")
                    }
                    val body = response.body ?: throw IllegalStateException("下载内容为空")
                    val contentLength = body.contentLength()
                    val file = targetFile(url)
                    file.parentFile?.mkdirs()
                    if (file.exists()) file.delete()

                    val digest = MessageDigest.getInstance("SHA-256")
                    body.byteStream().use { input ->
                        FileOutputStream(file).use { output ->
                            val buffer = ByteArray(8192)
                            var read: Int
                            var total = 0L
                            while (input.read(buffer).also { read = it } != -1) {
                                output.write(buffer, 0, read)
                                digest.update(buffer, 0, read)
                                total += read
                                if (contentLength > 0) {
                                    val percent = ((total * 100) / contentLength).toInt().coerceIn(0, 100)
                                    if (percent != _state.value.progress) {
                                        _state.update { it.copy(progress = percent) }
                                    }
                                }
                            }
                            output.flush()
                        }
                    }

                    val expected = info.sha256?.trim()?.lowercase()
                    if (!expected.isNullOrBlank()) {
                        val actual = digest.digest().joinToString("") { "%02x".format(it) }
                        if (actual != expected) {
                            file.delete()
                            throw IllegalStateException("安装包校验失败，请重新下载")
                        }
                    }

                    _state.update { it.copy(downloading = false, progress = 100, downloadedFile = file) }
                }
            } catch (e: Exception) {
                _state.update { it.copy(downloading = false, error = e.message ?: "下载失败") }
            }
        }
    }

    fun consumeDownloaded() {
        _state.update { it.copy(downloadedFile = null) }
    }

    private fun resolveUrl(url: String): String {
        val raw = url.trim()
        if (raw.isBlank()) return ""
        if (raw.startsWith("http", true)) return raw
        val origin = OpsApp.prefs.apiOrigin().trimEnd('/')
        if (origin.isBlank()) return ""
        // 统一去掉前导斜杠后只拼一个 "/"，避免 //app-releases 命中 SPA 兜底返回 index.html
        return "$origin/${raw.trimStart('/')}"
    }

    private fun targetFile(url: String): File {
        val name = url.substringBefore('?').substringAfterLast('/').ifBlank { "ops-update.apk" }
        val safeName = if (name.endsWith(".apk", true)) name else "$name.apk"
        return File(getApplication<Application>().filesDir, "updates/$safeName")
    }
}
