package com.westlake.ops.ui.mine

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.westlake.ops.OpsApp
import com.westlake.ops.data.api.ApiClient
import com.westlake.ops.data.model.RoleInfo
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class MineUiState(
    val displayName: String = "",
    val role: RoleInfo? = null,
    val pending: Int = 0,
    val processing: Int = 0,
    val verify: Int = 0,
    val serverBase: String = "",
)

class MineViewModel : ViewModel() {

    private val _state = MutableStateFlow(
        MineUiState(
            displayName = OpsApp.prefs.accountName.ifBlank { OpsApp.prefs.usercode },
            serverBase = OpsApp.prefs.apiBase(),
        ),
    )
    val state: StateFlow<MineUiState> = _state.asStateFlow()

    fun refresh() {
        _state.update {
            it.copy(
                displayName = OpsApp.prefs.accountName.ifBlank { OpsApp.prefs.usercode },
                serverBase = OpsApp.prefs.apiBase(),
            )
        }
        viewModelScope.launch {
            val role = runCatching { ApiClient.service.myRole() }.getOrNull()
            val dashboard = runCatching { ApiClient.service.dashboard("my") }.getOrNull()
            _state.update {
                it.copy(
                    role = role,
                    pending = dashboard?.get("待处理") ?: it.pending,
                    processing = dashboard?.get("处理中") ?: it.processing,
                    verify = dashboard?.get("待验证") ?: it.verify,
                )
            }
        }
    }

    fun logout() {
        OpsApp.prefs.clearSession()
    }
}
