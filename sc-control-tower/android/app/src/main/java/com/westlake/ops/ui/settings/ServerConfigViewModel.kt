package com.westlake.ops.ui.settings

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.westlake.ops.OpsApp
import com.westlake.ops.data.AppPrefs
import com.westlake.ops.data.model.ServerConfig
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import okhttp3.OkHttpClient
import okhttp3.Request
import java.util.concurrent.TimeUnit

data class ServerConfigUiState(
    val protocol: String = "http",
    val host: String = "",
    val port: String = "",
    val prefix: String = "/api",
    val testing: Boolean = false,
    val message: String? = null,
    val saved: Boolean = false,
    val requiresLogin: Boolean = false,
)

class ServerConfigViewModel : ViewModel() {

    private val initial = OpsApp.prefs.serverConfig()
    private val initialBase = OpsApp.prefs.apiBase()

    private val _state = MutableStateFlow(
        ServerConfigUiState(
            protocol = initial.protocol,
            host = initial.host,
            port = initial.port,
            prefix = initial.prefix,
        ),
    )
    val state: StateFlow<ServerConfigUiState> = _state.asStateFlow()

    fun onProtocolChange(value: String) = _state.update { it.copy(protocol = value, message = null) }
    fun onHostChange(value: String) = _state.update { it.copy(host = value, message = null) }
    fun onPortChange(value: String) = _state.update { it.copy(port = value.filter(Char::isDigit), message = null) }
    fun onPrefixChange(value: String) = _state.update { it.copy(prefix = value, message = null) }

    fun currentConfig(): ServerConfig = AppPrefs.normalize(
        ServerConfig(_state.value.protocol, _state.value.host, _state.value.port, _state.value.prefix),
    )

    fun preview(): String = AppPrefs.baseOf(currentConfig())

    fun resetDefault() {
        _state.update {
            it.copy(
                protocol = "http",
                host = AppPrefs.DEFAULT_HOST,
                port = AppPrefs.DEFAULT_PORT,
                prefix = AppPrefs.DEFAULT_PREFIX,
                message = "已填入默认地址，保存后生效",
            )
        }
    }

    private fun validate(): String? {
        val cfg = currentConfig()
        if (cfg.host.isBlank()) return "请填写服务地址"
        if (!Regex("^[a-zA-Z0-9.-]+$").matches(cfg.host)) return "服务地址格式不正确"
        if (cfg.port.isNotBlank() && (cfg.port.toIntOrNull() == null || cfg.port.toInt() !in 1..65535)) {
            return "端口号范围 1-65535"
        }
        return null
    }

    fun testConnection() {
        val error = validate()
        if (error != null) {
            _state.update { it.copy(message = error) }
            return
        }
        val base = preview().trimEnd('/')
        _state.update { it.copy(testing = true, message = null) }
        viewModelScope.launch(Dispatchers.IO) {
            val result = try {
                val url = "$base/app/version?platform=android&version=0.0.0&code=0&wgt=0.0.0"
                val client = OkHttpClient.Builder()
                    .connectTimeout(6, TimeUnit.SECONDS)
                    .readTimeout(6, TimeUnit.SECONDS)
                    .build()
                client.newCall(Request.Builder().url(url).get().build()).execute().use { response ->
                    if (response.isSuccessful) "连接成功" else "服务已响应（HTTP ${response.code}）"
                }
            } catch (e: Exception) {
                e.message ?: "连接失败，请检查地址和端口"
            }
            _state.update { it.copy(testing = false, message = result) }
        }
    }

    fun save() {
        val error = validate()
        if (error != null) {
            _state.update { it.copy(message = error) }
            return
        }
        val cfg = OpsApp.prefs.saveServerConfig(currentConfig())
        val newBase = AppPrefs.baseOf(cfg)
        val requiresLogin = OpsApp.prefs.token.isNotBlank() && newBase != initialBase
        if (requiresLogin) OpsApp.prefs.clearSession()
        _state.update {
            it.copy(
                protocol = cfg.protocol,
                host = cfg.host,
                port = cfg.port,
                prefix = cfg.prefix,
                saved = true,
                requiresLogin = requiresLogin,
                message = if (requiresLogin) "配置已保存，请重新登录" else "配置已保存",
            )
        }
    }
}
