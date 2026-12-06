package com.westlake.ops.ui.login

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.westlake.ops.OpsApp
import com.westlake.ops.data.api.ApiClient
import com.westlake.ops.data.api.ApiErrors
import com.westlake.ops.data.model.LoginRequest
import com.westlake.ops.util.HashUtils
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class LoginUiState(
    val usercode: String = "",
    val password: String = "",
    val loading: Boolean = false,
    val error: String? = null,
    val success: Boolean = false,
)

class LoginViewModel : ViewModel() {

    private val _state = MutableStateFlow(
        LoginUiState(usercode = OpsApp.prefs.savedUsercode),
    )
    val state: StateFlow<LoginUiState> = _state.asStateFlow()

    fun onUsercodeChange(value: String) {
        _state.update { it.copy(usercode = value, error = null) }
    }

    fun onPasswordChange(value: String) {
        _state.update { it.copy(password = value, error = null) }
    }

    fun login() {
        val current = _state.value
        val usercode = current.usercode.trim()
        if (usercode.isBlank() || current.password.isBlank()) {
            _state.update { it.copy(error = "请输入账号和密码") }
            return
        }
        if (current.loading) return

        _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch {
            try {
                val hash = HashUtils.stage1(usercode, current.password)
                val result = ApiClient.service.login(LoginRequest(usercode, hash))
                val token = result.accessToken
                if (token.isNullOrBlank()) {
                    _state.update { it.copy(loading = false, error = "登录响应缺少 token") }
                    return@launch
                }
                OpsApp.prefs.token = token
                OpsApp.prefs.usercode = result.usercode ?: usercode
                OpsApp.prefs.accountName = result.accountname.orEmpty()
                OpsApp.prefs.displayName = result.displayName.orEmpty()
                OpsApp.prefs.savedUsercode = usercode
                _state.update { it.copy(loading = false, success = true, password = "") }
            } catch (e: Exception) {
                _state.update { it.copy(loading = false, error = ApiErrors.message(e)) }
            }
        }
    }
}
