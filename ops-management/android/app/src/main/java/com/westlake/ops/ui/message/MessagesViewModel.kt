package com.westlake.ops.ui.message

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.westlake.ops.data.api.ApiClient
import com.westlake.ops.data.api.ApiErrors
import com.westlake.ops.data.model.MessageItem
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class MessagesUiState(
    val loading: Boolean = false,
    val acting: Boolean = false,
    val unreadOnly: Boolean = false,
    val items: List<MessageItem> = emptyList(),
    val unread: Int = 0,
    val error: String? = null,
)

class MessagesViewModel : ViewModel() {

    private val _state = MutableStateFlow(MessagesUiState())
    val state: StateFlow<MessagesUiState> = _state.asStateFlow()

    init {
        load()
    }

    fun load(unreadOnly: Boolean = _state.value.unreadOnly) {
        if (_state.value.loading) return
        _state.update { it.copy(loading = true, unreadOnly = unreadOnly, error = null) }
        viewModelScope.launch {
            try {
                val result = ApiClient.service.messages(unreadOnly = unreadOnly, page = 1, pageSize = 50)
                _state.update {
                    it.copy(
                        loading = false,
                        items = result.items.orEmpty(),
                        unread = result.unread ?: 0,
                    )
                }
            } catch (e: Exception) {
                _state.update { it.copy(loading = false, error = ApiErrors.message(e)) }
            }
        }
    }

    fun toggleUnread() {
        load(!_state.value.unreadOnly)
    }

    fun markRead(message: MessageItem) {
        val id = message.id ?: return
        if (_state.value.acting) return
        _state.update { it.copy(acting = true) }
        viewModelScope.launch {
            try {
                ApiClient.service.markMessageRead(id)
                _state.update { it.copy(acting = false) }
                load()
            } catch (e: Exception) {
                _state.update { it.copy(acting = false, error = ApiErrors.message(e)) }
            }
        }
    }

    fun markAllRead() {
        if (_state.value.acting) return
        _state.update { it.copy(acting = true) }
        viewModelScope.launch {
            try {
                ApiClient.service.markAllMessagesRead()
                _state.update { it.copy(acting = false) }
                load()
            } catch (e: Exception) {
                _state.update { it.copy(acting = false, error = ApiErrors.message(e)) }
            }
        }
    }
}
