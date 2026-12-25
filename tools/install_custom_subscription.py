#!/usr/bin/env python3
"""Install SepiPing-owned subscription fetching and account quota on the home screen."""
from pathlib import Path
import re
import shutil
import sys

root = Path(sys.argv[1])
project = Path(__file__).resolve().parent.parent
base = "V2rayNG/app/src/main/java/com/v2ray/ang"

def copy(source, target):
    src = project / source
    dst = root / target
    if not src.is_file():
        raise SystemExit(f"Missing SepiPing source: {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)

copy("custom-ui/SepiPingSubscriptionLoader.kt", base + "/handler/SepiPingSubscriptionLoader.kt")

# Add a dedicated retry action; the old RefreshGroups action only rebuilt the UI cache.
contract = root / base / "ui/mobile/main/MainContract.kt"
s = contract.read_text(encoding="utf-8")
if "RefreshSepiPingSubscription" not in s:
    anchor = "    data class AddSubscriptionFromLink(val url: String) : MainAction\n"
    if anchor not in s:
        raise SystemExit("Cannot find SepiPing subscription action anchor.")
    s = s.replace(anchor, anchor + "    data object RefreshSepiPingSubscription : MainAction\n", 1)
contract.write_text(s, encoding="utf-8")

# Replace v2rayNG's subscription service pipeline with a direct SepiPing HTTP fetch.
vm = root / base / "vm/MainViewModel.kt"
s = vm.read_text(encoding="utf-8")
if "import com.v2ray.ang.handler.SepiPingSubscriptionLoader" not in s:
    anchor = "import com.v2ray.ang.handler.SubscriptionUpdater"
    if anchor not in s:
        raise SystemExit("Cannot find MainViewModel subscription imports.")
    s = s.replace(anchor, anchor + "\nimport com.v2ray.ang.handler.SepiPingSubscriptionLoader", 1)

start = s.find("    suspend fun addSubscriptionFromUrl(rawUrl: String): Boolean {")
end = s.find("    fun smartConnect(onConnected: () -> Unit) {", start)
if start < 0 or end < 0:
    raise SystemExit("Cannot locate SepiPing subscription method boundaries.")
method = """    suspend fun addSubscriptionFromUrl(rawUrl: String): Boolean {
        val url = rawUrl.trim()
        _uiState.update { it.copy(subscriptionSetupLoading = true, subscriptionSetupError = null) }
        var subscriptionId: String? = null
        var createdSubscription = false
        try {
            if (!Utils.isValidUrl(url) ||
                (!url.startsWith("https://", true) && !url.startsWith("http://", true))) {
                throw IllegalArgumentException("لینک اشتراک معتبر نیست.")
            }

            val existing = MmkvManager.decodeSubscriptions()
                .firstOrNull { it.subscription.remarks == "SepiPing" }
            subscriptionId = existing?.guid ?: Utils.getUuid()
            createdSubscription = existing == null

            val item = existing?.subscription ?: SubscriptionItem()
            item.remarks = "SepiPing"
            item.url = url
            item.enabled = true
            item.autoUpdate = false
            item.allowInsecureUrl = url.startsWith("http://", true)
            MmkvManager.encodeSubscription(subscriptionId, item)

            // This is SepiPing's own HTTP fetch + import path. No SubscriptionUpdater/service call.
            SepiPingSubscriptionLoader.fetchAndImport(url, subscriptionId, item)

            val validGuids = MmkvManager.decodeServerList(subscriptionId).filter { guid ->
                MmkvManager.decodeServerConfig(guid) != null
            }
            if (validGuids.isEmpty()) {
                throw IllegalStateException("اشتراک دریافت شد، اما سرور معتبری پیدا نشد.")
            }

            setSelectedSubscriptionId(subscriptionId)
            setSelectServer(validGuids.first())
            SepiPingSecureStore.saveLink(app, url)
            setupGroupTab(forceRefresh = true).join()
            _uiState.update {
                it.copy(
                    hasSubscription = true,
                    subscriptionSetupLoading = false,
                    subscriptionSetupError = null
                )
            }
            return true
        } catch (error: Exception) {
            if (createdSubscription) subscriptionId?.let { MmkvManager.removeSubscription(it) }
            val message = error.message?.takeIf { it.isNotBlank() }
                ?: "دریافت سرورها ناموفق بود. لینک و دسترسی اینترنت را بررسی کنید."
            _uiState.update {
                it.copy(
                    hasSubscription = SepiPingSecureStore.hasLink(app) && getSepiPingSubscriptionId() != null,
                    subscriptionSetupLoading = false,
                    subscriptionSetupError = message
                )
            }
            return false
        }
    }

    suspend fun refreshSepiPingSubscription(): Boolean {
        val savedUrl = SepiPingSecureStore.readLink(app)
            ?: run {
                _uiState.update { it.copy(subscriptionSetupError = "لینک اشتراک ذخیره نشده است.") }
                return false
            }
        return addSubscriptionFromUrl(savedUrl)
    }

"""
s = s[:start] + method + s[end:]
vm.write_text(s, encoding="utf-8")

# Mark the action as Activity-owned in the ViewModel's exhaustive action switch.
if "MainAction.RefreshSepiPingSubscription," not in s:
    anchor = """            is MainAction.AddSubscriptionFromLink,
            is MainAction.EditServer -> {"""
    if anchor not in s:
        raise SystemExit("Cannot find ViewModel action switch anchor.")
    s = s.replace(
        anchor,
        """            is MainAction.AddSubscriptionFromLink,
            MainAction.RefreshSepiPingSubscription,
            is MainAction.EditServer -> {""",
        1,
    )
# Restore cached profiles and refresh stale/empty subscription data after process restart.
restore_anchor = """                syncSubscriptions()
            } catch (cancelled: CancellationException)"""
restore_replacement = """                MmkvManager.decodeSubscriptions()
                    .firstOrNull { it.subscription.remarks == "SepiPing" }
                    ?.let { sub ->
                        sub.subscription.autoUpdate = false
                        MmkvManager.encodeSubscription(sub.guid, sub.subscription)
                    }
                syncSubscriptions()
                val savedSubscription = MmkvManager.decodeSubscriptions()
                    .firstOrNull { it.subscription.remarks == "SepiPing" }
                if (SepiPingSecureStore.hasLink(app)) {
                    val hasProfiles = savedSubscription?.let { sub ->
                        MmkvManager.decodeServerList(sub.guid).any { guid ->
                            MmkvManager.decodeServerConfig(guid) != null
                        }
                    } == true
                    val lastUpdated = savedSubscription?.subscription?.lastUpdated ?: -1L
                    if (!hasProfiles || lastUpdated <= 0L ||
                        System.currentTimeMillis() - lastUpdated > 15L * 60L * 1000L) {
                        refreshSepiPingSubscription()
                    } else {
                        setSelectedSubscriptionId(savedSubscription!!.guid)
                        setupGroupTab(forceRefresh = true).join()
                        _uiState.update {
                            it.copy(hasSubscription = true, subscriptionSetupLoading = false)
                        }
                    }
                }
            } catch (cancelled: CancellationException)"""
if "val savedSubscription = MmkvManager.decodeSubscriptions()" not in s:
    if restore_anchor not in s:
        raise SystemExit("Cannot find MainViewModel.initialize syncSubscriptions anchor.")
    s = s.replace(restore_anchor, restore_replacement, 1)
vm.write_text(s, encoding="utf-8")

# Route the home-screen retry button to the dedicated downloader.
activity = root / base / "ui/mobile/main/MainActivity.kt"
a = activity.read_text(encoding="utf-8")
if "MainAction.RefreshSepiPingSubscription ->" not in a:
    anchor = """            is MainAction.AddSubscriptionFromLink -> lifecycleScope.launch {
                mainViewModel.addSubscriptionFromUrl(action.url)
            }"""
    if anchor not in a:
        raise SystemExit("Cannot find MainActivity subscription action anchor.")
    a = a.replace(
        anchor,
        anchor + """
            MainAction.RefreshSepiPingSubscription -> lifecycleScope.launch {
                mainViewModel.refreshSepiPingSubscription()
            }""",
        1,
    )
activity.write_text(a, encoding="utf-8")

# Do not send a restart command when the user selects a server while disconnected.
old_select = """    private fun setSelectServer(guid: String) {
        val selected = mainViewModel.uiState.value.selectedGuid
        if (guid != selected) {
            mainViewModel.updateSelectedGuid(guid)
            LauncherManager.restartService(this)
        }
    }"""
new_select = """    private fun setSelectServer(guid: String) {
        val selected = mainViewModel.uiState.value.selectedGuid
        if (guid != selected) {
            mainViewModel.updateSelectedGuid(guid)
            if (mainViewModel.uiState.value.isRunning) {
                LauncherManager.restartService(this)
            }
        }
    }"""
if old_select in a:
    a = a.replace(old_select, new_select, 1)
elif new_select not in a:
    raise SystemExit("Cannot find MainActivity.setSelectServer anchor.")
activity.write_text(a, encoding="utf-8")

print("Installed SepiPing direct subscription fetcher.")
