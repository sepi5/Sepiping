package com.v2ray.ang.handler

import com.v2ray.ang.dto.entities.SubscriptionItem
import com.v2ray.ang.dto.entities.SubscriptionUsageInfo
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import java.util.concurrent.TimeUnit

/**
 * SepiPing-owned subscription downloader.
 * It fetches the subscription directly and only reuses the protocol parsers to create profiles.
 * It does not call SubscriptionUpdater or SubscriptionUpdateService.
 */
object SepiPingSubscriptionLoader {
    private val client by lazy {
        OkHttpClient.Builder()
            .connectTimeout(20, TimeUnit.SECONDS)
            .readTimeout(30, TimeUnit.SECONDS)
            .writeTimeout(20, TimeUnit.SECONDS)
            .followRedirects(true)
            .followSslRedirects(true)
            .build()
    }

    suspend fun fetchAndImport(
        url: String,
        subscriptionId: String,
        item: SubscriptionItem
    ): SubscriptionUsageInfo? = withContext(Dispatchers.IO) {
        require(url.startsWith("https://", true) || url.startsWith("http://", true)) {
            "آدرس اشتراک باید با http یا https شروع شود."
        }

        val request = Request.Builder()
            .url(url)
            .header("User-Agent", item.userAgent?.takeIf { it.isNotBlank() } ?: "v2rayNG/2.4.9")
            .header("Connection", "close")
            .header("Accept", "*/*")
            .apply {
                com.v2ray.ang.util.JsonUtil.parseHeadersToMap(item.requestHeaders).forEach { (key, value) ->
                    runCatching { header(key, value) }
                }
            }
            .get()
            .build()

        client.newCall(request).execute().use { response ->
            if (!response.isSuccessful) {
                throw IllegalStateException("دریافت اشتراک ناموفق بود. کد پاسخ سرور: ${response.code}")
            }
            val body = response.body?.string().orEmpty()
            if (body.isBlank()) {
                throw IllegalStateException("سرور اشتراک پاسخ خالی فرستاد.")
            }

            val imported = AngConfigManager.importBatchConfig(body, subscriptionId, false)
            if (imported.first <= 0) {
                throw IllegalStateException("لینک دریافت شد، اما هیچ کانفیگ قابل استفاده‌ای داخل آن نبود.")
            }

            val validProfiles = MmkvManager.decodeServerList(subscriptionId).count { guid ->
                MmkvManager.decodeServerConfig(guid) != null
            }
            if (validProfiles <= 0) {
                throw IllegalStateException("هیچ سرور معتبری از اشتراک ساخته نشد.")
            }

            val usage = SubscriptionInfoParser.parse(
                userInfo = response.header("Subscription-Userinfo")
                    ?: response.header("subscription-userinfo"),
                profileTitle = response.header("Profile-Title"),
                supportUrl = response.header("Support-Url"),
                webPageUrl = response.header("Profile-Web-Page-Url")
            )
            item.usageInfo = usage
            item.lastUpdated = System.currentTimeMillis()
            item.autoUpdate = false
            MmkvManager.encodeSubscription(subscriptionId, item)
            usage
        }
    }
}
