package com.westlake.ops

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import com.westlake.ops.ui.OpsNav
import com.westlake.ops.ui.theme.OpsTheme
import com.westlake.ops.ui.update.UpdateHost

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            OpsTheme {
                OpsNav()
                UpdateHost()
            }
        }
    }
}
