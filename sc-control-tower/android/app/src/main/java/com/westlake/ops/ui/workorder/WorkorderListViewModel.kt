package com.westlake.ops.ui.workorder

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.westlake.ops.data.api.ApiClient
import com.westlake.ops.data.api.ApiErrors
import com.westlake.ops.data.model.IssueItem
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class WorkorderListUiState(
    val loading: Boolean = false,
    val status: Int? = null,
    val items: List<IssueItem> = emptyList(),
    val error: String? = null,
)

class WorkorderListViewModel : ViewModel() {

    private val _state = MutableStateFlow(WorkorderListUiState())
    val state: StateFlow<WorkorderListUiState> = _state.asStateFlow()

    fun setStatus(status: Int?) {
        if (_state.value.status == status) return
        load(status)
    }

    fun load(status: Int? = _state.value.status) {
        if (_state.value.loading) return
        _state.update { it.copy(status = status, loading = true, error = null) }
        viewModelScope.launch {
            try {
                val result = ApiClient.service.issues(
                    scope = "my",
                    status = status,
                    page = 1,
                    pageSize = 50,
                )
                _state.update { it.copy(loading = false, items = result.items.orEmpty()) }
            } catch (e: Exception) {
                _state.update { it.copy(loading = false, error = ApiErrors.message(e)) }
            }
        }
    }
}
