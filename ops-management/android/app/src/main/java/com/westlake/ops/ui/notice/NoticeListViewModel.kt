package com.westlake.ops.ui.notice

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.westlake.ops.data.api.ApiClient
import com.westlake.ops.data.api.ApiErrors
import com.westlake.ops.data.model.NoticeItem
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class NoticeListUiState(
    val loading: Boolean = false,
    val items: List<NoticeItem> = emptyList(),
    val error: String? = null,
)

class NoticeListViewModel : ViewModel() {

    private val _state = MutableStateFlow(NoticeListUiState())
    val state: StateFlow<NoticeListUiState> = _state.asStateFlow()

    init {
        load()
    }

    fun load() {
        if (_state.value.loading) return
        _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch {
            try {
                val result = ApiClient.service.notices(page = 1, pageSize = 50)
                _state.update { it.copy(loading = false, items = result.items.orEmpty()) }
            } catch (e: Exception) {
                _state.update { it.copy(loading = false, error = ApiErrors.message(e)) }
            }
        }
    }
}
