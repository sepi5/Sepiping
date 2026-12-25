package com.v2ray.ang.ui.mobile.main.component

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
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
import com.v2ray.ang.ui.mobile.main.MainAction
import com.v2ray.ang.vm.MainViewModel

@Composable
fun MainScreen(
    mainViewModel: MainViewModel,
    onAction: (MainAction) -> Unit,
    onNavigate: (MainDestination) -> Unit,
) {
    val uiState by mainViewModel.uiState.collectAsStateWithLifecycle()
    val serverGroupState by mainViewModel.serverGroupState(uiState.selectedGroupId).collectAsStateWithLifecycle()
    val servers = serverGroupState.servers

    LaunchedEffect(uiState.hasSubscription, uiState.selectedGroupId) {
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
                .padding(horizontal = 22.dp, vertical = 24.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center
        ) {
            Text(
                "SepiPing",
                style = MaterialTheme.typography.headlineMedium,
                fontWeight = FontWeight.ExtraBold,
                color = MaterialTheme.colorScheme.primary,
                letterSpacing = 1.sp
            )
            Spacer(Modifier.height(30.dp))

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
                    onClick = { onAction(MainAction.RefreshGroups) },
                    modifier = Modifier.padding(top = 8.dp)
                ) {
                    Text("بارگذاری دوباره سرورها")
                }
            }
        }
    }
}
