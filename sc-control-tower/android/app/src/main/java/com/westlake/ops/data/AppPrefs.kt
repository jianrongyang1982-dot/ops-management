package com.westlake.ops.data

import android.content.Context
import com.westlake.ops.data.model.ServerConfig

class AppPrefs(context: Context) {

    private val sp = context.getSharedPreferences("ops_mobile", Context.MODE_PRIVATE)

    var token: String
        get() = sp.getString(KEY_TOKEN, "").orEmpty()
        set(value) = sp.edit().putString(KEY_TOKEN, value).apply()

    var usercode: String
        get() = sp.getString(KEY_USERCODE, "").orEmpty()
        set(value) = sp.edit().putString(KEY_USERCODE, value).apply()

    var accountName: String
        get() = sp.getString(KEY_ACCOUNT_NAME, "").orEmpty()
        set(value) = sp.edit().putString(KEY_ACCOUNT_NAME, value).apply()

    var displayName: String
        get() = sp.getString(KEY_DISPLAY_NAME, "").orEmpty()
        set(value) = sp.edit().putString(KEY_DISPLAY_NAME, value).apply()

    var savedUsercode: String
        get() = sp.getString(KEY_SAVED_USERCODE, "").orEmpty()
        set(value) = sp.edit().putString(KEY_SAVED_USERCODE, value).apply()

    fun serverConfig(): ServerConfig {
        val host = sp.getString(KEY_SERVER_HOST, DEFAULT_HOST).orEmpty().trim()
        val port = sp.getString(KEY_SERVER_PORT, DEFAULT_PORT).orEmpty().trim()
        val protocol = sp.getString(KEY_SERVER_PROTOCOL, "http").orEmpty()
        val prefix = normalizePrefix(sp.getString(KEY_SERVER_PREFIX, DEFAULT_PREFIX).orEmpty())
        return ServerConfig(
            protocol = if (protocol == "https") "https" else "http",
            host = host,
            port = port,
            prefix = prefix,
        )
    }

    fun saveServerConfig(config: ServerConfig): ServerConfig {
        val normalized = normalize(config)
        sp.edit()
            .putString(KEY_SERVER_PROTOCOL, normalized.protocol)
            .putString(KEY_SERVER_HOST, normalized.host)
            .putString(KEY_SERVER_PORT, normalized.port)
            .putString(KEY_SERVER_PREFIX, normalized.prefix)
            .apply()
        return normalized
    }

    fun resetServerConfig(): ServerConfig {
        sp.edit()
            .remove(KEY_SERVER_PROTOCOL)
            .remove(KEY_SERVER_HOST)
            .remove(KEY_SERVER_PORT)
            .remove(KEY_SERVER_PREFIX)
            .apply()
        return serverConfig()
    }

    fun apiBase(): String = baseOf(serverConfig())

    fun apiOrigin(): String = originOf(serverConfig())

    fun clearSession() {
        sp.edit()
            .remove(KEY_TOKEN)
            .remove(KEY_USERCODE)
            .remove(KEY_ACCOUNT_NAME)
            .remove(KEY_DISPLAY_NAME)
            .apply()
    }

    companion object {
        const val DEFAULT_HOST = "192.168.3.59"
        const val DEFAULT_PORT = "8001"
        const val DEFAULT_PREFIX = "/api"

        private const val KEY_TOKEN = "token"
        private const val KEY_USERCODE = "usercode"
        private const val KEY_ACCOUNT_NAME = "account_name"
        private const val KEY_DISPLAY_NAME = "display_name"
        private const val KEY_SAVED_USERCODE = "saved_usercode"
        private const val KEY_SERVER_HOST = "server_host"
        private const val KEY_SERVER_PORT = "server_port"
        private const val KEY_SERVER_PROTOCOL = "server_protocol"
        private const val KEY_SERVER_PREFIX = "server_prefix"

        fun baseOf(config: ServerConfig): String {
            val c = normalize(config)
            if (c.host.isBlank()) return c.prefix
            val portPart = if (c.port.isBlank()) "" else ":${c.port}"
            return "${c.protocol}://${c.host}${portPart}${c.prefix}"
        }

        fun originOf(config: ServerConfig): String {
            val c = normalize(config)
            if (c.host.isBlank()) return ""
            val portPart = if (c.port.isBlank()) "" else ":${c.port}"
            return "${c.protocol}://${c.host}${portPart}"
        }

        fun normalize(input: ServerConfig): ServerConfig {
            var protocol = if (input.protocol == "https") "https" else "http"
            var host = input.host.trim()
            var port = input.port.trim()
            var prefix = normalizePrefix(input.prefix)

            val pasted = Regex("^(https?)://([^/:]+)(?::(\\d+))?(/.*)?$", RegexOption.IGNORE_CASE)
                .find(host)
            if (pasted != null) {
                protocol = if (pasted.groupValues[1].equals("https", true)) "https" else "http"
                host = pasted.groupValues[2]
                if (pasted.groupValues[3].isNotBlank() && port.isBlank()) {
                    port = pasted.groupValues[3]
                }
                if (pasted.groupValues[4].isNotBlank()) {
                    prefix = normalizePrefix(pasted.groupValues[4])
                }
            } else {
                host = host.substringBefore("/")
                val hostPort = Regex("^([^:]+):(\\d+)$").find(host)
                if (hostPort != null) {
                    host = hostPort.groupValues[1]
                    if (port.isBlank()) port = hostPort.groupValues[2]
                }
            }
            return ServerConfig(protocol, host, port, prefix)
        }

        private fun normalizePrefix(value: String): String {
            var prefix = value.trim()
            if (prefix.isBlank()) return DEFAULT_PREFIX
            if (!prefix.startsWith("/")) prefix = "/$prefix"
            prefix = prefix.trimEnd('/')
            return prefix.ifBlank { DEFAULT_PREFIX }
        }
    }
}
