package com.westlake.ops.data.model

import com.google.gson.annotations.SerializedName

data class ServerConfig(
    val protocol: String = "http",
    val host: String = "",
    val port: String = "",
    val prefix: String = "/api",
)

data class LoginRequest(
    val usercode: String,
    val password: String,
)

data class LoginResponse(
    @SerializedName("access_token") val accessToken: String? = null,
    @SerializedName("token_type") val tokenType: String? = null,
    val usercode: String? = null,
    val accountname: String? = null,
    @SerializedName("display_name") val displayName: String? = null,
)

data class RoleInfo(
    val postcode: String? = null,
    val postname: String? = null,
    val deptname: String? = null,
    val roles: List<String>? = emptyList(),
    @SerializedName("is_it_admin") val isItAdmin: Boolean? = false,
    @SerializedName("is_handler") val isHandler: Boolean? = false,
)

data class IssueItem(
    val id: Long? = null,
    @SerializedName("issue_no") val issueNo: String? = null,
    val title: String? = null,
    val description: String? = null,
    @SerializedName("issue_type_name") val issueTypeName: String? = null,
    @SerializedName("priority_name") val priorityName: String? = null,
    @SerializedName("status_name") val statusName: String? = null,
    @SerializedName("reporter_name") val reporterName: String? = null,
    @SerializedName("assignee_name") val assigneeName: String? = null,
    @SerializedName("created_time") val createdTime: String? = null,
)

data class NoticeItem(
    val id: Long? = null,
    val title: String? = null,
    val summary: String? = null,
    @SerializedName("publisher_name") val publisherName: String? = null,
    @SerializedName("published_time") val publishedTime: String? = null,
    @SerializedName("is_read") val isRead: Int? = 0,
    val status: String? = null,
)

data class NoticeDetail(
    val id: Long? = null,
    val title: String? = null,
    val summary: String? = null,
    val content: String? = null,
    @SerializedName("publisher_name") val publisherName: String? = null,
    @SerializedName("published_time") val publishedTime: String? = null,
    @SerializedName("is_read") val isRead: Int? = 0,
)

data class MessageItem(
    val id: Long? = null,
    @SerializedName("issue_id") val issueId: Long? = null,
    val type: String? = null,
    @SerializedName("type_name") val typeName: String? = null,
    val title: String? = null,
    val content: String? = null,
    @SerializedName("is_read") val isRead: Int? = 0,
    @SerializedName("created_time") val createdTime: String? = null,
    @SerializedName("issue_title") val issueTitle: String? = null,
    @SerializedName("issue_status") val issueStatus: Int? = null,
)

data class MessagePage(
    val items: List<MessageItem>? = emptyList(),
    val total: Int? = 0,
    val page: Int? = 1,
    @SerializedName("page_size") val pageSize: Int? = 50,
    val unread: Int? = 0,
)

data class UserProfile(
    val usercode: String? = null,
    val accountname: String? = null,
    @SerializedName("display_name") val displayName: String? = null,
)

data class ChangePasswordRequest(
    @SerializedName("old_password") val oldPassword: String,
    @SerializedName("new_password") val newPassword: String,
    @SerializedName("confirm_password") val confirmPassword: String,
)

data class ReportConfig(
    val code: String? = null,
    val name: String? = null,
    val tip: String? = null,
    val ready: Boolean? = false,
    val filters: List<ReportFilter>? = emptyList(),
    val columns: List<ReportColumn>? = emptyList(),
)

data class ReportFilter(
    val key: String? = null,
    val label: String? = null,
    val type: String? = null,
)

data class ReportColumn(
    val prop: String? = null,
    val label: String? = null,
)

data class ReportQueryResult(
    val items: List<Map<String, Any?>>? = emptyList(),
    val total: Int? = 0,
    val ready: Boolean? = false,
    val summary: List<Map<String, Any?>>? = emptyList(),
    val error: String? = null,
)

data class IssueLog(
    val action: String? = null,
    @SerializedName("action_name") val actionName: String? = null,
    val operator: String? = null,
    @SerializedName("operator_name") val operatorName: String? = null,
    val content: String? = null,
    @SerializedName("created_time") val createdTime: String? = null,
)

data class IssueAttachment(
    val id: Long? = null,
    @SerializedName("file_name") val fileName: String? = null,
    @SerializedName("file_size") val fileSize: Long? = 0,
    @SerializedName("file_type") val fileType: String? = null,
    val uploader: String? = null,
    @SerializedName("created_time") val createdTime: String? = null,
)

data class IssueDetail(
    val id: Long? = null,
    @SerializedName("issue_no") val issueNo: String? = null,
    val title: String? = null,
    val description: String? = null,
    @SerializedName("issue_type") val issueType: Int? = 1,
    @SerializedName("issue_type_name") val issueTypeName: String? = null,
    val module: String? = null,
    val priority: Int? = 3,
    @SerializedName("priority_name") val priorityName: String? = null,
    val status: Int? = 1,
    @SerializedName("status_name") val statusName: String? = null,
    @SerializedName("reporter_name") val reporterName: String? = null,
    @SerializedName("assignee_name") val assigneeName: String? = null,
    @SerializedName("created_time") val createdTime: String? = null,
    @SerializedName("updated_time") val updatedTime: String? = null,
    val logs: List<IssueLog>? = emptyList(),
    val attachments: List<IssueAttachment>? = emptyList(),
)

data class IssueCreateRequest(
    val title: String,
    val description: String = "",
    @SerializedName("issue_type") val issueType: Int = 1,
    val module: String = "",
    val priority: Int = 3,
    @SerializedName("requirement_json") val requirementJson: String = "",
)

data class ProcessRequest(val content: String)
data class VerifyRequest(val passed: Boolean, val remark: String = "")
data class CancelRequest(val remark: String = "")

data class PageResult<T>(
    val items: List<T>? = emptyList(),
    val total: Int? = 0,
    val page: Int? = 1,
    @SerializedName("page_size") val pageSize: Int? = 20,
)

data class AppVersionInfo(
    val update: Boolean? = false,
    val latest: String? = null,
    @SerializedName("versionCode") val versionCode: Int? = 0,
    val type: String? = null,
    val url: String? = null,
    val sha256: String? = null,
    val force: Boolean? = false,
    val note: String? = null,
)
