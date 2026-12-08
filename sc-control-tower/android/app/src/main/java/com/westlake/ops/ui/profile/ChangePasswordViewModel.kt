package com.westlake.ops.ui.profile

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.westlake.ops.OpsApp
import com.westlake.ops.data.api.ApiClient
import com.westlake.ops.data.api.ApiErrors
import com.westlake.ops.data.model.ChangePasswordRequest
import com.westlake.ops.util.HashUtils
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class ChangePasswordUiState(
    val oldPassword: String = "",
    val newPassword: String = "",
    val confirmPassword: String = "",
    val loading: Boolean = false,
    val error: String? = null,
    val success: Boolean = false,
)

class ChangePasswordViewModel : ViewModel() {

    private val _state = MutableStateFlow(ChangePasswordUiState())
    val state: StateFlow<ChangePasswordUiState> = _state.asStateFlow()

    fun onOldChange(v: String) = _state.update { it.copy(oldPassword = v, error = null) }
    fun onNewChange(v: String) = _state.update { it.copy(newPassword = v, error = null) }
    fun onConfirmChange(v: String) = _state.update { it.copy(confirmPassword = v, error = null) }

    fun submit() {
        val s = _state.value
        if (s.oldPassword.isBlank() || s.newPassword.isBlank() || s.confirmPassword.isBlank()) {
            _state.update { it.copy(error = "请填写完整") }
            return
        }
        if (s.newPassword != s.confirmPassword) {
            _state.update { it.copy(error = "两次新密码不一致") }
            return
        }
        if (s.newPassword.length < 6) {
            _state.update { it.copy(error = "新密码至少 6 位") }
            return
        }
        if (s.loading) return
        _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch {
            try {
                ApiClient.service.changePassword(
                    ChangePasswordRequest(
                        oldPassword = HashUtils.stage1(OpsApp.prefs.usercode, s.oldPassword),
                        newPassword = HashUtils.stage1(OpsApp.prefs.usercode, s.newPassword),
                        confirmPassword = HashUtils.stage1(OpsApp.prefs.usercode, s.confirmPassword),
                    ),
                )
                OpsApp.prefs.clearSession()
                _state.update { it.copy(loading = false, success = true) }
            } catch (e: Exception) {
                _state.update { it.copy(loading = false, error = ApiErrors.message(e)) }
            }
        }
    }
}
