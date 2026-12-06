package com.westlake.ops.ui.workorder

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.westlake.ops.data.api.ApiClient
import com.westlake.ops.data.api.ApiErrors
import com.westlake.ops.data.model.IssueCreateRequest
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class WorkorderCreateUiState(
    val title: String = "",
    val description: String = "",
    val module: String = "",
    val issueType: Int = 1,
    val priority: Int = 3,
    val loading: Boolean = false,
    val error: String? = null,
    val success: Boolean = false,
)

class WorkorderCreateViewModel : ViewModel() {

    private val _state = MutableStateFlow(WorkorderCreateUiState())
    val state: StateFlow<WorkorderCreateUiState> = _state.asStateFlow()

    fun onTitleChange(v: String) = _state.update { it.copy(title = v, error = null) }
    fun onDescriptionChange(v: String) = _state.update { it.copy(description = v, error = null) }
    fun onModuleChange(v: String) = _state.update { it.copy(module = v, error = null) }
    fun onTypeChange(v: Int) = _state.update { it.copy(issueType = v, error = null) }
    fun onPriorityChange(v: Int) = _state.update { it.copy(priority = v, error = null) }

    fun create() {
        val s = _state.value
        if (s.title.isBlank()) {
            _state.update { it.copy(error = "标题不能为空") }
            return
        }
        if (s.loading) return
        _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch {
            try {
                ApiClient.service.createIssue(
                    IssueCreateRequest(
                        title = s.title.trim(),
                        description = s.description.trim(),
                        issueType = s.issueType,
                        module = s.module.trim(),
                        priority = s.priority,
                    ),
                )
                _state.update { it.copy(loading = false, success = true) }
            } catch (e: Exception) {
                _state.update { it.copy(loading = false, error = ApiErrors.message(e)) }
            }
        }
    }
}
