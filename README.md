# SepiPing

SepiPing is a branded Android VPN client build based on [2dust/v2rayNG](https://github.com/2dust/v2rayNG).

## Build APK with GitHub Actions

1. Push this repository to the `main` branch (or use Actions → Build SepiPing APK → Run workflow).
2. Wait for the workflow to finish.
3. Open the successful workflow run and download the `SepiPing-debug-apk` artifact.
4. Extract the ZIP and install the APK on Android.

The workflow checks out the upstream v2rayNG source, changes the app display name to SepiPing, and builds a debug APK.

## Important

- This initial pipeline retains the upstream v2rayNG application code and VPN engine. It is not a complete custom redesign yet.
- The upstream project is licensed under GPL-3.0. The source and license obligations must be preserved when distributing modified builds.
- The generated APK is a debug-signed build, suitable for testing and manual installation, not Play Store release.
