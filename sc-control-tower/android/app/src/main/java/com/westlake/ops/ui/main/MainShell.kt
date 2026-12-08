package com.westlake.ops.ui.main

import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Dashboard
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.sp
import com.westlake.ops.ui.mine.MineScreen
import com.westlake.ops.ui.theme.OpsPurple
import com.westlake.ops.ui.theme.OpsPurpleLight
import com.westlake.ops.ui.workbench.WorkbenchScreen

@Composable
fun MainShell(
    onOpenWorkorders: (Int?) -> Unit,
    onOpenReports: () -> Unit,
    onOpenNotices: () -> Unit,
    onOpenMessages: () -> Unit,
    onOpenCheckin: () -> Unit,
    onOpenPhoto: () -> Unit,
    onOpenServerConfig: () -> Unit,
    onOpenProfile: () -> Unit,
    onChangePassword: () -> Unit,
    onLoggedOut: () -> Unit,
) {
    var tab by rememberSaveable { mutableIntStateOf(0) }

    Scaffold(
        bottomBar = {
            NavigationBar(containerColor = Color.White) {
                NavigationBarItem(
                    selected = tab == 0,
                    onClick = { tab = 0 },
                    icon = { Icon(Icons.Outlined.Dashboard, contentDescription = "工作台") },
                    label = { Text("工作台", fontSize = 11.sp) },
                    colors = itemColors(),
                )
                NavigationBarItem(
                    selected = tab == 1,
                    onClick = { tab = 1 },
                    icon = { Icon(Icons.Outlined.Person, contentDescription = "我的") },
                    label = { Text("我的", fontSize = 11.sp) },
                    colors = itemColors(),
                )
            }
        },
    ) { padding ->
        if (tab == 0) {
            WorkbenchScreen(
                onOpenWorkorders = { onOpenWorkorders(null) },
                onOpenReports = onOpenReports,
                onOpenNotices = onOpenNotices,
                onOpenMessages = onOpenMessages,
                onOpenCheckin = onOpenCheckin,
                onOpenPhoto = onOpenPhoto,
                modifier = Modifier.padding(padding),
            )
        } else {
            MineScreen(
                onOpenServerConfig = onOpenServerConfig,
                onOpenProfile = onOpenProfile,
                onChangePassword = onChangePassword,
                onLoggedOut = onLoggedOut,
                onOpenWorkorders = onOpenWorkorders,
                modifier = Modifier.padding(padding),
            )
        }
    }
}

@Composable
private fun itemColors() = NavigationBarItemDefaults.colors(
    selectedIconColor = OpsPurple,
    selectedTextColor = OpsPurple,
    indicatorColor = OpsPurpleLight,
    unselectedIconColor = Color(0xFF9AA0B0),
    unselectedTextColor = Color(0xFF9AA0B0),
)
