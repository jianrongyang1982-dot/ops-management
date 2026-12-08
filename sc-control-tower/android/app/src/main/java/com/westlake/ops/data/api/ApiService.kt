package com.westlake.ops.data.api

import com.westlake.ops.data.model.AppVersionInfo
import com.westlake.ops.data.model.CancelRequest
import com.westlake.ops.data.model.ChangePasswordRequest
import com.westlake.ops.data.model.IssueCreateRequest
import com.westlake.ops.data.model.IssueDetail
import com.westlake.ops.data.model.IssueItem
import com.westlake.ops.data.model.LoginRequest
import com.westlake.ops.data.model.LoginResponse
import com.westlake.ops.data.model.MessageItem
import com.westlake.ops.data.model.MessagePage
import com.westlake.ops.data.model.NoticeDetail
import com.westlake.ops.data.model.NoticeItem
import com.westlake.ops.data.model.PageResult
import com.westlake.ops.data.model.ProcessRequest
import com.westlake.ops.data.model.ReportConfig
import com.westlake.ops.data.model.ReportQueryResult
import com.westlake.ops.data.model.RoleInfo
import com.westlake.ops.data.model.UserProfile
import com.westlake.ops.data.model.VerifyRequest
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Path
import retrofit2.http.Query
import retrofit2.http.QueryMap

interface ApiService {

    @POST("auth/login")
    suspend fun login(@Body body: LoginRequest): LoginResponse

    @POST("auth/refresh")
    suspend fun refresh(): LoginResponse

    @GET("issue/my-role")
    suspend fun myRole(): RoleInfo

    @GET("issue/dashboard")
    suspend fun dashboard(@Query("scope") scope: String = "my"): Map<String, Int>

    @GET("issue/list")
    suspend fun issues(
        @Query("scope") scope: String = "my",
        @Query("status") status: Int? = null,
        @Query("keyword") keyword: String? = null,
        @Query("page") page: Int = 1,
        @Query("page_size") pageSize: Int = 50,
    ): PageResult<IssueItem>

    @GET("issue/{issue_id}")
    suspend fun issueDetail(@Path("issue_id") issueId: Long): IssueDetail

    @POST("issue/create")
    suspend fun createIssue(@Body body: IssueCreateRequest): Map<String, Any?>

    @POST("issue/{issue_id}/start")
    suspend fun startIssue(@Path("issue_id") issueId: Long): Map<String, Any?>

    @POST("issue/{issue_id}/process")
    suspend fun processIssue(
        @Path("issue_id") issueId: Long,
        @Body body: ProcessRequest,
    ): Map<String, Any?>

    @POST("issue/{issue_id}/verify")
    suspend fun verifyIssue(
        @Path("issue_id") issueId: Long,
        @Body body: VerifyRequest,
    ): Map<String, Any?>

    @POST("issue/{issue_id}/cancel")
    suspend fun cancelIssue(
        @Path("issue_id") issueId: Long,
        @Body body: CancelRequest,
    ): Map<String, Any?>

    @GET("notice/my/list")
    suspend fun notices(
        @Query("title") title: String? = null,
        @Query("is_read") isRead: Int? = null,
        @Query("page") page: Int = 1,
        @Query("page_size") pageSize: Int = 20,
    ): PageResult<NoticeItem>

    @GET("notice/my/{notice_id}")
    suspend fun noticeDetail(@Path("notice_id") noticeId: Long): NoticeDetail

    @POST("notice/my/{notice_id}/read")
    suspend fun markNoticeRead(@Path("notice_id") noticeId: Long): Map<String, Any?>

    @GET("report/{code}/query")
    suspend fun reportQuery(
        @Path("code") code: String,
        @QueryMap params: Map<String, String> = emptyMap(),
        @Query("page") page: Int = 1,
        @Query("page_size") pageSize: Int = 50,
    ): ReportQueryResult

    @GET("report/configs")
    suspend fun reports(@Query("lang") lang: String = "zhCN"): List<ReportConfig>

    @GET("auth/me")
    suspend fun me(): UserProfile

    @GET("issue/messages")
    suspend fun messages(
        @Query("unread_only") unreadOnly: Boolean = false,
        @Query("page") page: Int = 1,
        @Query("page_size") pageSize: Int = 50,
    ): MessagePage

    @POST("issue/messages/{msg_id}/read")
    suspend fun markMessageRead(@Path("msg_id") msgId: Long): Map<String, Any?>

    @POST("issue/messages/read-all")
    suspend fun markAllMessagesRead(): Map<String, Any?>

    @POST("system/change-password")
    suspend fun changePassword(@Body body: ChangePasswordRequest): Map<String, Any?>

    @GET("app/version")
    suspend fun appVersion(
        @Query("platform") platform: String = "android",
        @Query("version") version: String,
        @Query("code") code: Int,
        @Query("wgt") wgt: String,
    ): AppVersionInfo
}
