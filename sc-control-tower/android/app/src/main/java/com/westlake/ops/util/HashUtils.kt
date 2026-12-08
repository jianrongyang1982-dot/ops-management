package com.westlake.ops.util

import java.security.MessageDigest

object HashUtils {

    /** 与后端 stage1_hash 一致：sha256(usercode_明文密码) */
    fun stage1(usercode: String, password: String): String {
        val text = "${usercode.trim()}_$password"
        val digest = MessageDigest.getInstance("SHA-256")
        val bytes = digest.digest(text.toByteArray(Charsets.UTF_8))
        return bytes.joinToString("") { "%02x".format(it) }
    }
}
