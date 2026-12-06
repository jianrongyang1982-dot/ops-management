package com.westlake.ops.ui.workorder

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.westlake.ops.data.api.ApiClient
import com.westlake.ops.data.api.ApiErrors
import com.westlake.ops.data.model.CancelRequest
import com.westlake.ops.data.model.IssueDetail
import com.westlake.ops.data.model.ProcessRequest
import com.westlake.ops.data.model.VerifyRequest
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

private typealias ActionBlock = suspend () -> Map<String, Any?>

data class WorkorderDetailUiState(
    val loading: Boolean = false,
    val acting: Boolean = false,
    val detail: IssueDetail? = null,
    val error: String? = null,
    val message: String? = null,
    val changed: Boolean = false,
)

class WorkorderDetailViewModel : ViewModel() {

    private var currentId: Long? = null

    private val _state = MutableStateFlow(WorkorderDetailUiState())
    val state: StateFlow<WorkorderDetailUiState> = _state.asStateFlow()

    fun load(issueId: Long) {
        currentId = issueId
        _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch {
            try {
                val detail = ApiClient.service.issueDetail(issueId)
                _state.update { it.copy(loading = false, detail = detail) }
            } catch (e: Exception) {
                _state.update { it.copy(loading = false, error = ApiErrors.message(e)) }
            }
        }
    }

    fun start(issueId: Long) {
        act { ApiClient.service.startIssue(issueId) }
    }

    fun process(issueId: Long, content: String) {
        act { ApiClient.service.processIssue(issueId, ProcessRequest(content)) }
    }

    fun verify(issueId: Long, passed: Boolean, remark: String) {
        act { ApiClient.service.verifyIssue(issueId, VerifyRequest(passed, remark)) }
    }

    fun cancel(issueId: Long, remark: String) {
        act { ApiClient.service.cancelIssue(issueId, CancelRequest(remark)) }
    }

    private fun act(block: ActionBlock) {
        if (_state.value.acting) return
        _state.update { it.copy(acting = true, error = null, message = null) }
        viewModelScope.launch {
            try {
                block()
                val id = currentId
                if (id != null) {
                    load(id)
                } else {
                    _state.update { it.copy(acting = false, message = "操作成功") }
                }
            } catch (e: Exception) {
                _state.update { it.copy(acting = false, error = ApiErrors.message(e)) }
            }
        }
    }
}
