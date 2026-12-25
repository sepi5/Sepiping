#!/usr/bin/env python3
"""Install SepiPing subscription gating, live connection dashboard and smart connect."""
from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1])
project = Path(__file__).resolve().parent.parent

def copy(source, target):
    src = project / source
    dst = root / target
    if not src.is_file():
        raise SystemExit(f"Missing SepiPing source: {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)

base = "V2rayNG/app/src/main/java/com/v2ray/ang"
copy("custom-ui/SepiPingSecureStore.kt", base + "/util/SepiPingSecureStore.kt")
copy("custom-ui/SepiPingWelcome.kt", base + "/ui/mobile/main/component/SepiPingWelcome.kt")
copy("custom-ui/SepiPingConnectPanel.kt", base + "/ui/mobile/main/component/SepiPingConnectPanel.kt")
copy("custom-ui/SepiPingMainScreen.kt", base + "/ui/mobile/main/component/MainScreen.kt")

# Main action/state contract.
contract = root / base / "ui/mobile/main/MainContract.kt"
s = contract.read_text(encoding="utf-8")
if "val hasSubscription: Boolean" not in s:
    s = s.replace(
        "    val shareQRCodeBitmap: Bitmap? = null\n",
        "    val shareQRCodeBitmap: Bitmap? = null,\n"
        "    val hasSubscription: Boolean = false,\n"
        "    val subscriptionSetupLoading: Boolean = false,\n"
        "    val subscriptionSetupError: String? = null,\n"
        "    val isSmartConnecting: Boolean = false,\n"
        "    val smartConnectError: String? = null\n",
        1,
    )
if "data class AddSubscriptionFromLink" not in s:
    s = s.replace(
        "    data class ImportBatchConfig(val configText: String) : MainAction\n",
        "    data class ImportBatchConfig(val configText: String) : MainAction\n"
        "    data class AddSubscriptionFromLink(val url: String) : MainAction\n",
        1,
    )
contract.write_text(s, encoding="utf-8")

# ViewModel: fetch subscription now, await service completion, verify parsed profiles, only then unlock UI.
vm = root / base / "vm/MainViewModel.kt"
s = vm.read_text(encoding="utf-8")
for imp in [
    "import com.v2ray.ang.dto.SubscriptionUpdateMessage",
    "import com.v2ray.ang.dto.entities.SubscriptionItem",
    "import com.v2ray.ang.handler.SubscriptionUpdater",
    "import com.v2ray.ang.util.SepiPingSecureStore",
    "import kotlinx.coroutines.CompletableDeferred",
    "import kotlinx.coroutines.withTimeout",
]:
    if imp not in s:
        anchor = "import com.v2ray.ang.dto.ConnectionTestResult"
        s = s.replace(anchor, anchor + "\n" + imp, 1)
if "private var pendingSepiPingSubscriptionUpdate" not in s:
    anchor = "    private val mainServiceEventChannel = Channel<MainServiceEvent>(Channel.UNLIMITED)"
    s = s.replace(anchor, anchor + "\n    private var pendingSepiPingSubscriptionUpdate: CompletableDeferred<Unit>? = null\n    private var smartConnectCallback: (() -> Unit)? = null", 1)

# Existing subscription state is accepted only when the encrypted URL and at least one valid profile exist.
if "hasSubscription = SepiPingSecureStore.hasLink(app)" not in s:
    anchor = "            selectedGroupId = getSelectedSubscriptionId(),"
    init_expr = """            selectedGroupId = getSepiPingSubscriptionId() ?: getSelectedSubscriptionId(),
            hasSubscription = SepiPingSecureStore.hasLink(app) && getSepiPingSubscriptionId() != null,"""
    if anchor not in s:
        raise SystemExit("MainViewModel initial state anchor changed.")
    s = s.replace(anchor, init_expr, 1)

# Pin the app to its own single subscription, never a leftover v2rayNG/default group.
if "private fun getSepiPingSubscriptionId()" not in s:
    helper = """    private fun getSepiPingSubscriptionId(): String? =
        MmkvManager.decodeSubscriptions().firstOrNull { sub ->
            sub.subscription.remarks == "SepiPing" &&
                MmkvManager.decodeServerList(sub.guid).any { guid ->
                    MmkvManager.decodeServerConfig(guid) != null
                }
        }?.guid

"""
    s = s.replace("    // ---------- Initialization ----------", helper + "    // ---------- Initialization ----------", 1)

# Add a suspend setup routine before initialize().
if "suspend fun addSubscriptionFromUrl" not in s:
    anchor = "    // ---------- Initialization ----------\n    fun initialize() {"
    method = """    // ---------- SepiPing subscription onboarding ----------
    suspend fun addSubscriptionFromUrl(rawUrl: String): Boolean {
        val url = rawUrl.trim()
        _uiState.update { it.copy(subscriptionSetupLoading = true, subscriptionSetupError = null) }
        var subscriptionId: String? = null
        var createdSepiPingSubscription = false
        try {
            if (!Utils.isValidUrl(url) ||
                (!url.startsWith("https://", true) && !url.startsWith("http://", true))) {
                throw IllegalArgumentException("لینک اشتراک معتبر نیست.")
            }

            val existingSepiPingSubscription = MmkvManager.decodeSubscriptions()
                .firstOrNull { it.subscription.remarks == "SepiPing" }
            subscriptionId = existingSepiPingSubscription?.guid ?: Utils.getUuid()
            createdSepiPingSubscription = existingSepiPingSubscription == null
            val item = SubscriptionItem(
                remarks = "SepiPing",
                url = url,
                enabled = true,
                autoUpdate = true,
                updateInterval = 1440L,
                allowInsecureUrl = url.startsWith("http://", true)
            )
            MmkvManager.encodeSubscription(subscriptionId, item)

            val completed = CompletableDeferred<Unit>()
            pendingSepiPingSubscriptionUpdate = completed
            MessageHelper.sendMsg2SubscriptionService(
                app,
                SubscriptionUpdateMessage(AppConfig.MSG_SUB_UPDATE_START, true, listOf(subscriptionId))
            )
            withTimeout(90000L) { completed.await() }

            val validProfiles = MmkvManager.decodeServerList(subscriptionId).count { guid ->
                MmkvManager.decodeServerConfig(guid) != null
            }
            if (validProfiles == 0) {
                throw IllegalStateException("از این لینک هیچ کانفیگ معتبری دریافت نشد. لینک را بررسی کنید و دوباره تلاش کنید.")
            }

            // Always select the SepiPing subscription instead of a leftover default group.
            setSelectedSubscriptionId(subscriptionId)
            MmkvManager.decodeServerList(subscriptionId).firstOrNull()?.let { setSelectServer(it) }

            item.lastUpdated = System.currentTimeMillis()
            MmkvManager.encodeSubscription(subscriptionId, item)
            SepiPingSecureStore.saveLink(app, url)
            SubscriptionUpdater.syncOne(app, subscriptionId)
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
            pendingSepiPingSubscriptionUpdate?.cancel()
            pendingSepiPingSubscriptionUpdate = null
            if (createdSepiPingSubscription) subscriptionId?.let { MmkvManager.removeSubscription(it) }
            SepiPingSecureStore.clear(app)
            runCatching { setupGroupTab(forceRefresh = true).join() }
            val message = when (error) {
                is kotlinx.coroutines.TimeoutCancellationException ->
                    "دریافت اشتراک بیشتر از ۹۰ ثانیه طول کشید. اتصال اینترنت و لینک را بررسی کنید."
                else -> error.message?.takeIf { it.isNotBlank() }
                    ?: "دریافت اشتراک ناموفق بود. دوباره تلاش کنید."
            }
            _uiState.update {
                it.copy(
                    hasSubscription = false,
                    subscriptionSetupLoading = false,
                    subscriptionSetupError = message
                )
            }
            return false
        } finally {
            pendingSepiPingSubscriptionUpdate = null
        }
    }

    fun smartConnect(onConnected: () -> Unit) {
        if (_uiState.value.isSmartConnecting) return
        viewModelScope.launch {
            _uiState.update { it.copy(isSmartConnecting = true, smartConnectError = null) }
            setupGroupTab(forceRefresh = true).join()
            if (currentServers().isEmpty()) {
                _uiState.update {
                    it.copy(
                        isSmartConnecting = false,
                        smartConnectError = "فهرست سرورها خالی است؛ اشتراک را دوباره دریافت کنید."
                    )
                }
                return@launch
            }
            smartConnectCallback = onConnected
            testAllRealPing()
        }
    }

    // ---------- Initialization ----------
    fun initialize() {"""
    if anchor not in s:
        raise SystemExit("MainViewModel initialization insertion point changed.")
    s = s.replace(anchor, method, 1)

# Complete subscription waiter when the updater broadcasts completion.
s = s.replace(
    "            MainServiceEvent.SubUpdateFinish -> {\n                setupGroupTab(forceRefresh = true)\n            }",
    "            MainServiceEvent.SubUpdateFinish -> {\n"
    "                pendingSepiPingSubscriptionUpdate?.complete(Unit)\n"
    "                setupGroupTab(forceRefresh = true)\n"
    "            }",
    1,
)

# Smart-connect chooses the lowest successful real ping after results are flushed and groups reloaded.
if "smartConnectCallback?.let" not in s:
    old = """            cacheMutex.withLock { groupDataCache.clear() }
            reloadAllGroups(_uiState.value.groups.map { it.id })
        }
    }

    fun triggerLocateSelectedServer()"""
    new = """            cacheMutex.withLock { groupDataCache.clear() }
            reloadAllGroups(_uiState.value.groups.map { it.id })
            reloadJob?.join()
            val callback = smartConnectCallback
            if (callback != null) {
                val best = currentServers()
                    .filter { it.testDelayMillis > 0L }
                    .minByOrNull { it.testDelayMillis }
                smartConnectCallback = null
                if (best != null) {
                    updateSelectedGuid(best.guid)
                    _uiState.update { it.copy(isSmartConnecting = false, smartConnectError = null) }
                    withContext(Dispatchers.Main) { callback() }
                } else {
                    _uiState.update {
                        it.copy(
                            isSmartConnecting = false,
                            smartConnectError = "هیچ سروری پاسخ پینگ معتبر نداد. اتصال هوشمند انجام نشد."
                        )
                    }
                }
            }
        }
    }

    fun triggerLocateSelectedServer()"""
    if old not in s:
        raise SystemExit("MainViewModel onTestsFinished anchor changed.")
    s = s.replace(old, new, 1)

# A cancelled ping must not leave the smart-connect spinner running.
s = s.replace(
    "    private fun onTestsFinished(requestId: String, cancelled: Boolean = false) {\n        if (testRequests.completeBulk(requestId) == null) return",
    "    private fun onTestsFinished(requestId: String, cancelled: Boolean = false) {\n"
    "        if (testRequests.completeBulk(requestId) == null) return\n"
    "        if (cancelled && smartConnectCallback != null) {\n"
    "            smartConnectCallback = null\n"
    "            _uiState.update { it.copy(isSmartConnecting = false, smartConnectError = \"آزمایش سرورها لغو شد.\") }\n"
    "        }",
    1,
)

# New action is handled by Activity; keep ViewModel's sealed when exhaustive.
if "is MainAction.AddSubscriptionFromLink" not in s:
    s = s.replace(
        "            is MainAction.EditServer -> {\n                // Handled by Activity via its onAction lambda",
        "            is MainAction.AddSubscriptionFromLink,\n"
        "            is MainAction.EditServer -> {\n                // Handled by Activity via its onAction lambda",
        1,
    )
vm.write_text(s, encoding="utf-8")

# MainActivity starts the suspend import routine from the UI action.
activity = root / base / "ui/mobile/main/MainActivity.kt"
s = activity.read_text(encoding="utf-8")
for imp in ["import androidx.lifecycle.lifecycleScope", "import kotlinx.coroutines.launch"]:
    if imp not in s:
        s = s.replace("import androidx.activity.viewModels", "import androidx.activity.viewModels\n" + imp, 1)
if "is MainAction.AddSubscriptionFromLink ->" not in s:
    anchor = "            MainAction.ToggleService -> handleFabAction()"
    s = s.replace(
        anchor,
        anchor + "\n"
        "            is MainAction.AddSubscriptionFromLink -> lifecycleScope.launch {\n"
        "                mainViewModel.addSubscriptionFromUrl(action.url)\n"
        "            }",
        1,
    )
activity.write_text(s, encoding="utf-8")

# Main screen is gated by verified subscription success; connect panel replaces the legacy bottom bar.
screen = root / base / "ui/mobile/main/component/MainScreen.kt"
s = screen.read_text(encoding="utf-8")
for imp in [
    "import com.v2ray.ang.ui.mobile.main.MainAction",
    "import com.v2ray.ang.vm.MainViewModel",
]:
    pass
if "import com.v2ray.ang.dto.entities.ServersCache" not in s:
    s = s.replace("import com.v2ray.ang.dto.entities.ProfileItem", "import com.v2ray.ang.dto.entities.ProfileItem\nimport com.v2ray.ang.dto.entities.ServersCache", 1)
if "val serverGroupState by mainViewModel.serverGroupState" not in s:
    anchor = "    val uiState by mainViewModel.uiState.collectAsStateWithLifecycle()"
    s = s.replace(
        anchor,
        anchor + "\n"
        "    val serverGroupState by mainViewModel.serverGroupState(uiState.selectedGroupId).collectAsStateWithLifecycle()",
        1,
    )
# Remove the legacy welcome implementation if a previous installer revision injected it.
if "if (!uiState.hasSubscription)" not in s:
    anchor = "    val shareQRCodeBitmap = uiState.shareQRCodeBitmap"
    block = """    val shareQRCodeBitmap = uiState.shareQRCodeBitmap

    if (!uiState.hasSubscription) {
        SepiPingWelcomeDialog(
            isLoading = uiState.subscriptionSetupLoading,
            errorMessage = uiState.subscriptionSetupError,
            onSubmit = { onAction(MainAction.AddSubscriptionFromLink(it)) }
        )
        return
    }"""
    if anchor not in s:
        raise SystemExit("MainScreen state insertion point changed.")
    s = s.replace(anchor, block, 1)
# Replace old bottom bar with the new dashboard panel.
if "SepiPingConnectPanel(" not in s:
    old = """                MainBottomBar(
                    displayText = displayText,
                    isRunning = isRunning,
                    isDarkTheme = isDarkTheme,
                    onAction = onAction,
                    modifier = Modifier
                        .align(Alignment.BottomCenter)
                        .onSizeChanged { bottomBarHeightPx = it.height }
                )"""
    new = """                SepiPingConnectPanel(
                    isConnected = isRunning,
                    servers = serverGroupState.servers,
                    selectedGuid = selectedGuid,
                    isSmartConnecting = uiState.isSmartConnecting,
                    smartConnectError = uiState.smartConnectError,
                    onSelectServer = { onAction(MainAction.SelectServer(it)) },
                    onConnect = { onAction(MainAction.ToggleService) },
                    onSmartConnect = {
                        mainViewModel.smartConnect { onAction(MainAction.ToggleService) }
                    },
                    modifier = Modifier
                        .align(Alignment.BottomCenter)
                        .onSizeChanged { bottomBarHeightPx = it.height }
                )"""
    if old not in s:
        raise SystemExit("MainScreen legacy connection bar anchor changed.")
    s = s.replace(old, new, 1)
# remove imports no longer needed if compiler warns only (warnings fine)
screen.write_text(s, encoding="utf-8")

# Remove the old small hero insertion: the central dashboard panel is the primary home screen now.

# Disable Android backup for MMKV data and remove all visible profile export/share/edit entry points.
manifest = root / "V2rayNG/app/src/main/AndroidManifest.xml"
if manifest.exists():
    xml = manifest.read_text(encoding="utf-8")
    if "<application" in xml and "android:allowBackup=" not in xml:
        xml = xml.replace("<application", '<application android:allowBackup="false"', 1)
        manifest.write_text(xml, encoding="utf-8")

server_list = root / base / "ui/mobile/main/component/MainServerPager.kt"
rows = server_list.read_text(encoding="utf-8")
share_edit_block = """                if (doubleColumnDisplay) {
                    IconButton(onClick = { actions.more(row.guid, row.profile) }, Modifier.size(36.dp)) {
                        Icon(
                            painterResource(R.drawable.ic_more_vert_24dp),
                            stringResource(R.string.acc_more),
                            Modifier.size(24.dp)
                        )
                    }
                } else {
                    IconButton(onClick = { actions.share(row.guid, row.profile) }, Modifier.size(36.dp)) {
                        Icon(
                            painterResource(R.drawable.ic_share_24dp),
                            stringResource(R.string.title_configuration_share),
                            Modifier.size(24.dp)
                        )
                    }
                    IconButton(onClick = { actions.edit(row.guid, row.profile) }, Modifier.size(36.dp)) {
                        Icon(
                            painterResource(R.drawable.ic_edit_24dp),
                            stringResource(R.string.acc_edit),
                            Modifier.size(24.dp)
                        )
                    }
                    IconButton(onClick = { actions.remove(row.guid, row.remarks) }, Modifier.size(36.dp)) {
                        Icon(
                            painterResource(R.drawable.ic_delete_24dp),
                            stringResource(R.string.acc_delete),
                            Modifier.size(24.dp)
                        )
                    }
                }
"""
delete_only = """                IconButton(onClick = { actions.remove(row.guid, row.remarks) }, Modifier.size(36.dp)) {
                    Icon(
                        painterResource(R.drawable.ic_delete_24dp),
                        stringResource(R.string.acc_delete),
                        Modifier.size(24.dp)
                    )
                }
"""
if share_edit_block in rows:
    rows = rows.replace(share_edit_block, delete_only, 1)
server_list.write_text(rows, encoding="utf-8")

import_menu = root / base / "ui/mobile/main/component/MainImportMenu.kt"
if import_menu.exists():
    menu_text = import_menu.read_text(encoding="utf-8")
    menu_text = menu_text.replace(
        "items = MainMoreMenuAction.entries,",
        "items = MainMoreMenuAction.entries.filter { it != MainMoreMenuAction.ExportAll },",
        1,
    )
    old_filter = "(includeManagementActions || action.isShareAction) && (!isComplexProfile || action.supportsComplexProfiles)"
    new_filter = "includeManagementActions && !action.isShareAction && (!isComplexProfile || action.supportsComplexProfiles)"
    menu_text = menu_text.replace(old_filter, new_filter)
    import_menu.write_text(menu_text, encoding="utf-8")

sub_screen = root / "V2rayNG/app/src/main/java/com/v2ray/ang/ui/mobile/SubSettingActivity.kt"
if sub_screen.exists():
    sub_text = sub_screen.read_text(encoding="utf-8")
    share_button = """                                            IconButton(onClick = {
                                                shareTarget = Pair(subCache.guid, subCache.subscription.url)
                                            }) {
                                                Icon(
                                                    painter = painterResource(R.drawable.ic_share_24dp),
                                                    contentDescription = stringResource(R.string.acc_share_subscription)
                                                )
                                            }
"""
    sub_text = sub_text.replace(share_button, "")
    sub_screen.write_text(sub_text, encoding="utf-8")




# Remove subscription manager and backup/restore routes so users cannot add a second provider subscription.
drawer = root / base / "ui/mobile/main/component/MainDrawer.kt"
if drawer.exists():
    drawer_text = drawer.read_text(encoding="utf-8")
    drawer_text = drawer_text.replace("    MainDestination.Subscriptions,\n", "", 1)
    drawer_text = drawer_text.replace("    MainDestination.BackupRestore,\n", "", 1)
    drawer.write_text(drawer_text, encoding="utf-8")

# SepiPing is a single-subscription client: remove profile import (+) and subscription group tabs.
topbar = root / base / "ui/mobile/main/component/MainTopBar.kt"
if topbar.exists():
    top = topbar.read_text(encoding="utf-8")
    start = top.find('            Box(modifier = Modifier.wrapContentSize(Alignment.TopEnd)) {\n                IconButton(onClick = { showImportMenu = true })')
    end = top.find('            Box(modifier = Modifier.wrapContentSize(Alignment.TopEnd)) {\n                IconButton(onClick = { showMenu = true })', start)
    if start >= 0 and end > start:
        top = top[:start] + top[end:]
        removed = 1
    else:
        removed = 0
    if removed:
        topbar.write_text(top, encoding="utf-8")

main_screen = root / base / "ui/mobile/main/component/MainScreen.kt"
if main_screen.exists():
    screen_text = main_screen.read_text(encoding="utf-8")
    screen_text = screen_text.replace("userScrollEnabled = true,", "userScrollEnabled = false,", 1)
    tab_block = """                        if (groups.size > 1) {
                            GroupTabBar(
                                groups = groups,
                                selectedTabIndex = pagerState.currentPage.coerceIn(0, groups.lastIndex),
                                mainViewModel = mainViewModel,
                                onTabClick = { targetIndex ->
                                    scope.launch {
                                        pagerState.navigateToPageOptimized(
                                            targetPage = targetIndex,
                                            animateAdjacentPage = true
                                        )
                                    }
                                }
                            )
                        }

"""
    screen_text = screen_text.replace(tab_block, "", 1)
    main_screen.write_text(screen_text, encoding="utf-8")

print("Installed verified subscription gate, retryable errors, smart-connect ping selection, central traffic dashboard and disabled export/share UI.")
