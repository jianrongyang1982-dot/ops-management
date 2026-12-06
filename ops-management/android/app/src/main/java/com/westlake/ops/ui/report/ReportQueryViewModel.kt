package com.westlake.ops.ui.report

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.westlake.ops.data.api.ApiClient
import com.westlake.ops.data.api.ApiErrors
import com.westlake.ops.data.model.ReportColumn
import com.westlake.ops.data.model.ReportConfig
import com.westlake.ops.data.model.ReportFilter
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class ReportQueryUiState(
    val loading: Boolean = false,
    val querying: Boolean = false,
    val config: ReportConfig? = null,
    val filters: Map<String, String> = emptyMap(),
    val items: List<Map<String, Any?>> = emptyList(),
    val columns: List<ReportColumn> = emptyList(),
    val page: Int = 1,
    val pageSize: Int = 20,
    val total: Int = 0,
    val error: String? = null,
    val loaded: Boolean = false,
)

class ReportQueryViewModel : ViewModel() {

    private val _state = MutableStateFlow(ReportQueryUiState())
    val state: StateFlow<ReportQueryUiState> = _state.asStateFlow()

    fun loadConfig(code: String) {
        _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch {
            try {
                val configs = ApiClient.service.reports()
                val config = configs.firstOrNull { it.code == code }
                if (config == null) {
                    _state.update { it.copy(loading = false, error = "报表不存在") }
                    return@launch
                }
                _state.update {
                    it.copy(
                        loading = false,
                        config = config,
                        columns = config.columns.orEmpty(),
                        filters = initialFilters(config.filters.orEmpty()),
                    )
                }
            } catch (e: Exception) {
                _state.update { it.copy(loading = false, error = ApiErrors.message(e)) }
            }
        }
    }

    private fun initialFilters(filters: List<ReportFilter>): Map<String, String> {
        val map = mutableMapOf<String, String>()
        filters.forEach { f ->
            val key = f.key.orEmpty()
            if (key.isBlank()) return@forEach
            if (f.type == "daterange") {
                map["${key}__start"] = ""
                map["${key}__end"] = ""
            } else {
                map[key] = ""
            }
        }
        return map
    }

    fun onFilterChange(key: String, value: String) {
        _state.update { it.copy(filters = it.filters + (key to value)) }
    }

    fun query(page: Int = 1) {
        val config = _state.value.config ?: return
        if (_state.value.querying) return
        _state.update { it.copy(querying = true, error = null, page = page) }
        viewModelScope.launch {
            try {
                val params = buildParams(_state.value.config?.filters.orEmpty(), _state.value.filters)
                val result = ApiClient.service.reportQuery(
                    code = config.code.orEmpty(),
                    params = params,
                    page = page,
                    pageSize = _state.value.pageSize,
                )
                _state.update {
                    it.copy(
                        querying = false,
                        loaded = true,
                        items = result.items.orEmpty(),
                        total = result.total ?: 0,
                        columns = it.columns.ifEmpty { it.config?.columns.orEmpty() },
                    )
                }
            } catch (e: Exception) {
                _state.update { it.copy(querying = false, error = ApiErrors.message(e)) }
            }
        }
    }

    private fun buildParams(
        filters: List<ReportFilter>,
        values: Map<String, String>,
    ): Map<String, String> {
        val out = mutableMapOf<String, String>()
        filters.forEach { f ->
            val key = f.key.orEmpty()
            if (key.isBlank()) return@forEach
            if (f.type == "daterange") {
                val start = values["${key}__start"].orEmpty().trim()
                val end = values["${key}__end"].orEmpty().trim()
                if (start.isNotBlank() || end.isNotBlank()) {
                    out[key] = "[\"$start\",\"$end\"]"
                }
            } else {
                val value = values[key].orEmpty().trim()
                if (value.isNotBlank()) out[key] = value
            }
        }
        return out
    }
}
