package com.v2ray.ang.ui.mobile.main.component

import android.net.TrafficStats
import android.os.Process
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.v2ray.ang.R
import com.v2ray.ang.dto.entities.ServersCache
import kotlinx.coroutines.delay
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.net.URL
import kotlin.math.max

@Composable
fun SepiPingConnectPanel(
    isConnected: Boolean,
    servers: List<ServersCache>,
    selectedGuid: String?,
    isSmartConnecting: Boolean,
    smartConnectError: String?,
    onSelectServer: (String) -> Unit,
    onConnect: () -> Unit,
    onSmartConnect: () -> Unit,
    modifier: Modifier = Modifier
) {
    val selected = servers.firstOrNull { it.guid == selectedGuid }
    val selectedName = selected?.profile?.remarks?.takeIf { it.isNotBlank() }
        ?: selected?.profile?.server?.takeIf { it.isNotBlank() }
        ?: "سروری انتخاب نشده"
    var menuExpanded by remember { mutableStateOf(false) }
    var smartModeSelected by remember { mutableStateOf(false) }
    var uploadRate by remember { mutableLongStateOf(0L) }
    var downloadRate by remember { mutableLongStateOf(0L) }
    var exitLocation by remember { mutableStateOf("موقعیت پس از اتصال نمایش داده می‌شود") }

    LaunchedEffect(isConnected) {
        var previousTx = TrafficStats.getUidTxBytes(Process.myUid())
        var previousRx = TrafficStats.getUidRxBytes(Process.myUid())
        while (true) {
            delay(1000)
            val tx = TrafficStats.getUidTxBytes(Process.myUid())
            val rx = TrafficStats.getUidRxBytes(Process.myUid())
            uploadRate = if (isConnected && tx >= 0L && previousTx >= 0L) max(0L, tx - previousTx) else 0L
            downloadRate = if (isConnected && rx >= 0L && previousRx >= 0L) max(0L, rx - previousRx) else 0L
            previousTx = tx
            previousRx = rx
        }
    }

    LaunchedEffect(isConnected) {
        if (!isConnected) {
            exitLocation = "موقعیت پس از اتصال نمایش داده می‌شود"
        } else {
            exitLocation = "در حال شناسایی موقعیت سرور..."
            exitLocation = withContext(Dispatchers.IO) {
                runCatching {
                    val connection = URL("https://api.ip.sb/geoip").openConnection().apply {
                        connectTimeout = 5000
                        readTimeout = 5000
                    }
                    val body = connection.getInputStream().bufferedReader().use { it.readText() }
                    val json = JSONObject(body)
                    val city = json.optString("city").takeIf { it.isNotBlank() }
                    val country = json.optString("country").takeIf { it.isNotBlank() }
                    listOfNotNull(city, country).joinToString("، ").ifBlank { "موقعیت نامشخص" }
                }.getOrElse { "موقعیت سرور قابل دریافت نیست" }
            }
        }
    }

    Column(
        modifier = modifier
            .fillMaxWidth()
            .background(MaterialTheme.colorScheme.surface)
            .padding(horizontal = 18.dp, vertical = 10.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Card(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(18.dp),
            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerHigh)
        ) {
            Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp)) {
                Text(
                    if (isConnected) "سرور متصل" else "سرور انتخابی",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.labelMedium
                )
                Text(
                    if (isConnected) exitLocation else if (smartModeSelected) "اتصال هوشمند" else selectedName,
                    color = MaterialTheme.colorScheme.onSurface,
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                    maxLines = 1
                )
            }
        }

        Box {
            Surface(
                modifier = Modifier.widthIn(min = 140.dp).height(46.dp).clickable(enabled = !isConnected) { menuExpanded = true },
                shape = RoundedCornerShape(18.dp),
                color = MaterialTheme.colorScheme.secondaryContainer
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.Center
                ) {
                    Text(if (smartModeSelected) "اتصال هوشمند" else "انتخاب سرور", style = MaterialTheme.typography.labelLarge)
                }
            }
            DropdownMenu(expanded = menuExpanded, onDismissRequest = { menuExpanded = false }) {
                DropdownMenuItem(
                    text = { Text("اتصال هوشمند") },
                    onClick = {
                        smartModeSelected = true
                        menuExpanded = false
                    }
                )
                servers.forEach { server ->
                    DropdownMenuItem(
                        text = {
                            Text(
                                server.profile.remarks.takeIf { it.isNotBlank() }
                                    ?: server.profile.server.orEmpty().ifBlank { server.guid }
                            )
                        },
                        onClick = {
                            smartModeSelected = false
                            onSelectServer(server.guid)
                            menuExpanded = false
                        }
                    )
                }
            }
        }

        Box(contentAlignment = Alignment.Center) {
            Surface(
                modifier = Modifier.size(116.dp).clickable(enabled = !isSmartConnecting) {
                    if (isConnected) onConnect() else if (smartModeSelected) onSmartConnect() else onConnect()
                },
                shape = CircleShape,
                color = if (isConnected) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.primary,
                shadowElevation = 10.dp
            ) {
                Box(contentAlignment = Alignment.Center) {
                    Icon(
                        painter = painterResource(if (isConnected) R.drawable.ic_stop_24dp else R.drawable.ic_play_24dp),
                        contentDescription = if (isConnected) "قطع اتصال" else "اتصال",
                        tint = if (isConnected) MaterialTheme.colorScheme.onError else MaterialTheme.colorScheme.onPrimary,
                        modifier = Modifier.size(46.dp)
                    )
                }
            }
        }

        Text(
            when {
                isSmartConnecting -> "در حال بررسی پینگ سرورها..."
                isConnected -> "اتصال برقرار است"
                else -> "برای اتصال ضربه بزنید"
            },
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            TrafficCard("آپلود", uploadRate, Modifier.weight(1f))
            TrafficCard("دانلود", downloadRate, Modifier.weight(1f))
        }

        if (!smartConnectError.isNullOrBlank()) {
            Text(
                smartConnectError,
                color = MaterialTheme.colorScheme.error,
                style = MaterialTheme.typography.bodySmall
            )
        }

    }
}

@Composable
private fun TrafficCard(title: String, bytesPerSecond: Long, modifier: Modifier = Modifier) {
    Card(
        modifier = modifier,
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerLow)
    ) {
        Column(
            modifier = Modifier.padding(vertical = 10.dp, horizontal = 14.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Text(title, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Spacer(Modifier.size(3.dp))
            Text(formatRate(bytesPerSecond), fontSize = 17.sp, fontWeight = FontWeight.Bold)
        }
    }
}

private fun formatRate(value: Long): String {
    if (value < 1024L) return "$value B/s"
    if (value < 1024L * 1024L) return "%.1f KB/s".format(value / 1024.0)
    return "%.2f MB/s".format(value / (1024.0 * 1024.0))
}
