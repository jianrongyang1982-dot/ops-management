package com.westlake.ops.ui.profile

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.westlake.ops.OpsApp
import com.westlake.ops.data.api.ApiClient
import com.westlake.ops.data.model.RoleInfo
import com.westlake.ops.data.model.UserProfile
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class ProfileUiState(
    val loading: Boolean = false,
    val profile: UserProfile? = null,
    val role: RoleInfo? = null,
    val error: String? = null,
)

class ProfileViewModel : ViewModel() {

    private val _state = MutableStateFlow(
        ProfileUiState(
            profile = UserProfile(
                usercode = OpsApp.prefs.usercode,
                accountname = OpsApp.prefs.accountName,
                displayName = OpsApp.prefs.displayName,
            ),
        ),
    )
    val state: StateFlow<ProfileUiState> = _state.asStateFlow()

    init {
        load()
    }

    fun load() {
        if (_state.value.loading) return
        _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch {
            try {
                val profile = ApiClient.service.me()
                val role = runCatching { ApiClient.service.myRole() }.getOrNull()
                OpsApp.prefs.usercode = profile.usercode ?: OpsApp.prefs.usercode
                OpsApp.prefs.accountName = profile.accountname ?: OpsApp.prefs.accountName
                OpsApp.prefs.displayName = profile.displayName ?: OpsApp.prefs.displayName
                _state.update { it.copy(loading = false, profile = profile, role = role) }
            } catch (e: Exception) {
                _state.update { it.copy(loading = false, error = e.message ?: "加载失败") }
            }
        }
    }
}
