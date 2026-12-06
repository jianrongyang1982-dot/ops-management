package com.westlake.ops.data.api

import com.google.gson.Gson
import com.google.gson.GsonBuilder
import com.westlake.ops.BuildConfig
import com.westlake.ops.OpsApp
import com.westlake.ops.data.AppPrefs
import com.westlake.ops.data.model.LoginResponse
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull
import okhttp3.Interceptor
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import okhttp3.logging.HttpLoggingInterceptor
import org.json.JSONObject
import retrofit2.HttpException
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import java.util.concurrent.TimeUnit

object ApiClient {

    private val gson: Gson = GsonBuilder().setLenient().create()

    val service: ApiService by lazy {
        val logging = HttpLoggingInterceptor().apply {
            level = if (BuildConfig.DEBUG) {
                HttpLoggingInterceptor.Level.BODY
            } else {
                HttpLoggingInterceptor.Level.NONE
            }
        }
        val client = OkHttpClient.Builder()
            .addInterceptor(BaseUrlInterceptor(OpsApp.prefs))
            .addInterceptor(AuthInterceptor(OpsApp.prefs, gson))
            .addInterceptor(logging)
            .connectTimeout(15, TimeUnit.SECONDS)
            .readTimeout(30, TimeUnit.SECONDS)
            .writeTimeout(30, TimeUnit.SECONDS)
            .build()

        Retrofit.Builder()
            .baseUrl("http://localhost/")
            .client(client)
            .addConverterFactory(GsonConverterFactory.create(gson))
            .build()
            .create(ApiService::class.java)
    }
}

private class BaseUrlInterceptor(private val prefs: AppPrefs) : Interceptor {
    override fun intercept(chain: Interceptor.Chain): Response {
        val request = chain.request()
        val base = prefs.apiBase().toHttpUrlOrNull() ?: return chain.proceed(request)
        val prefix = base.encodedPath.trimEnd('/')
        val path = prefix + request.url.encodedPath
        val url = request.url.newBuilder()
            .scheme(base.scheme)
            .host(base.host)
            .port(base.port)
            .encodedPath(path)
            .build()
        return chain.proceed(request.newBuilder().url(url).build())
    }
}

private class AuthInterceptor(
    private val prefs: AppPrefs,
    private val gson: Gson,
) : Interceptor {

    override fun intercept(chain: Interceptor.Chain): Response {
        val original = chain.request()
        val path = original.url.encodedPath
        val token = prefs.token
        val request = if (token.isNotBlank() && !path.endsWith("/auth/login")) {
            original.newBuilder().header("Authorization", "Bearer $token").build()
        } else {
            original
        }
        val response = chain.proceed(request)
        if (response.code != 401 || path.endsWith("/auth/refresh")) return response

        synchronized(this) {
            val next = refreshToken()
            if (next.isNullOrBlank()) return response
            response.close()
            val retry = request.newBuilder()
                .header("Authorization", "Bearer $next")
                .build()
            return chain.proceed(retry)
        }
    }

    private fun refreshToken(): String? {
        val token = prefs.token
        if (token.isBlank()) return null
        val base = prefs.apiBase().toHttpUrlOrNull() ?: return null
        val url = base.newBuilder().addPathSegments("auth/refresh").build()
        val request = Request.Builder()
            .url(url)
            .post(ByteArray(0).toRequestBody(null))
            .header("Authorization", "Bearer $token")
            .build()
        return try {
            val client = OkHttpClient.Builder()
                .connectTimeout(10, TimeUnit.SECONDS)
                .readTimeout(10, TimeUnit.SECONDS)
                .build()
            client.newCall(request).execute().use { response ->
                if (!response.isSuccessful) return null
                val body = response.body?.string().orEmpty()
                gson.fromJson(body, LoginResponse::class.java)?.accessToken?.also {
                    prefs.token = it
                }
            }
        } catch (_: Exception) {
            null
        }
    }
}

object ApiErrors {
    fun message(error: Throwable): String {
        if (error is HttpException) {
            val body = error.response()?.errorBody()?.string().orEmpty()
            if (body.isNotBlank()) {
                runCatching {
                    val json = JSONObject(body)
                    val detail = json.optString("detail")
                    if (detail.isNotBlank()) return detail
                }
            }
            return "请求失败（HTTP ${error.code()}）"
        }
        return error.message ?: "网络异常，请检查服务地址"
    }
}
