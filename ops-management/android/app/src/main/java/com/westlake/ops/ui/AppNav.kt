package com.westlake.ops.ui

import android.widget.Toast
import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalContext
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.westlake.ops.OpsApp
import com.westlake.ops.ui.login.LoginScreen
import com.westlake.ops.ui.main.MainShell
import com.westlake.ops.ui.message.MessagesScreen
import com.westlake.ops.ui.notice.NoticeDetailScreen
import com.westlake.ops.ui.notice.NoticeListScreen
import com.westlake.ops.ui.profile.ChangePasswordScreen
import com.westlake.ops.ui.profile.ProfileScreen
import com.westlake.ops.ui.report.ReportListScreen
import com.westlake.ops.ui.report.ReportQueryScreen
import com.westlake.ops.ui.settings.ServerConfigScreen
import com.westlake.ops.ui.workorder.WorkorderCreateScreen
import com.westlake.ops.ui.workorder.WorkorderDetailScreen
import com.westlake.ops.ui.workorder.WorkorderListScreen

@Composable
fun OpsNav() {
    val nav = rememberNavController()
    val context = LocalContext.current
    val start = if (OpsApp.prefs.token.isNotBlank()) "main" else "login"

    NavHost(navController = nav, startDestination = start) {
        composable("login") {
            LoginScreen(
                onLoginSuccess = {
                    nav.navigate("main") {
                        popUpTo("login") { inclusive = true }
                        launchSingleTop = true
                    }
                },
                onOpenServerConfig = { nav.navigate("server") },
            )
        }

        composable("main") {
            MainShell(
                onOpenWorkorders = { status ->
                    nav.navigate(if (status == null) "workorders" else "workorders?status=$status")
                },
                onOpenReports = { nav.navigate("reports") },
                onOpenNotices = { nav.navigate("notices") },
                onOpenMessages = { nav.navigate("messages") },
                onOpenCheckin = {
                    Toast.makeText(context, "到场打卡将在下一阶段接入", Toast.LENGTH_SHORT).show()
                },
                onOpenPhoto = {
                    Toast.makeText(context, "成果拍照将在下一阶段接入", Toast.LENGTH_SHORT).show()
                },
                onOpenServerConfig = { nav.navigate("server") },
                onOpenProfile = { nav.navigate("profile") },
                onChangePassword = { nav.navigate("change-password") },
                onLoggedOut = {
                    nav.navigate("login") {
                        popUpTo(nav.graph.id) { inclusive = true }
                        launchSingleTop = true
                    }
                },
            )
        }

        composable("messages") {
            MessagesScreen(
                onBack = { nav.popBackStack() },
                onOpenIssue = { id -> nav.navigate("workorder/$id") },
            )
        }

        composable("profile") {
            ProfileScreen(
                onBack = { nav.popBackStack() },
                onChangePassword = { nav.navigate("change-password") },
            )
        }

        composable("change-password") {
            ChangePasswordScreen(
                onBack = { nav.popBackStack() },
                onSuccess = {
                    nav.navigate("login") {
                        popUpTo(nav.graph.id) { inclusive = true }
                        launchSingleTop = true
                    }
                },
            )
        }

        composable(
            route = "workorders?status={status}",
            arguments = listOf(
                navArgument("status") {
                    type = NavType.IntType
                    defaultValue = -1
                },
            ),
        ) { entry ->
            val status = entry.arguments?.getInt("status")?.takeIf { it > 0 }
            WorkorderListScreen(
                onBack = { nav.popBackStack() },
                initialStatus = status,
                onOpenCreate = { nav.navigate("workorder-create") },
                onOpenDetail = { id -> nav.navigate("workorder/$id") },
            )
        }

        composable("workorder-create") {
            WorkorderCreateScreen(
                onBack = { nav.popBackStack() },
                onCreated = {
                    nav.popBackStack()
                },
            )
        }

        composable(
            route = "workorder/{issueId}",
            arguments = listOf(navArgument("issueId") { type = NavType.LongType }),
        ) { entry ->
            val id = entry.arguments?.getLong("issueId") ?: return@composable
            WorkorderDetailScreen(
                issueId = id,
                onBack = { nav.popBackStack() },
            )
        }

        composable("notices") {
            NoticeListScreen(
                onBack = { nav.popBackStack() },
                onOpenDetail = { id -> nav.navigate("notice/$id") },
            )
        }

        composable(
            route = "notice/{noticeId}",
            arguments = listOf(navArgument("noticeId") { type = NavType.LongType }),
        ) { entry ->
            val id = entry.arguments?.getLong("noticeId") ?: return@composable
            NoticeDetailScreen(
                noticeId = id,
                onBack = { nav.popBackStack() },
            )
        }

        composable("reports") {
            ReportListScreen(
                onBack = { nav.popBackStack() },
                onOpenQuery = { code -> nav.navigate("report/$code") },
            )
        }

        composable(
            route = "report/{code}",
            arguments = listOf(navArgument("code") { type = NavType.StringType }),
        ) { entry ->
            val code = entry.arguments?.getString("code").orEmpty()
            ReportQueryScreen(
                code = code,
                onBack = { nav.popBackStack() },
            )
        }

        composable("server") {
            ServerConfigScreen(
                onBack = { nav.popBackStack() },
                onSaved = { requiresLogin ->
                    if (requiresLogin) {
                        nav.navigate("login") {
                            popUpTo(nav.graph.id) { inclusive = true }
                            launchSingleTop = true
                        }
                    } else {
                        nav.popBackStack()
                    }
                },
            )
        }
    }
}
