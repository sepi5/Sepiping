#!/usr/bin/env python3
"""Install SepiPing's first-run subscription flow and Keystore-backed URL storage."""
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

copy(
    "custom-ui/SepiPingSecureStore.kt",
    "V2rayNG/app/src/main/java/com/v2ray/ang/util/SepiPingSecureStore.kt",
)
copy(
    "custom-ui/SepiPingWelcome.kt",
    "V2rayNG/app/src/main/java/com/v2ray/ang/ui/mobile/main/component/SepiPingWelcome.kt",
)

contract = root / "V2rayNG/app/src/main/java/com/v2ray/ang/ui/mobile/main/MainContract.kt"
text = contract.read_text(encoding="utf-8")
if "data class AddSubscriptionFromLink" not in text:
    anchor = "    data class ImportBatchConfig(val configText: String) : MainAction"
    if anchor not in text:
        raise SystemExit("MainAction contract changed; cannot add subscription onboarding safely.")
    text = text.replace(
        anchor,
        anchor + "\n    data class AddSubscriptionFromLink(val url: String) : MainAction",
        1,
    )
    contract.write_text(text, encoding="utf-8")

activity = root / "V2rayNG/app/src/main/java/com/v2ray/ang/ui/mobile/main/MainActivity.kt"
text = activity.read_text(encoding="utf-8")
imports = [
    "import com.v2ray.ang.dto.entities.SubscriptionItem",
    "import com.v2ray.ang.handler.MmkvManager",
    "import com.v2ray.ang.handler.SettingsChangeManager",
    "import com.v2ray.ang.handler.SubscriptionUpdater",
    "import com.v2ray.ang.util.SepiPingSecureStore",
]
for item in imports:
    if item not in text:
        anchor = "import com.v2ray.ang.dto.entities.ProfileItem"
        text = text.replace(anchor, anchor + "\n" + item, 1)
action_anchor = "    private fun handleMainAction(action: MainAction) {\n        when (action) {"
action_case = """    private fun handleMainAction(action: MainAction) {
        when (action) {
            is MainAction.AddSubscriptionFromLink -> {
                val url = action.url.trim()
                if (!Utils.isValidUrl(url) || (!url.startsWith("https://", true) && !url.startsWith("http://", true))) {
                    toast(R.string.toast_invalid_url)
                    return
                }
                runCatching {
                    SepiPingSecureStore.saveLink(this, url)
                    val subscriptionId = Utils.getUuid()
                    val item = SubscriptionItem().apply {
                        remarks = "SepiPing"
                        this.url = url
                        enabled = true
                    }
                    MmkvManager.encodeSubscription(subscriptionId, item)
                    SettingsChangeManager.makeSetupGroupTab()
                    SubscriptionUpdater.syncOne(subId = subscriptionId)
                    mainViewModel.onAction(MainAction.RefreshGroups)
                }.onFailure {
                    LogUtil.e(AppConfig.TAG, "Unable to save SepiPing subscription", it)
                    toast(R.string.toast_failure)
                }
            }"""
if "is MainAction.AddSubscriptionFromLink ->" not in text:
    if action_anchor not in text:
        raise SystemExit("MainActivity action handler changed; cannot wire subscription onboarding.")
    text = text.replace(action_anchor, action_case, 1)
activity.write_text(text, encoding="utf-8")

viewmodel = root / "V2rayNG/app/src/main/java/com/v2ray/ang/vm/MainViewModel.kt"
text = viewmodel.read_text(encoding="utf-8")
if "is MainAction.AddSubscriptionFromLink" not in text:
    anchor = "            is MainAction.EditServer -> {\n                // Handled by Activity via its onAction lambda"
    if anchor not in text:
        raise SystemExit("MainViewModel action exhaustiveness block changed.")
    text = text.replace(
        anchor,
        "            is MainAction.AddSubscriptionFromLink,\n" + anchor,
        1,
    )
    viewmodel.write_text(text, encoding="utf-8")

