package com.westlake.ops

import android.app.Application
import com.westlake.ops.data.AppPrefs

class OpsApp : Application() {
    override fun onCreate() {
        super.onCreate()
        prefs = AppPrefs(this)
    }

    companion object {
        lateinit var prefs: AppPrefs
            private set
    }
}
