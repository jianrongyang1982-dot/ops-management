package com.westlake.ops.ui.workbench

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.westlake.ops.data.api.ApiClient
import com.westlake.ops.data.api.ApiErrors
import com.westlake.ops.data.model.NoticeItem
import com.westlake.ops.data.model.RoleInfo
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class WorkbenchUiState(
    val loading: Boolean = false,
    val pending: Int = 0,
    val processing: Int = 0,
    val verify: Int = 0,
    val total: Int = 0,
    val role: RoleInfo? = null,
    val notices: List<NoticeItem> = emptyList(),
    val error: String? = null,
)

class WorkbenchViewModel : ViewModel() {

    private val _state = MutableStateFlow(WorkbenchUiState())
    val state: StateFlow<WorkbenchUiState> = _state.asStateFlow()

    init {
        load()
    }

    fun load() {
        if (_state.value.loading) return
        _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch {
            try {
                val dashboard = ApiClient.service.dashboard("my")
                val role = runCatching { ApiClient.service.myRole() }.getOrNull()
                val notices = runCatching { ApiClient.service.notices(page = 1, pageSize = 3) }
                    .getOrNull()?.items.orEmpty()
                _state.update {
                    it.copy(
                        loading = false,
                        pending = dashboard["待处理"] ?: 0,
                        processing = dashboard["处理中"] ?: 0,
                        verify = dashboard["待验证"] ?: 0,
                        total = dashboard["全部"] ?: 0,
                        role = role,
                        notices = notices,
                        error = null,
                    )
                }
            } catch (e: Exception) {
                _state.update { it.copy(loading = false, error = ApiErrors.message(e)) }
            }
        }
    }
}