screen = root / "V2rayNG/app/src/main/java/com/v2ray/ang/ui/mobile/main/component/MainScreen.kt"
text = screen.read_text(encoding="utf-8")
if "SepiPingWelcomeDialog(" not in text:
    imports = [
        "import androidx.compose.ui.platform.LocalContext",
        "import com.v2ray.ang.util.SepiPingSecureStore",
    ]
    for item in imports:
        if item not in text:
            anchor = "import androidx.compose.ui.Modifier"
            text = text.replace(anchor, anchor + "\n" + item, 1)
    state_anchor = "    val uiState by mainViewModel.uiState.collectAsStateWithLifecycle()"
    if state_anchor not in text:
        raise SystemExit("MainScreen state anchor changed.")
    text = text.replace(
        state_anchor,
        state_anchor + """
    val appContext = LocalContext.current
    var showSubscriptionWelcome by rememberSaveable {
        mutableStateOf(!SepiPingSecureStore.hasLink(appContext))
    }""",
        1,
    )
    dialog_anchor = "    MainDialogs("
    dialog = """    if (showSubscriptionWelcome) {
        SepiPingWelcomeDialog { subscriptionUrl ->
            onAction(MainAction.AddSubscriptionFromLink(subscriptionUrl))
            showSubscriptionWelcome = false
        }
    }

"""
    if dialog_anchor not in text:
        raise SystemExit("MainScreen dialog insertion point changed.")
    text = text.replace(dialog_anchor, dialog + dialog_anchor, 1)
    screen.write_text(text, encoding="utf-8")

menu = root / "V2rayNG/app/src/main/java/com/v2ray/ang/ui/mobile/main/component/MainImportMenu.kt"
text = menu.read_text(encoding="utf-8")
text = text.replace(
    """fun MoreMenuContent(onSelected: (MainMoreMenuAction) -> Unit) = AppDropdownMenuItems(
    items = MainMoreMenuAction.entries,""",
    """fun MoreMenuContent(onSelected: (MainMoreMenuAction) -> Unit) = AppDropdownMenuItems(
    items = MainMoreMenuAction.entries.filter { it != MainMoreMenuAction.ExportAll },""",
    1,
)
menu.write_text(text, encoding="utf-8")


# Prevent Android Auto Backup from copying MMKV subscription records to cloud/device backups.
manifest = root / "V2rayNG/app/src/main/AndroidManifest.xml"
if manifest.exists():
    xml = manifest.read_text(encoding="utf-8")
    if "<application" in xml and "android:allowBackup=" not in xml:
        xml = xml.replace("<application", '<application android:allowBackup="false"', 1)
        manifest.write_text(xml, encoding="utf-8")

# Hide per-profile sharing/export controls from the consumer-facing server list.
server_list = root / "V2rayNG/app/src/main/java/com/v2ray/ang/ui/mobile/main/component/MainServerPager.kt"
if server_list.exists():
    rows = server_list.read_text(encoding="utf-8")
    share_button = """                    IconButton(onClick = { actions.share(row.guid, row.profile) }, Modifier.size(36.dp)) {
                        Icon(
                            painterResource(R.drawable.ic_share_24dp),
                            stringResource(R.string.title_configuration_share),
                            Modifier.size(24.dp)
                        )
                    }
"""
    rows = rows.replace(share_button, "")
    server_list.write_text(rows, encoding="utf-8")

# Disable share/export actions in the per-server action sheet as well.
import_menu = root / "V2rayNG/app/src/main/java/com/v2ray/ang/ui/mobile/main/component/MainImportMenu.kt"
if import_menu.exists():
    menu_text = import_menu.read_text(encoding="utf-8")
    old_filter = "(includeManagementActions || action.isShareAction) && (!isComplexProfile || action.supportsComplexProfiles)"
    new_filter = "includeManagementActions && !action.isShareAction && (!isComplexProfile || action.supportsComplexProfiles)"
    menu_text = menu_text.replace(old_filter, new_filter)
    import_menu.write_text(menu_text, encoding="utf-8")

# Hide subscription URL sharing from the subscription management screen.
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


print("Installed SepiPing first-run subscription URL flow, Keystore-backed URL storage, and disabled export/share controls.")
