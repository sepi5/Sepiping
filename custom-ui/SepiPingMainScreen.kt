package com.v2ray.ang.ui.mobile.main.component

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.weight
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.v2ray.ang.handler.MmkvManager
import com.v2ray.ang.ui.mobile.main.MainAction
import com.v2ray.ang.vm.MainViewModel
import kotlin.math.ceil

@Composable
fun MainScreen(
    mainViewModel: MainViewModel,
    onAction: (MainAction) -> Unit,
    onNavigate: (MainDestination) -> Unit,
) {
    val uiState by mainViewModel.uiState.collectAsStateWithLifecycle()
    val serverGroupState by mainViewModel.serverGroupState(uiState.selectedGroupId).collectAsStateWithLifecycle()
    val servers = serverGroupState.servers
    val usage = MmkvManager.decodeSubscription(uiState.selectedGroupId)?.usageInfo
    val remainingTraffic = if (usage != null && usage.total > 0L) {
        formatSepiBytes((usage.total - usage.used).coerceAtLeast(0L)) + " از " + formatSepiBytes(usage.total)
    } else {
        "در اطلاعات اشتراک اعلام نشده"
    }
    val remainingDays = if (usage != null && usage.expire > 0L) {
        val days = ceil(((usage.expire * 1000L - System.currentTimeMillis()).coerceAtLeast(0L)) / 86_400_000.0).toInt()
        if (days == 0) "اشتراک منقضی شده" else "$days روز"
    } else {
        "در اطلاعات اشتراک اعلام نشده"
    }

    LaunchedEffect(uiState.hasSubscription) {
        if (uiState.hasSubscription) {
            mainViewModel.setupGroupTab(forceRefresh = true).join()
        }
    }

    if (!uiState.hasSubscription) {
        SepiPingWelcomeDialog(
            isLoading = uiState.subscriptionSetupLoading,
            errorMessage = uiState.subscriptionSetupError,
            onSubmit = { onAction(MainAction.AddSubscriptionFromLink(it)) }
        )
        return
    }

    Surface(
        modifier = Modifier.fillMaxSize(),
        color = MaterialTheme.colorScheme.background
    ) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .background(MaterialTheme.colorScheme.background)
                .padding(horizontal = 22.dp, vertical = 24.dp)
                .verticalScroll(rememberScrollState()),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(18.dp)
        ) {
            Text(
                "SepiPing",
                style = MaterialTheme.typography.headlineMedium,
                fontWeight = FontWeight.ExtraBold,
                color = MaterialTheme.colorScheme.primary,
                letterSpacing = 1.sp
            )
            Card(
                modifier = Modifier.fillMaxWidth(),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerHigh)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth().padding(16.dp),
                    horizontalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text("حجم باقی‌مانده", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        Text(remainingTraffic, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    }
                    Column(modifier = Modifier.weight(1f)) {
                        Text("زمان باقی‌مانده", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        Text(remainingDays, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    }
                }
            }

            SepiPingConnectPanel(
                isConnected = uiState.isRunning,
                servers = servers,
                selectedGuid = uiState.selectedGuid,
                isSmartConnecting = uiState.isSmartConnecting,
                smartConnectError = uiState.smartConnectError,
                onSelectServer = { onAction(MainAction.SelectServer(it)) },
                onConnect = { onAction(MainAction.ToggleService) },
                onSmartConnect = {
                    mainViewModel.smartConnect { onAction(MainAction.ToggleService) }
                },
                modifier = Modifier.fillMaxWidth()
            )

            if (servers.isEmpty()) {
                Spacer(Modifier.height(10.dp))
                Text(
                    "سرورها هنوز بارگذاری نشده‌اند.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.bodyMedium
                )
                Button(
                    onClick = { onAction(MainAction.RefreshSepiPingSubscription) },
                    modifier = Modifier.padding(top = 8.dp)
                ) {
                    Text("تلاش دوباره برای دریافت سرورها")
                }
            }
        }
    }
}

private fun formatSepiBytes(value: Long): String {
    if (value < 1024L) return "$value B"
    if (value < 1024L * 1024L) return "%.1f KB".format(value / 1024.0)
    if (value < 1024L * 1024L * 1024L) return "%.1f MB".format(value / (1024.0 * 1024.0))
    return "%.2f GB".format(value / (1024.0 * 1024.0 * 1024.0))
}
