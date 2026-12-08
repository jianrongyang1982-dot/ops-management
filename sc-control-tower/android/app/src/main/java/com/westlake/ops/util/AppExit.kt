package com.westlake.ops.util

import android.app.Activity
import android.content.Context
import kotlin.system.exitProcess

object AppExit {
    /** 彻底退出应用：结束任务栈并终止进程，不清除登录态。 */
    fun now(context: Context) {
        (context as? Activity)?.finishAffinity()
        exitProcess(0)
    }
}
