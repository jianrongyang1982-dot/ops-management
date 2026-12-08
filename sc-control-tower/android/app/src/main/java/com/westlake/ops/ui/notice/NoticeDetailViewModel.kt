package com.westlake.ops.ui.notice

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.westlake.ops.data.api.ApiClient
import com.westlake.ops.data.api.ApiErrors
import com.westlake.ops.data.model.NoticeDetail
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class NoticeDetailUiState(
    val loading: Boolean = false,
    val detail: NoticeDetail? = null,
    val error: String? = null,
    val message: String? = null,
)

class NoticeDetailViewModel : ViewModel() {

    private val _state = MutableStateFlow(NoticeDetailUiState())
    val state: StateFlow<NoticeDetailUiState> = _state.asStateFlow()

    fun load(noticeId: Long) {
        _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch {
            try {
                val detail = ApiClient.service.noticeDetail(noticeId)
                _state.update { it.copy(loading = false, detail = detail) }
                if ((detail.isRead ?: 0) == 0) markRead(noticeId)
            } catch (e: Exception) {
                _state.update { it.copy(loading = false, error = ApiErrors.message(e)) }
            }
        }
    }

    fun markRead(noticeId: Long) {
        viewModelScope.launch {
            try {
                ApiClient.service.markNoticeRead(noticeId)
                _state.update {
                    it.copy(
                        message = "已标记为已读",
                        detail = it.detail?.copy(isRead = 1),
                    )
                }
            } catch (e: Exception) {
                _state.update { it.copy(error = ApiErrors.message(e)) }
            }
        }
    }
}
