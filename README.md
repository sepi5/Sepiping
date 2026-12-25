# SepiPing

SepiPing is an Android VPN client build based on [2dust/v2rayNG](https://github.com/2dust/v2rayNG).

## Download

Open the [Releases page](https://github.com/sepi5/Sepiping/releases/latest) and download `SepiPing.apk`.

## Build

GitHub Actions builds the APK on pushes to `main` / `master` and publishes the `v1.0.0` GitHub Release. You can also start the workflow manually from the Actions tab.

## Included functionality

The app retains the upstream v2rayNG client and VPN engine, including its supported configuration types, subscription management, Android VPN service, and connection controls as provided by the upstream project.

## Important

- This is a branded upstream build, not a fully redesigned independent SepiPing client. The app display name is changed to SepiPing; the upstream UI and behavior are retained.
- The APK is debug-signed for direct installation/testing, not Play Store distribution.
- The upstream project is licensed under GPL-3.0. Preserve its license and source-distribution obligations when redistributing.
